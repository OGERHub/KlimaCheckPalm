"""Dateibasierter Fallbau und Einzelstart mit lokaler Rechenkonfiguration."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

from klimacheck_core import auftraege, fallrezept, ressourcen
from klimacheck_core.meldungen import Meldung

from . import sprachmodul

ARTEN = ("fall_bauen", "lauf")
TAKT_S = 15
AUFTRAGSDATEI = "startauftrag.json"
HASH = re.compile(r"[0-9a-f]{64}")


def nicht_verfuegbar() -> Meldung:
    return Meldung("msg.run.not_available_in_web_role",
                   "Dieser Befehl ist im getrennten Betrieb noch nicht verfügbar")


def ressourcen_befehl(k, fall, job, befehl):
    """Fallbau und Rechenstart reservieren Ressourcen auf demselben Knoten."""
    skript = Path(__file__).resolve().parents[2] / "scripts" / "ressourcen_starten.py"
    return [sys.executable, str(skript), "--ordner", str(k.batches / ".ressourcen"),
            "--key", str(job.resolve()), "--kerne", str(ressourcen.kernanforderung(k.palmrun_optionen)),
            "--wartedatei", str(job / ressourcen.WAITING),
            "--fallmetadaten", str(job / f"{fall}_fall.json"), "--", *befehl]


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
        if not isinstance(fall, str) or not re.fullmatch(r"[A-Za-z0-9_]{1,80}", fall):
            raise ValueError("Ungültige Fallkennung")
        job = self.k.jobs.resolve() / fall
        if not job.is_dir() or job.is_symlink():
            raise ValueError("Fallordner fehlt oder liegt außerhalb der Jobablage")
        return job

    def _rezept(self, job, sha256):
        fall = job.name
        rezept = job / f"{fall}_rezept.json"
        if rezept.is_symlink():
            raise ValueError("Fallrezept muss eine Datei des Falls sein")
        plan = fallrezept.laden(rezept, erwartet=sha256, quellen_pruefen=False)
        if plan["fall"] != fall or Path(plan["jobs"]).resolve() != job.parent:
            raise ValueError("Fallrezept gehört zu einem anderen Fallordner")
        if plan["notizen"].get("batch") or (job / "BATCH").exists():
            raise Meldung("msg.case_recipe.belongs_to_batch", "Dieser Fall gehört zu einem Batch",
                          batch_id=plan["notizen"].get("batch") or (job / "BATCH").read_text().strip())
        wurzeln = tuple(p.resolve() for p in (self.k.daten, self.k.pakete, self.k.jobs))
        if any(not any(Path(datei).resolve().is_relative_to(root) for root in wurzeln)
               for datei in plan["eingaben"].values() if datei is not None):
            raise ValueError("Rezept verweist außerhalb der gemeinsamen Eingabeablage")
        return plan

    def _baudaten(self, job, *, bau_sha256=None, rezept_sha256=None):
        fall = job.name
        bau = job / f"{fall}_fall.json"
        if bau.is_symlink():
            raise ValueError("Bauprotokoll muss eine Datei des Falls sein")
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
        plan = self._rezept(job, gespeichert)
        return sha, gespeichert, plan["rechnung"]["modus"] == "les"

    def status(self, job):
        pfad = job / AUFTRAGSDATEI
        if not pfad.is_file() or pfad.is_symlink():
            return None
        gespeichert = json.loads(pfad.read_text(encoding="utf-8"))
        kennung = gespeichert["auftrag"]
        art = gespeichert.get("art", "lauf")
        bauen_allein = art == "fall_bauen" and not gespeichert.get("start_after_build")
        auftrag = auftraege.auftrag_status(self.wurzel, kennung)
        if auftrag is None:
            return None
        stand = auftrag["stand"]
        zustand = {"neu": "wartet", "laeuft": "laeuft", "fertig": "fertig", "fehler": "abgebrochen"}[stand]
        if stand == "fertig" and bauen_allein:
            zustand = "gebaut"
        aus = {"zustand": zustand, "auftrag": kennung, "art": art}
        if stand == "neu":
            knoten = auftraege.knoten_lesen(self.wurzel)
            erreichbar = any(k["erreichbar"] and art in k["arten"] for k in knoten)
            aus["message"] = wartemeldung(erreichbar).objekt()
        if stand == "laeuft":
            snapshot = auftraege.status_lesen(job)
            if snapshot and snapshot.get("auftrag") == kennung:
                aus["phase"] = snapshot["phase"]
                if snapshot["veraltet"]:
                    aus["message"] = wartemeldung(False).objekt()
                elif snapshot["phase"] == "wartet":
                    aus.update(snapshot.get("warten", {}), zustand="wartet")
                elif snapshot["phase"] == "baut":
                    aus["message"] = Meldung("msg.run.building_on_node",
                                             "Falleingaben werden auf dem Rechenknoten gebaut").objekt()
                else:
                    aus["fortschritt"] = snapshot.get("fortschritt")
            elif not any(k["erreichbar"] and k.get("knoten") == auftrag["knoten"]
                         for k in auftraege.knoten_lesen(self.wurzel)):
                aus["message"] = wartemeldung(False).objekt()
        if stand == "fehler":
            ergebnis = auftrag.get("ergebnis") or {}
            aus["message"] = ergebnis.get("message") or Meldung(
                "msg.run.node_execution_failed", "Auftrag auf dem Rechenknoten fehlgeschlagen", case_id=job.name).objekt()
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
        return self._einreihen(job, "lauf", {"build_sha256": bau_sha, "recipe_sha256": rezept_sha},
                               schluessel, erteiler)

    def bauen(self, fall, sha256, starten, erteiler):
        job = self._job(fall)
        if (job / "FERTIG").exists():
            raise Meldung("msg.case_recipe.run_finished_unchanged", "Abgeschlossener Lauf bleibt unverändert")
        status = self.status(job)
        if status and status["zustand"] in ("wartet", "laeuft"):
            raise Meldung("msg.case_recipe.build_in_progress", "Für diesen Fall ist bereits ein Auftrag aktiv")
        if (job / f"{fall}_fall.json").is_file():
            raise Meldung("msg.case_recipe.already_built", "Fall bereits gebaut; Starten in der Simulationstabelle")
        if not HASH.fullmatch(sha256):
            raise Meldung("msg.case_recipe.changed_since_preparation", "Fallrezept seit Vorbereitung verändert")
        try:
            self._rezept(job, sha256)
            schluessel = self._schluessel()
        except Meldung:
            raise
        except (ValueError, OSError) as e:
            raise Meldung("msg.run.node_precondition_failed", "Fallbau benötigt ein Rezept und einen gekoppelten Rechenknoten",
                          case_id=fall, nur_protokoll={"diagnostic_detail": str(e)}) from e
        status = self._einreihen(job, "fall_bauen", {"recipe_sha256": sha256, "start_after_build": starten},
                                 schluessel, erteiler)
        return {"fall": fall, "ausstehend": True, "status": status}

    def _einreihen(self, job, art, daten, schluessel, erteiler):
        kennung = uuid.uuid4().hex
        auftraege._schreiben(job / AUFTRAGSDATEI, {"auftrag": kennung, "art": art,
                                                  "start_after_build": daten.get("start_after_build", False)})
        # Logs auf dem Rechenknoten in der Sprache der Anfrage (sprachmodul.startsprache)
        auftraege.ablegen(self.wurzel, art, {"fall": job.name, **daten, "sprache": sprachmodul.startsprache()},
                         schluessel, erteiler=erteiler, kennung=kennung)
        return self.status(job)

    def _herzschlag(self, knoten, lauf=None):
        ress = ressourcen.momentaufnahme([], ressourcen.Grenzen.umgebung())
        auftraege.herzschlag(self.wurzel, knoten, kerne=ress["physische_kerne"],
                              ram_gib=ress["ram_verfuegbar"] / ressourcen.GIB,
                              kerne_je_lauf=ressourcen.kernanforderung(self.k.palmrun_optionen),
                              arten=ARTEN, laeuft=[lauf] if lauf else None)

    def _warten(self, speicher, prozess, job, kennung, knoten, phase):
        from .speicher import wartedatei, wartestatus
        fall = job.name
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
                    fortschritt = None
                    if phase == "lauf":
                        try:
                            fortschritt = speicher._fortschritt(fall)
                        except (OSError, ValueError, KeyError):
                            pass
                    auftraege.status_schreiben(job, phase=phase, knoten=knoten,
                                               auftrag=kennung, fortschritt=fortschritt)

    def _bauen(self, speicher, job, rezept_sha, kennung, knoten):
        for name in (".web-fallbau.lock", "fall_bauen.log", "starten.pid", ressourcen.WAITING):
            if (job / name).is_symlink():
                raise ValueError(f"Schreibziel im Fallordner ist ein symbolischer Link ({name})")
        auftraege.status_schreiben(job, phase="baut", knoten=knoten, auftrag=kennung)

        def ausfuehren(cmd, *, capture_output, text):
            with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as aus, \
                    tempfile.TemporaryFile(mode="w+", encoding="utf-8") as fehler:
                with subprocess.Popen(cmd, stdout=aus, stderr=fehler, env=sprachmodul.mit_sprache()) as prozess:
                    self._warten(speicher, prozess, job, kennung, knoten, "baut")
                aus.seek(0)
                fehler.seek(0)
                return subprocess.CompletedProcess(cmd, prozess.returncode, aus.read(), fehler.read())

        speicher.rezept_bauen(job.name, rezept_sha, prozess_starten=ausfuehren)

    def _rechnen(self, speicher, job, pmeteo, kennung, knoten):
        from .batch import lauf_block

        fall = job.name
        from dataclasses import replace
        from .batch import prozesse_fuer_fall
        k = replace(self.k, palmrun_optionen=prozesse_fuer_fall(self.k.palmrun_optionen, job, fall))
        speicher.palmrun_pruefen(k)
        # PALM-Quelltextkorrektur mit der Konfiguration dieses Rechners, falls der Bau sie nicht schreiben konnte
        speicher.palm_quelltext_nachtragen(fall, k)
        # PALM-Fassung dieses Rechenknotens: CPU kann die Stufe, sonst Meldung statt SIGILL (creu 25.12.2026)
        from klimacheck_core import palm_stufe
        palm_stufe.vor_start(job, fall, k.palm_arbeit, k.palmrun_optionen, fortsetzen=False)
        skript = lauf_block(fall, job, k.palm_arbeit, k.palmrun_optionen, k.pmeteo_venv, pmeteo, palmrun=k.palmrun)
        cmd = ressourcen_befehl(k, fall, job, ["bash", "-c", skript])
        # Der Auftragsstatus bleibt auch während der Ressourcenprüfung verfügbar.
        auftraege.status_schreiben(job, phase="wartet", knoten=knoten, auftrag=kennung)
        for name in ("starten.log", "starten.pid", "pmeteo.log", "palmrun.log", "zuschnitt.log", "ablegen.log",
                     ressourcen.WAITING):
            if (job / name).is_symlink():
                raise ValueError(f"Schreibziel im Fallordner ist ein symbolischer Link ({name})")
        with (job / "starten.log").open("w", encoding="utf-8") as log:
            with subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=sprachmodul.mit_sprache()) as prozess:
                self._warten(speicher, prozess, job, kennung, knoten, "lauf")
        return prozess.returncode == 0 and (job / "FERTIG").is_file()

    def einmal(self, speicher, knoten, schluessel):
        self._herzschlag(knoten)
        treffer = auftraege.uebernehmen(self.wurzel, knoten, schluessel, arten=ARTEN)
        if treffer is None:
            return False
        pfad, auftrag = treffer
        job = None
        zielstatus = "fertig"
        sprache = (auftrag.get("daten") or {}).get("sprache")
        marke = sprachmodul.ANFRAGE.set(sprache if isinstance(sprache, str) else None)
        try:
            daten = auftrag["daten"]
            fall = daten["fall"]
            rezept_sha = daten["recipe_sha256"]
            if not isinstance(rezept_sha, str) or not HASH.fullmatch(rezept_sha):
                raise ValueError("Ungültige Prüfsumme des Fallrezepts")
            job = self._job(fall)
            if (job / "FERTIG").exists():
                raise ValueError("Abgeschlossener Lauf bleibt unverändert")
            if auftrag["art"] == "fall_bauen":
                starten = daten["start_after_build"]
                if type(starten) is not bool:
                    raise ValueError("Ungültige Angabe zum Start nach Fallbau")
                self._rezept(job, rezept_sha)
                self._bauen(speicher, job, rezept_sha, auftrag["kennung"], knoten)
                bau_sha = None
            else:
                bau_sha = daten["build_sha256"]
                if not isinstance(bau_sha, str) or not HASH.fullmatch(bau_sha):
                    raise ValueError("Ungültige Prüfsumme des Bauprotokolls")
                starten = True
            _, _, pmeteo = self._baudaten(job, bau_sha256=bau_sha, rezept_sha256=rezept_sha)
            if starten:
                ok = self._rechnen(speicher, job, pmeteo, auftrag["kennung"], knoten)
            else:
                ok, zielstatus = True, "gebaut"
            ergebnis = {} if ok else {"fehler": "Modelllauf oder Ressourcenprüfung fehlgeschlagen"}
        except Meldung as e:
            ok, ergebnis = False, {"fehler": str(e), "message": e.objekt()}
        except (KeyError, OSError, TypeError, ValueError) as e:
            ok, ergebnis = False, {"fehler": str(e)}
        if job is not None:
            auftraege.status_schreiben(job, phase=zielstatus if ok else "abgebrochen",
                                      knoten=knoten, auftrag=auftrag["kennung"])
        auftraege.abschliessen(self.wurzel, pfad, ergebnis, ok=ok, knoten=knoten, auftrag=auftrag)
        sprachmodul.ANFRAGE.reset(marke)
        return True


def wartemeldung(erreichbar):
    if erreichbar:
        return Meldung("msg.run.queued_on_node", "Einzelrechnung wartet auf Übernahme durch den Rechenknoten")
    return Meldung("msg.run.node_unreachable", "Rechenknoten meldet sich nicht. Der Auftrag bleibt gespeichert")


def main(argv=None):
    from .speicher import Konfig, Speicher

    sprache = sprachmodul.argv_sprache(argv)
    parser = argparse.ArgumentParser(description=sprachmodul.text("cli.node.description", sprache=sprache))
    parser.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=sprache))
    parser.add_argument("--einmal", action="store_true", help=sprachmodul.text("cli.node.once", sprache=sprache))
    args = parser.parse_args(argv)
    k = Konfig()
    if k.rolle != "rechner":
        parser.error(sprachmodul.text("cli.node.role_required", sprache=sprache))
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
