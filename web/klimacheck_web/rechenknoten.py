"""Dateibasierter Einzelstart eines gebauten Falles mit lokaler Rechenkonfiguration."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import subprocess
import time
import uuid
from pathlib import Path

from klimacheck_core import auftraege, fallrezept, ressourcen
from klimacheck_core.meldungen import Meldung

ARTEN = ("lauf",)
TAKT_S = 15
AUFTRAGSDATEI = "startauftrag.json"
HASH = re.compile(r"[0-9a-f]{64}")


def nicht_verfuegbar() -> Meldung:
    return Meldung("msg.run.not_available_in_web_role",
                   "Im getrennten Betrieb ist der Start bereits gebauter Einzelrechnungen verfügbar")


class Laufauftraege:
    def __init__(self, k):
        self.k = k
        self.wurzel = k.batches / ".auftraege"

    def _schluessel(self):
        p = self.k.knotenschluessel.resolve()
        if any(p.is_relative_to(root.resolve()) for root in (self.k.daten, self.k.jobs, self.k.batches)):
            raise ValueError("Knotenschlüssel gehört außerhalb der gemeinsamen Ablage")
        return auftraege.schluessel_laden(p)

    def _job(self, fall):
        if not isinstance(fall, str) or not re.fullmatch(r"[A-Za-z0-9_]{1,64}", fall):
            raise ValueError("Ungültige Fallkennung")
        job = self.k.jobs.resolve() / fall
        if not job.is_dir() or job.is_symlink():
            raise ValueError("Fallordner fehlt oder liegt außerhalb der Jobablage")
        return job

    def _baudaten(self, job, *, bau_sha256=None, rezept_sha256=None):
        fall = job.name
        bau = job / f"{fall}_fall.json"
        rezept = job / f"{fall}_rezept.json"
        if bau.is_symlink() or rezept.is_symlink():
            raise ValueError("Bauprotokoll und Rezept müssen Dateien des Falls sein")
        roh = bau.read_bytes()
        sha = hashlib.sha256(roh).hexdigest()
        if bau_sha256 is not None and sha != bau_sha256:
            raise ValueError("Bauprotokoll seit Auftragserteilung geändert")
        daten = json.loads(roh)
        if not isinstance(daten, dict) or not isinstance(daten.get("fallrezept"), dict):
            raise ValueError("Bauprotokoll hat keinen Beleg des verwendeten Fallrezepts")
        gespeichert = daten["fallrezept"].get("sha256")
        if daten.get("fall") != fall or not isinstance(gespeichert, str) or not HASH.fullmatch(gespeichert):
            raise ValueError("Fallbauprotokoll hat keinen zugeordneten Fallrezept-Hash")
        if rezept_sha256 is not None and gespeichert != rezept_sha256:
            raise ValueError("Fallrezept stimmt mit dem Auftrag nicht überein")
        plan = fallrezept.laden(rezept, erwartet=gespeichert, quellen_pruefen=False)
        if plan["fall"] != fall or Path(plan["jobs"]).resolve() != job.parent:
            raise ValueError("Fallrezept gehört zu einem anderen Fallordner")
        if plan["notizen"].get("batch") or (job / "BATCH").exists():
            raise ValueError("Fall ist Teil eines Batches")
        return sha, gespeichert, plan["rechnung"]["modus"] == "les"

    def status(self, job):
        pfad = job / AUFTRAGSDATEI
        if not pfad.is_file() or pfad.is_symlink():
            return None
        kennung = json.loads(pfad.read_text(encoding="utf-8"))["auftrag"]
        auftrag = auftraege.auftrag_status(self.wurzel, kennung)
        if auftrag is None:
            return None
        stand = auftrag["stand"]
        zustand = {"neu": "wartet", "laeuft": "laeuft", "fertig": "fertig", "fehler": "abgebrochen"}[stand]
        aus = {"zustand": zustand, "auftrag": kennung}
        if stand == "neu":
            knoten = auftraege.knoten_lesen(self.wurzel)
            erreichbar = any(k["erreichbar"] and "lauf" in k["arten"] for k in knoten)
            aus["message"] = wartemeldung(erreichbar).objekt()
        if stand == "laeuft":
            snapshot = auftraege.status_lesen(job)
            if snapshot and snapshot.get("auftrag") == kennung:
                if snapshot["veraltet"]:
                    aus["message"] = wartemeldung(False).objekt()
                elif snapshot["phase"] == "wartet":
                    aus.update(snapshot.get("warten", {}), zustand="wartet")
                else:
                    aus["fortschritt"] = snapshot.get("fortschritt")
            elif not any(k["erreichbar"] and k.get("knoten") == auftrag["knoten"]
                         for k in auftraege.knoten_lesen(self.wurzel)):
                aus["message"] = wartemeldung(False).objekt()
        if stand == "fehler":
            aus["message"] = Meldung("msg.run.node_execution_failed", "Einzelrechnung auf dem Rechenknoten fehlgeschlagen",
                                     case_id=job.name).objekt()
            aus["ausgabe"] = any((job / "OUTPUT").glob(f"{job.name}_xy*.nc"))
        return aus

    def start(self, fall, erteiler):
        job = self._job(fall)
        if (job / "FERTIG").exists():
            raise Meldung("msg.case_recipe.run_finished_unchanged", "Abgeschlossener Lauf bleibt unverändert")
        if (status := self.status(job)) and status["zustand"] in ("wartet", "laeuft", "fertig"):
            return status
        if (job / "starten.pid").exists() and not (job / "ABGEBROCHEN").exists():
            raise Meldung("msg.run.case_running_or_done", f"Fall {fall!r} wurde bereits gestartet", case_id=fall)
        if not (job / f"{fall}_fall.json").is_file():
            raise Meldung("msg.run.case_not_built", f"Fall {fall!r} nicht gebaut", case_id=fall)
        try:
            bau_sha, rezept_sha, _ = self._baudaten(job)
            schluessel = self._schluessel()
        except (ValueError, OSError) as e:
            raise Meldung("msg.run.node_precondition_failed",
                          "Für den getrennten Einzelstart fehlt ein gültiger Fall oder eine Knotenkopplung",
                          case_id=fall, nur_protokoll={"diagnostic_detail": str(e)}) from e
        kennung = uuid.uuid4().hex
        # Die Statusabfrage erkennt die Kennung, sobald der Auftrag veröffentlicht ist.
        auftraege._schreiben(job / AUFTRAGSDATEI, {"auftrag": kennung})
        auftraege.ablegen(self.wurzel, "lauf", {"fall": fall, "build_sha256": bau_sha, "recipe_sha256": rezept_sha},
                         schluessel, erteiler=erteiler, kennung=kennung)
        return self.status(job)

    def _herzschlag(self, knoten, lauf=None):
        ress = ressourcen.momentaufnahme([], ressourcen.Grenzen.umgebung())
        auftraege.herzschlag(self.wurzel, knoten, kerne=ress["physische_kerne"],
                              ram_gib=ress["ram_verfuegbar"] / ressourcen.GIB,
                              kerne_je_lauf=ressourcen.kernanforderung(self.k.palmrun_optionen),
                              arten=ARTEN, laeuft=[lauf] if lauf else None)

    def _rechnen(self, speicher, job, pmeteo, kennung, knoten):
        from .batch import lauf_block, ressourcen_befehl
        from .speicher import wartedatei, wartestatus

        fall = job.name
        k = self.k
        speicher.palmrun_pruefen(k)
        skript = lauf_block(fall, job, k.palm_arbeit, k.palmrun_optionen, k.pmeteo_venv, pmeteo, palmrun=k.palmrun)
        cmd = shlex.split(ressourcen_befehl(k, fall, job, ["bash", "-c", skript]))
        # Der Auftragsstatus bleibt auch während der Ressourcenprüfung verfügbar.
        auftraege.status_schreiben(job, phase="wartet", knoten=knoten, auftrag=kennung)
        for name in ("starten.log", "starten.pid", "pmeteo.log", "palmrun.log", "ablegen.log", ressourcen.WAITING):
            if (job / name).is_symlink():
                raise ValueError(f"Schreibziel im Fallordner ist ein symbolischer Link ({name})")
        with (job / "starten.log").open("w", encoding="utf-8") as log:
            with subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT) as prozess:
                while prozess.poll() is None:
                    self._herzschlag(knoten, fall)
                    try:
                        prozess.wait(timeout=TAKT_S)
                    except subprocess.TimeoutExpired:
                        warten = wartedatei(job)
                        if warten.is_file():
                            try:
                                status = wartestatus(job)
                            except FileNotFoundError:
                                continue
                            auftraege.status_schreiben(job, phase="wartet", knoten=knoten,
                                                       auftrag=kennung, warten=status)
                        else:
                            try:
                                fortschritt = speicher._fortschritt(fall)
                            except (OSError, ValueError, KeyError):
                                fortschritt = None
                            auftraege.status_schreiben(job, phase="lauf", knoten=knoten,
                                                       auftrag=kennung, fortschritt=fortschritt)
        return prozess.returncode == 0 and (job / "FERTIG").is_file()

    def einmal(self, speicher, knoten, schluessel):
        self._herzschlag(knoten)
        treffer = auftraege.uebernehmen(self.wurzel, knoten, schluessel, arten=ARTEN)
        if treffer is None:
            return False
        pfad, auftrag = treffer
        job = None
        try:
            daten = auftrag["daten"]
            fall = daten["fall"]
            for feld in ("build_sha256", "recipe_sha256"):
                if not isinstance(daten.get(feld), str) or not HASH.fullmatch(daten[feld]):
                    raise ValueError(f"Fehlender oder ungültiger Hash ({feld})")
            job = self._job(fall)
            if (job / "FERTIG").exists():
                raise ValueError("Abgeschlossener Lauf bleibt unverändert")
            _, _, pmeteo = self._baudaten(job, bau_sha256=daten["build_sha256"], rezept_sha256=daten["recipe_sha256"])
            ok = self._rechnen(speicher, job, pmeteo, auftrag["kennung"], knoten)
            ergebnis = {} if ok else {"fehler": "Modelllauf oder Ressourcenprüfung fehlgeschlagen"}
        except (KeyError, OSError, TypeError, ValueError) as e:
            ok, ergebnis = False, {"fehler": str(e)}
        if job is not None:
            auftraege.status_schreiben(job, phase="fertig" if ok else "abgebrochen",
                                      knoten=knoten, auftrag=auftrag["kennung"])
        auftraege.abschliessen(self.wurzel, pfad, ergebnis, ok=ok, knoten=knoten, auftrag=auftrag)
        return True


def wartemeldung(erreichbar):
    if erreichbar:
        return Meldung("msg.run.queued_on_node", "Einzelrechnung wartet auf Übernahme durch den Rechenknoten")
    return Meldung("msg.run.node_unreachable", "Rechenknoten meldet sich nicht. Der Auftrag bleibt gespeichert")


def main(argv=None):
    from .speicher import Konfig, Speicher

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--einmal", action="store_true", help="Höchstens einen Auftrag abarbeiten")
    args = parser.parse_args(argv)
    k = Konfig()
    if k.rolle != "rechner":
        parser.error("KC_ROLLE=rechner erforderlich")
    speicher = Speicher(k)
    laufauftraege = Laufauftraege(k)
    knoten = auftraege.knoten_name()
    schluessel = laufauftraege._schluessel()
    while True:
        aktiv = laufauftraege.einmal(speicher, knoten, schluessel)
        if args.einmal:
            return
        if not aktiv:
            time.sleep(TAKT_S)


if __name__ == "__main__":
    main()
