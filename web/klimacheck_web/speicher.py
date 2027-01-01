"""Standorte, Szenarien und PALM-Fälle für die Weboberfläche (ohne Web-Abhängigkeiten).

Ablage (Pfade über Umgebungsvariablen, siehe Konfig):

  KC_PAKETE/<standort>/paket.json ...      Standortpakete (spec/standortpaket.md)
  KC_SZENARIEN/<standort>/<szenario>.json   {"name", "basis", "erstellt", "massnahmen": [...],
                                             "beschreibung", "fokus", "titel"}  (Beschreibung, Lernziel und
                                             Anzeigename, optional; titel seit 4b-1b, creu 26.12.2026)
  KC_JOBS/<fall>/                           PALM-Jobordner aus validation/palm/les_tag/fall_bauen.py

Das Szenario "ist" verweist auf den Standort oder ein ausdrücklich benanntes Basisszenario.
h_max wird über alle Szenarien eines Standorts bestimmt und an den Fallbau
übergeben (gleiches Gitter für alle Szenarien, Projektentscheidung 8.4).
"""
from __future__ import annotations

import fcntl
import json
import hashlib
import math
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import lru_cache, partial
from pathlib import Path

import numpy as np

from klimacheck_core import ablage, laufkennung as lk, laufzeit
from klimacheck_core import materialherkunft as mh
from klimacheck_core.domain import ausschneiden, h_max
from klimacheck_core.fallrezept import VORGABEN as FALLVORGABEN
from klimacheck_core.meldungen import Laufzeitfehler, Meldung, prozessmeldung
from klimacheck_core.palm_baum import PARAMETER, aufgeloest
from klimacheck_core.ressourcen import WAITING
from klimacheck_core.standort import Standort, lade_katalog, lage_synthetisch, pruefe, schreibe_paket
from klimacheck_core.szenario import anwenden

REPO = Path(__file__).resolve().parents[2]

FALL_BAUEN = REPO / "validation" / "palm" / "les_tag" / "fall_bauen.py"
NAME = re.compile(r"^[a-z0-9_]{1,24}$")
LEERPROJEKT_MIN_M = 10
LEERPROJEKT_MAX_M = 500


def modellstunden(sekunden: float) -> str:
    """Modellzeit als Stunden:Minuten, z. B. 10800 → 3:00 (Meldung zur Sicherung, creu 24.12.2026)."""
    minuten = int(round(sekunden / 60))
    return f"{minuten // 60}:{minuten % 60:02d}"


def wartedatei(job: Path) -> Path:
    neu = job / WAITING
    return neu if neu.is_file() else job / "WARTET"


def wartestatus(job: Path) -> dict:
    datei = wartedatei(job)
    with datei.open(encoding="utf-8", errors="replace") as f:
        inhalt = f.read(2048).strip()
    if datei.name == WAITING:
        return json.loads(inhalt)
    gruende = []
    for teil in inhalt.split("; "):
        m = re.fullmatch(r"Kerne: (\d+) belegt, (\d+) benötigt, Budget (\d+)", teil)
        if m:
            belegt, kerne, budget = map(int, m.groups())
            gruende.append(Meldung("msg.run.wait_cores", teil, cores_busy=belegt, cores=kerne, budget=budget).objekt())
        elif teil == "RAM: real verfügbarer Speicher reicht neben geschätztem Bedarf und freizuhaltender Reserve nicht":
            gruende.append(Meldung("msg.run.wait_ram", teil).objekt())
        elif teil == "Warte auf Ressourcenprüfung":
            return {"reasons": [], "message": Meldung("msg.run.waiting_for_check", teil).objekt(), "hinweis": inhalt}
        else:
            return {"reasons": [], "legacy_text": inhalt, "hinweis": inhalt}
    return {"reasons": gruende, "hinweis": inhalt}


def laufabbruchmeldung(job: Path, fall: str) -> Meldung | None:
    try:
        start = prozessmeldung((job / "starten.log").read_text(encoding="utf-8", errors="replace"))
    except FileNotFoundError:
        start = None
    if start is not None and start.code.startswith("msg.run."):
        return start
    return fallbaufehler(job, fall)


def fallbaufehler(job: Path, fall: str) -> Meldung | None:
    """Bei einem Abbruch vor dem Bauabschluss die Fachmeldung aus dem Baulog lesen."""
    if not (job / "ABGEBROCHEN").is_file() or (job / f"{fall}_fall.json").exists():
        return None
    try:
        log = (job / "fall_bauen.log").read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None
    return prozessmeldung(log) or Laufzeitfehler(
        "msg.case_build.build_failed", "fall_bauen fehlgeschlagen", case_id=fall)


def _pfad(v: str, standard: str) -> Path:
    return Path(os.environ.get(v, standard)).expanduser()


def palmrun_finden() -> str:
    """palmrun mit vollem Pfad: KC_PALMRUN, sonst PATH des Servers, sonst ~/dev/_palm_build/bin.
    Leer, wenn nicht gefunden; dann verweigert lauf_starten den Start mit Hinweis."""
    import shutil
    for k in (os.environ.get("KC_PALMRUN"), shutil.which("palmrun"),
              str(Path("~/dev/_palm_build/bin/palmrun").expanduser())):
        if k and os.access(k, os.X_OK):
            return str(Path(k).absolute())          # Link in _palm_build/bin nicht auflösen
    return ""


@dataclass
class Konfig:
    pakete: Path = field(default_factory=lambda: ablage.unter("KC_PAKETE", "pakete"))
    szenarien: Path = field(default_factory=lambda: ablage.unter("KC_SZENARIEN", "szenarien"))
    jobs: Path = field(default_factory=ablage.jobs)              # KC_JOBS, sonst KC_PALM_ARBEIT/JOBS
    palm_arbeit: Path = field(default_factory=ablage.laeufe)
    pmeteo_venv: Path = field(default_factory=lambda: _pfad("KC_PMETEO_VENV", "~/dev/_palm_meteo/.venv"))
    palmrun_optionen: str = field(default_factory=lambda: os.environ.get(
        "KC_PALMRUN_OPTIONEN", laufzeit.palmrun_optionen()))
    python: str = field(default_factory=lambda: os.environ.get("KC_PYTHON", sys.executable))
    protokoll: Path = field(default_factory=lambda: ablage.unter("KC_PROTOKOLL", "protokoll/web.jsonl"))
    batches: Path = field(default_factory=lambda: ablage.unter("KC_BATCHES", "batches"))
    # Datenwurzel mit projekte/ und gemeinsam/ (docs/ablage.md, KC_DATEN)
    daten: Path = field(default_factory=ablage.wurzel)
    palmrun: str = field(default_factory=palmrun_finden)
    rolle: str = field(default_factory=lambda: os.environ.get("KC_ROLLE", "gesamt"))
    knotenschluessel: Path = field(default_factory=lambda: _pfad(
        "KC_KNOTENSCHLUESSEL", "~/.config/klimacheck/knoten.schluessel"))

    def __post_init__(self):
        if self.rolle not in ("gesamt", "web", "rechner"):
            raise ValueError("KC_ROLLE muss gesamt, web oder rechner sein")
        if self.rolle == "web":
            self.palmrun = ""


def umgebung_im_paket(kopf: dict) -> dict | None:
    """Umgebung je Seite in m (klimacheck_core.fft_vorschau.umgebung_m); None bei unvollständigem Paketkopf."""
    from klimacheck_core.fft_vorschau import umgebung_m
    try:
        return umgebung_m(kopf)
    except (KeyError, TypeError, ValueError):
        return None


def lade_standort_datei(ordner: Path):
    """Standortpaket lesen (rasterio/geopandas) und auf dynamik_ausdehnung zuschneiden."""
    from klimacheck_core.standort import lade_paket
    s = lade_paket(ordner)
    kopf = json.loads((ordner / "paket.json").read_text(encoding="utf-8"))
    if "dynamik_ausdehnung" in kopf:
        s = ausschneiden(s, *kopf["dynamik_ausdehnung"])
    return s, kopf


_TRY = re.compile(r"^try\d{4}(?:_|$)")
_TRY_VARIANTE = {"somm": "sommer", "jahr": "mittel", "wint": "winter"}


def wetter_kurzform(antrieb_name: str) -> str:
    """Kurzform des Wetters (Anzeige der Laufkennung; vom 28.12. bis 29.12.2026 im Laufnamen), nur aus dem vorhandenen
    Namen: Vorsatz reihe_ weg,
    Datumsangaben (JJJJMMTT, auch JJJJMMTT-TT) weg, Kleinschreibung, nur a-z, 0-9 und _; bei TRY-Reihen
    (reihen_import.TRY_REIHEN: try<jahr>_<jahr|somm|wint>_<kachel>) die zwölfstellige Zellnummer weg und
    somm/jahr/wint als sommer/mittel/winter. Bleibt nichts übrig, der bereinigte Originalname."""
    def sauber(t):
        return re.sub(r"_+", "_", re.sub(r"[^a-z0-9_]", "_", t.lower())).strip("_")
    roh = str(antrieb_name or "")
    roh = roh[len("reihe_"):] if roh.lower().startswith("reihe_") else roh
    ohne_datum = re.sub(r"(?<!\d)\d{8}(?:-\d{2})?(?!\d)", "", roh)
    teile = [t for t in sauber(ohne_datum).split("_") if t]
    if teile and _TRY.match(teile[0]):
        teile = [_TRY_VARIANTE.get(t, t) for t in teile if not re.fullmatch(r"\d{12}", t)]
    return "_".join(teile) or sauber(antrieb_name or "")


class Speicher:
    def __init__(self, konfig: Konfig | None = None, lader=lade_standort_datei):
        self.k = konfig or Konfig()
        self.lader = lader
        self.katalog = lade_katalog()
        self._cache: dict[str, tuple[tuple, tuple]] = {}
        self._sperre = threading.RLock()  # Kopie und private Erstellerzuordnung gemeinsam abschließen.
        self._sperre_log = threading.Lock()
        self._prozesse: dict[str, subprocess.Popen] = {}
        self._tempo: dict[str, tuple] = {}     # Fall -> (Phase, Wandzeit, simulierte Zeit) der ersten Beobachtung

    def lokaler_auftrag(self):
        if self.k.rolle == "web":
            from .rechenknoten import nicht_verfuegbar
            raise nicht_verfuegbar()

    def gattungen(self) -> list[dict]:
        from klimacheck_core.palm_baum import gattungen
        return gattungen()

    # Protokoll -----------------------------------------------------------
    LOGDATEIEN = ("fall_bauen.log", "pmeteo.log", "palmrun.log", "lauf.log", "starten.log")

    def protokolliere(self, aktion: str, **daten) -> None:
        """Eine Zeile JSON je Aktion (Zeit UTC, Aktion, Daten); Fehler beim Schreiben nur melden."""
        try:
            self.k.protokoll.parent.mkdir(parents=True, exist_ok=True)
            z = {"zeit": datetime.now(timezone.utc).isoformat(timespec="seconds"), "aktion": aktion, **daten}
            zeile = json.dumps(z, ensure_ascii=False, default=str) + "\n"
            with self._sperre_log:
                # Sperre wie der Löschlauf (loeschlauf.py): Hat er die Datei inzwischen ausgetauscht, neu öffnen.
                while True:
                    with open(self.k.protokoll, "a", encoding="utf-8") as fh:
                        fcntl.flock(fh, fcntl.LOCK_EX)
                        if os.fstat(fh.fileno()).st_ino == os.stat(self.k.protokoll).st_ino:
                            fh.write(zeile)
                            break
        except OSError as e:
            from . import sprachmodul
            print(sprachmodul.text("cli.store.log_not_writable", {"error": str(e)}, sprachmodul.kommandozeilensprache()),
                  file=sys.stderr)

    @staticmethod
    def befehl_text(cmd) -> str:
        """Befehl als kopierbare Shell-Zeile."""
        return cmd if isinstance(cmd, str) else shlex.join(str(x) for x in cmd)

    def befehle_lesen(self, n: int = 50, standort: str | None = None) -> list[dict]:
        """Protokolleinträge mit ausgeführten Befehlen (Feld befehle), die n neuesten, neueste zuletzt."""
        return [z for z in self.protokoll_lesen(100000, standort) if z.get("befehle")][:n][::-1]

    def protokoll_lesen(self, n: int = 100, standort: str | None = None) -> list[dict]:
        if not self.k.protokoll.exists():
            return []
        zeilen = [json.loads(z) for z in self.k.protokoll.read_text(encoding="utf-8").splitlines() if z.strip()]
        if standort:
            zeilen = [z for z in zeilen if z.get("standort") in (standort, None)]
        return zeilen[-n:][::-1]

    def _gebietsmitte(self, sid: str) -> dict | None:
        """Breite und Länge der Gebietsmitte aus der Paket-Georeferenz (standort.lage_aus_paket), sonst None."""
        from klimacheck_core.standort import lage_aus_paket
        try:
            lage = lage_aus_paket(self.paket_ordner(sid))
        except Exception:                     # noqa: BLE001 – ohne Georeferenz zeigt das Formular keinen Vorschlag
            return None
        return {"breite": lage["breite"], "laenge": lage["laenge"]}

    def fall_profile(self, fall: str, sprache: str = "de") -> dict:
        """Stündliche Randprofile des Falls (wie an PALM-meteo übergeben) bis zum Modelloberrand."""
        from . import sprachmodul
        from klimacheck_core.antrieb import (antrieb_aus_fall, reihe_laden, reihenprofile, richtung_modellrahmen,
                                             stundenprofile)
        job = self.k.jobs / self._fall(fall)
        f = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        a = f.get("antrieb") or json.loads((job / f"{fall}_antrieb.json").read_text(encoding="utf-8"))["werte"]
        antrieb = antrieb_aus_fall(a)       # Windfelder wie gerechnet (Bezugshöhe, Projektleiter 22.12.2026, B7)
        modus = f.get("modus", "les")
        von, bis = f["les_ortszeit"]
        stunden = list(range(von, bis + 1)) if modus != "oberflaeche" else list(range(24))
        reihenpfad = job / f"{fall}_antrieb_reihe.json"
        if modus == "les" and f.get("antrieb_reihe") and reihenpfad.is_file():
            reihe = reihe_laden(reihenpfad)
            # q wie gerechnet (DECISIONS 21.12., S0-2, Block A): mit p_boden nur bei fall.json druck.q == "p_boden",
            # ältere Fälle mit dem Druck je Stunde
            q_druck = "fall" if (f.get("druck") or {}).get("q") == "p_boden" else "stunde"
            # u, v wie gerechnet (DECISIONS W2): Richtung je Stunde im Modellrahmen bei richtung_regel „var“
            richtung = None
            if (f.get("windregel") or {}).get("richtung_regel") == "var" and reihe.richtung_fall is not None:
                richtung = richtung_modellrahmen(reihe.richtung_fall, f.get("drehung_grad") or 0.0)
            p = reihenprofile(reihe, antrieb, q_druck=q_druck, richtung=richtung)
            i = reihe.index(datetime.fromisoformat(f["origin_utc"]))
            zeilen = range(i, i + len(stunden))
        else:
            from klimacheck_core.antrieb import RICHTUNG_OHNE_WIRKUNG_OFL      # Ergänzung zu W2 (28.12.2026)
            p = stundenprofile(antrieb, rechenachse=modus == "oberflaeche"
                               and f.get("richtung_herkunft") == RICHTUNG_OHNE_WIRKUNG_OFL)
            zeilen = [h % 24 for h in stunden]
        oben = f.get("gitter", {}).get("oberrand", 300.0)
        sel = p["z"] <= max(oben, 10.0) + 1e-6
        namelist = job / "INPUT" / f"{fall}_p3d"
        return {"fall": fall, "modus": modus, "antrieb": a, "oberrand_m": oben,
                "z_m": [float(z) for z in p["z"][sel]], "stunden": stunden,
                "theta_c": [[round(float(v) - 273.15, 2) for v in p["pt"][i][sel]] for i in zeilen],
                "q_gkg": [[round(float(v) * 1000, 2) for v in p["qv"][i][sel]] for i in zeilen],
                "wind": [[round(float(np.hypot(u, v)), 2) for u, v in zip(p["u"][i][sel], p["v"][i][sel])]
                         for i in zeilen],
                # u, v im Modellrahmen wie an PALM-meteo übergeben (DECISIONS W2, F-f)
                "u_ms": [[round(float(v), 2) for v in p["u"][i][sel]] for i in zeilen],
                "v_ms": [[round(float(v), 2) for v in p["v"][i][sel]] for i in zeilen],
                "richtung_regel": (f.get("windregel") or {}).get("richtung_regel", "fix"),
                "t2m_c": [round(float(p["t"][i]), 2) for i in zeilen],
                "rh": [round(float(p["rh"][i]), 1) for i in zeilen],
                "zi_m": [round(float(p["zi"][i])) for i in zeilen],
                "namelist": namelist.read_text(encoding="utf-8") if namelist.is_file() else None,
                "hinweis": sprachmodul.text(
                    "ui.runs.profile_hint_" + {"oberflaeche": "surface", "rans": "rans"}.get(modus, "les"),
                    sprache=sprache)}

    def log_oeffnen(self, fall: str, datei: str) -> dict:
        """Log im Standardeditor des Rechners öffnen (xdg-open; Server läuft lokal)."""
        self.lokaler_auftrag()
        pfad = self.lauf_log(fall, datei, 1)["datei"]
        if not Path(pfad).exists():
            name = Path(pfad).name
            raise Meldung("msg.run.log_not_yet_written", f"{name} gibt es noch nicht",
                          log_file=name, nur_protokoll={"path": pfad})
        subprocess.Popen(["xdg-open", pfad], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        self.protokolliere("log_geoeffnet", fall=fall, befehle=[self.befehl_text(["xdg-open", pfad])])
        return {"geoeffnet": pfad}

    def berechnen(self, sid: str, name: str, **kw) -> dict:
        """Fall bauen und zum gemeinsamen Ressourcenscheduler geben."""
        f = self.fall_bauen(sid, name, **kw)
        f["status"] = self.lauf_starten(f["fall"])
        return f

    def lauf_log(self, fall: str, datei: str, zeilen: int = 200) -> dict:
        job = self.k.jobs / self._fall(fall)
        if datei not in self.LOGDATEIEN:
            raise Meldung("msg.common.value_not_allowed", f"Log {datei!r} unbekannt; erlaubt {self.LOGDATEIEN}",
                          field="log_file", value=datei, allowed=list(self.LOGDATEIEN))
        d = job / datei
        if self.k.rolle != "web" and datei == "palmrun.log" and not d.exists():                # von Hand gestartete Läufe
            d = self.k.palm_arbeit / f"{fall}.log"
        text = d.read_text(errors="replace").splitlines()[-zeilen:] if d.exists() else []
        return {"fall": fall, "datei": str(d), "zeilen": text, "vorhanden": d.exists()}

    # Notiz und Bericht je Lauf (laufnotiz.py): Notiz frei änderbar, Bericht unveränderlich -------------
    def lauf_notiz(self, fall: str) -> dict:
        from . import laufnotiz as ln
        job = self.k.jobs / self._fall(fall)
        d = ln.datei(job, fall)
        n = ln.lesen_text(d.read_text(encoding="utf-8", errors="replace")) if d.exists() else {"zweck": "", "tags": [], "text": ""}
        k = job / f"{fall}_kennzeichnung.json"
        kenn = json.loads(k.read_text(encoding="utf-8")) if k.exists() else {}
        _, sprachen = self._lauf_bericht_quelle(job, fall)
        return {"fall": fall, **n, "vorhanden": d.exists(), "datei": d.name,
                "geaendert_utc": datetime.fromtimestamp(d.stat().st_mtime, timezone.utc).isoformat(timespec="seconds") if d.exists() else None,
                "kennzeichnung": {"zweck": kenn.get("zweck", ""), "tags": kenn.get("tags", [])},
                "bericht": bool(sprachen), "bericht_sprachen": sprachen}

    def lauf_notiz_schreiben(self, fall: str, text: str, zweck: str, tags: list[str]) -> dict:
        from . import laufnotiz as ln
        from .ablegen import ziel_ordner
        job = self.k.jobs / self._fall(fall)
        text, zweck, tags = ln.pruefen(text, zweck, tags)
        inhalt = ln.format_text(fall, text, zweck, tags)
        ziele = [ln.datei(job, fall)]
        abl = ziel_ordner(self.k.daten, job, fall)
        if abl.is_dir():                                        # schon abgelegt: dort mitschreiben (nicht in ablage.json)
            ziele.append(abl / "notiz.md")
        for z in ziele:
            tmp = z.with_name(z.name + ".tmp")
            tmp.write_text(inhalt, encoding="utf-8")
            os.replace(tmp, z)
        self.protokolliere("lauf_notiz", fall=fall, zeichen=len(text), zweck=zweck, tags=tags)
        return self.lauf_notiz(fall)

    def _lauf_bericht_quelle(self, job: Path, fall: str) -> tuple[Path | None, tuple[str, ...]]:
        from . import run_report
        from .ablegen import ziel_ordner

        archiv = ziel_ordner(self.k.daten, job, fall)
        bundle = run_report.report_for_run(self.k.daten, fall, archiv)
        if bundle is not None:
            return bundle, run_report.LANGUAGES
        ordner = (job, archiv) if archiv.resolve().is_relative_to(self.k.daten.resolve()) else (job,)
        for name in (f"{fall}_bericht_v2.html", f"{fall}_bericht.html"):
            for pfad in ordner:
                datei = pfad / name
                if datei.is_file():
                    return datei, ("de",)
        return None, ()

    def lauf_bericht_datei(self, fall: str, *, sprache: str = "de", datei: str = "html") -> Path:
        from . import run_report

        job = self.k.jobs / self._fall(fall)
        quelle, sprachen = self._lauf_bericht_quelle(job, fall)
        if quelle is not None and quelle.is_dir():
            sprache = sprache if sprache in sprachen else "de"
            return run_report.verify_report_files(quelle)[f"{sprache}.html" if datei == "html" else datei]
        if quelle is not None and datei == "html":
            return quelle
        raise Meldung("msg.run.report_not_yet_created",
                      f"Zu {fall} gibt es noch keinen Bericht; er entsteht beim Ablegen nach dem Lauf",
                      case_id=fall)

    def _vergleichsbericht_dateien(self, job_a: Path, fall_a: str, fall_b: str) -> dict[str, Path] | None:
        from . import bericht as br
        from .ablegen import ziel_ordner

        archiv = ziel_ordner(self.k.daten, job_a, fall_a)
        ordner = (job_a / "vergleich", archiv / "vergleich") if archiv.resolve().is_relative_to(
            self.k.daten.resolve()) else (job_a / "vergleich",)
        for pfad in ordner:
            dateien = br.pruefe_vergleichsbericht(pfad, fall_a, fall_b)
            if dateien is not None:
                return dateien
        return None

    def vergleichsbericht_datei(self, fall: str, vergleich: str, *, sprache: str = "de", datei: str = "html") -> Path:
        fall_a, fall_b = self._fall(fall), self._fall(vergleich)
        dateien = self._vergleichsbericht_dateien(self.k.jobs / fall_a, fall_a, fall_b)
        if dateien is not None:
            if datei == "html":
                return dateien.get(f"{sprache}.html") or dateien.get("de.html") or dateien["html"]
            return dateien[datei]
        raise Meldung("msg.run.comparison_report_not_yet_created",
                      f"Für {fall_a} und {fall_b} liegt noch kein Vergleichsbericht vor.",
                      base_run=fall_a, scenario_run=fall_b)

    def vergleichsbericht_erzeugen(self, fall: str, vergleich: str) -> dict:
        from . import bericht as br

        fall_a, fall_b = self._fall(fall), self._fall(vergleich)
        job_a, job_b = self.k.jobs / fall_a, self.k.jobs / fall_b
        with self._sperre:
            dateien = self._vergleichsbericht_dateien(job_a, fall_a, fall_b)
            if dateien is None:
                try:
                    br.vergleich(job_a, fall_a, job_b, fall_b)
                except FileExistsError:
                    # Der CLI-Aufruf oder ein anderer Serverprozess kann gleichzeitig veröffentlichen.
                    dateien = self._vergleichsbericht_dateien(job_a, fall_a, fall_b)
                    if dateien is None:
                        raise
                else:
                    self.protokolliere("vergleichsbericht", fall=fall_a, vergleich=fall_b)
                    dateien = self._vergleichsbericht_dateien(job_a, fall_a, fall_b)
                    if dateien is None:
                        raise Meldung("msg.run.comparison_report_not_yet_created",
                                      f"Für {fall_a} und {fall_b} liegt noch kein Vergleichsbericht vor.",
                                      base_run=fall_a, scenario_run=fall_b)
        sprachen = [s for s in ("de", "en") if f"{s}.html" in dateien] or ["de"]
        return {"fall": fall_a, "vergleich": fall_b, "vorhanden": True, "sprachen": sprachen}

    # Ablage (docs/ablage.md): projekte/<id>/ zuerst, sonst die alte Ablage pakete/<id>, szenarien/<id>
    @property
    def daten(self) -> Path:
        return self.k.daten

    def _projekt(self, sid: str) -> Path:
        return self.daten / "projekte" / sid

    def standort_von(self, sid: str) -> str:
        """Standort eines Projekts (docs/ablage.md, Standort und Projekt): eigenes Paket, sonst der Verweis
        "standort" in projekt.json (Projekt ohne Paket, z. B. eine Schülergruppe am selben Hof)."""
        if (self._projekt(sid) / "paket" / "paket.json").exists():
            return sid
        pj = self._projekt(sid) / "projekt.json"
        if pj.exists():
            ref = json.loads(pj.read_text(encoding="utf-8")).get("standort")
            if ref and ref != sid and "/" not in ref and not ref.startswith(".") and (
                    (self._projekt(ref) / "paket" / "paket.json").exists() or (self.k.pakete / ref / "paket.json").exists()):
                return ref                                         # auch ein Paket der Altablage (legacy_hof)
        return sid

    def standort_ordner(self, sid: str) -> Path:
        """Ordner des Standorts (Paket, Eingaben, Pläne, kuratiertes Klima); bei eigenem Paket das Projekt selbst."""
        return self._projekt(self.standort_von(sid))

    def paket_ordner(self, sid: str) -> Path:
        ref = self.standort_von(sid)
        p = self._projekt(ref) / "paket"
        return p if (p / "paket.json").exists() else self.k.pakete / ref

    def projekt_anlegen(self, name: str, standort: str, titel: str = "", kuerzel: str | None = None) -> Path:
        """Neues Projekt an einem vorhandenen Standort (Schülergruppe, eigene Fragestellung): projekt.json mit
        Verweis, leeres varianten/. Klimabedingungen und Rechnungen des Standort-Projekts werden übernommen;
        Messreihen als Verweis ../<standort>/… (kuratiert beim Standort, nicht kopiert)."""
        if not NAME.match(name or ""):
            raise Meldung("msg.project.project_name_invalid", "Projektname: 1–24 Zeichen a–z, 0–9, _",
                              max_length=24)
        o = self._projekt(name)
        if o.exists():
            raise Meldung("msg.project.project_exists", f"Projekt {name} gibt es schon",
                              project_id=name)
        self._sid(standort)
        ref = self.standort_von(standort)
        quelle = self._projekt(ref) / "projekt.json"
        q = json.loads(quelle.read_text(encoding="utf-8")) if quelle.exists() else {}
        klima = []
        for k in q.get("klima", []):
            k = dict(k)
            for f in ("rezept", "reihe"):
                if k.get(f) and not Path(k[f]).is_absolute() and not k[f].startswith("~"):
                    k[f] = str(Path("..") / ref / k[f]) if not k[f].startswith("../") else k[f]
            klima.append(k)
        titel = titel or f"Projekt {name} am Standort {ref}"
        d = {"titel": titel, "kuerzel": self.kuerzel_neu(titel, kuerzel), "standort": ref, "varianten": [],
             "klima": klima, "rechnung": list(q.get("rechnung", [])), "batch": f"{name}_projekt",
             "angelegt": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        (o / "varianten").mkdir(parents=True)
        (o / "projekt.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        self.protokolliere("projekt_angelegt", projekt=name, standort=ref)
        return o

    def leerprojekt_anlegen(self, name, titel, breite, laenge, breite_m, laenge_m, registrieren=None, kuerzel=None):
        """Eigenes Standortpaket mit Rasen-Fallback, zentriert auf den WGS84-Koordinaten."""
        from pyproj import Transformer

        if not NAME.fullmatch(name):
            raise Meldung("msg.project.project_name_invalid", "Projektname: 1–24 Zeichen a–z, 0–9, _", max_length=24)
        titel = titel.strip()
        if not 1 <= len(titel) <= 100 or any(ord(c) < 32 for c in titel):
            raise Meldung("msg.access.project_title_invalid", "Titel: 1–100 Zeichen ohne Steuerzeichen", max_length=100)
        if not (47 <= breite <= 56 and 5 <= laenge <= 16):
            raise Meldung("msg.project.blank_center_invalid", "Mittelpunkt als WGS84-Koordinaten für Deutschland eingeben")
        if not all(type(wert) is int and LEERPROJEKT_MIN_M <= wert <= LEERPROJEKT_MAX_M for wert in (breite_m, laenge_m)):
            raise Meldung("msg.project.blank_extent_invalid", "Ausdehnung je Richtung in ganzen Metern zwischen 10 und 500",
                          min_m=LEERPROJEKT_MIN_M, max_m=LEERPROJEKT_MAX_M)
        epsg = 25832 if laenge < 12 else 25833
        x, y = Transformer.from_crs(4326, epsg, always_xy=True).transform(laenge, breite)
        if not (math.isfinite(x) and math.isfinite(y)):
            raise Meldung("msg.project.blank_center_invalid", "Mittelpunkt als WGS84-Koordinaten für Deutschland eingeben")

        form = (laenge_m, breite_m)
        katalog = lade_katalog()
        rasen = next(int(code) for code, material in katalog["materialien"].items() if material["name"] == "rasen")
        s = Standort(titel, breite, laenge, epsg, x - breite_m / 2, y - laenge_m / 2, 1.0,
                     np.zeros(form, dtype=np.float32), np.full(form, rasen, dtype=np.uint8),
                     np.full(form, 3, dtype=np.uint8), katalog_version=katalog["katalog_version"])
        ziel = self._projekt(name)
        with self._sperre:
            if ziel.exists() or (self.k.pakete / name / "paket.json").is_file():
                raise Meldung("msg.project.project_exists", f"Projekt {name} gibt es schon", project_id=name)
            ziel.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix=".leerprojekt-", dir=ziel.parent) as temp:
                entwurf = Path(temp) / name
                paket = schreibe_paket(s, entwurf / "paket", kopf_extra={
                    "dynamik_ausdehnung": [0, laenge_m, 0, breite_m], "kontextumfang_m": 0, "leerprojekt": True,
                }, quellen=[
                    {"inhalt": "Mittelpunkt", "quelle": "WGS84-Koordinaten aus der Projekteingabe"},
                    {"inhalt": "Boden und Topografie", "quelle": "Modellvorgabe: kurzer Rasen über mittlerem Boden, eben", "herkunft": 3},
                ])
                (paket / "PRUEFSUMMEN.sha256").write_text("".join(
                    f"{ablage.sha256(datei)}  {datei.name}\n" for datei in sorted(paket.iterdir())
                ), encoding="utf-8")
                (entwurf / "varianten").mkdir()
                projekt = {"titel": titel, "kuerzel": self.kuerzel_neu(titel, kuerzel), "varianten": [], "klima": [],
                           "rechnung": [], "batch": f"{name}_projekt",
                           "angelegt": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                (entwurf / "projekt.json").write_text(json.dumps(projekt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                if registrieren is None:
                    entwurf.rename(ziel)
                else:
                    registrieren(lambda: entwurf.rename(ziel))
        self.protokolliere("leerprojekt_angelegt", projekt=name)
        return ziel

    def _varianten(self, sid: str) -> Path:
        return self._projekt(sid) / "varianten" if self._projekt(sid).is_dir() else self.k.szenarien / sid

    # Standorte -----------------------------------------------------------
    def standorte(self) -> list[dict]:
        aus, gesehen = [], set()
        verweise = [(pj.parent.name, pj) for pj in sorted(self.daten.glob("projekte/*/projekt.json"))
                    if not (pj.parent / "paket").is_dir()]
        for sid, pj in verweise:                                   # Projekte an einem fremden Standort
            ref = self.standort_von(sid)
            if ref != sid:
                kopf = json.loads((self.paket_ordner(sid) / "paket.json").read_text(encoding="utf-8"))
                titel = json.loads(pj.read_text(encoding="utf-8")).get("titel")
                gesehen.add(sid)
                aus.append({"id": sid, "name": titel or f"{sid} ({kopf.get('name') or ref})",
                            "kuerzel": self.projekt_kuerzel(sid, festhalten=False), "zellen": [kopf["spalten"], kopf["zeilen"]], "dynamik_ausdehnung": kopf.get("dynamik_ausdehnung"),
                            "erstellt": kopf.get("erstellt"), "ablage": "projekt", "standort": ref})
        for p in sorted(self.daten.glob("projekte/*/paket/paket.json")) + sorted(self.k.pakete.glob("*/paket.json")):
            sid = p.parent.parent.name if p.parent.name == "paket" and p.parent.parent.parent.name == "projekte" \
                else p.parent.name
            if sid in gesehen:
                continue
            gesehen.add(sid)
            kopf = json.loads(p.read_text(encoding="utf-8"))
            neben = self.k.pakete / sid / "projekt.json"               # Altablage: Titel neben paket.json (legacy_hof)
            titel = json.loads(neben.read_text(encoding="utf-8")).get("titel") if p.parent.name != "paket" \
                and neben.is_file() else None
            aus.append({"id": sid, "name": titel or kopf.get("name"), "kuerzel": self.projekt_kuerzel(sid, festhalten=False),
                        "zellen": [kopf["spalten"], kopf["zeilen"]],
                        "dynamik_ausdehnung": kopf.get("dynamik_ausdehnung"), "erstellt": kopf.get("erstellt"),
                        "ablage": "projekt" if p.parent.name == "paket" else "alt"})
        return sorted(aus, key=lambda d: d["id"])

    def _projektarchiv_datei(self) -> Path:
        return self.daten / "gemeinsam" / "projektarchiv.json"

    def projektarchiv(self) -> set[str]:
        try:
            archiv = json.loads(self._projektarchiv_datei().read_text(encoding="utf-8"))
        except FileNotFoundError:
            return set()
        except ValueError as e:
            raise Meldung("msg.project.archive_invalid", "Die Projektarchiv-Datei ist ungültig") from e
        if not isinstance(archiv, list) or not all(isinstance(sid, str) for sid in archiv):
            raise Meldung("msg.project.archive_invalid", "Die Projektarchiv-Datei ist ungültig")
        return set(archiv)

    def projekt_archivieren(self, sid: str, archiviert: bool) -> None:
        with self._sperre:
            self._sid(sid)
            archiv = self.projektarchiv()
            if (sid in archiv) == archiviert:
                return
            if archiviert:
                archiv.add(sid)
            else:
                archiv.remove(sid)
            datei = self._projektarchiv_datei()
            datei.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                             dir=datei.parent, prefix=".projektarchiv-", delete=False) as tmp:
                temp = Path(tmp.name)
            try:
                temp.write_text(json.dumps(sorted(archiv), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                temp.replace(datei)
            finally:
                temp.unlink(missing_ok=True)
        self.protokolliere("projekt_archivstatus_geaendert", standort=sid, archiviert=archiviert)

    def _sid(self, sid: str) -> str:
        if not sid or "/" in sid or sid.startswith(".") or not (self.paket_ordner(sid) / "paket.json").exists():
            raise Meldung("msg.project.project_unknown", f"Standort {sid!r} unbekannt",
                              project_id=sid)
        return sid

    def standort(self, sid: str):
        self._sid(sid)
        ordner = self.paket_ordner(sid)
        k = str(ordner)                                 # Projekte am selben Standort teilen das geladene Paket
        with self._sperre:
            signatur = self._paket_signatur(ordner)
            geladen = self._cache.get(k)
            if geladen is None or geladen[0] != signatur:
                while True:
                    daten = self.lader(ordner)
                    nachher = self._paket_signatur(ordner)
                    if nachher == signatur:
                        self._cache[k] = (signatur, daten)
                        break
                    # Während des Ladens wurde ausgetauscht. Den vollständig neuen Stand laden.
                    signatur = nachher
            return self._cache[k][1]

    @staticmethod
    def _paket_signatur(ordner: Path) -> tuple:
        """Änderungen am Paket unter demselben Pfad erkennen, auch atomaren Dateiaustausch."""
        signatur = []
        for pfad in sorted(ordner.rglob("*")):
            try:
                st = pfad.stat()
            except FileNotFoundError:                   # gerade ausgetauschte Datei
                continue
            if pfad.is_file():
                signatur.append((str(pfad.relative_to(ordner)), st.st_ino, st.st_size, st.st_mtime_ns))
        return tuple(signatur)

    # Szenarien -----------------------------------------------------------
    def _sz_datei(self, sid: str, name: str) -> Path:
        self._sid(sid)
        if not NAME.match(name):
            raise Meldung("msg.scenario.scenario_name_invalid", "Szenarioname: 1–24 Zeichen a–z, 0–9, _",
                              max_length=24)
        return self._varianten(sid) / f"{name}.json"

    def szenarien(self, sid: str) -> list[str]:
        self._sid(sid)
        return ["ist"] + sorted(p.stem for p in self._varianten(sid).glob("*.json") if p.stem != "ist")

    def szenario(self, sid: str, name: str, kopf: dict | None = None) -> dict:
        """``kopf``: bereits gelesener Paketkopf, damit ein Aufrufer bei einem Paketstand bleibt."""
        if name == "ist":
            self._sid(sid)
            # Eigenständige Projektkopien halten auch einen kartierten Ist-Zustand lokal.
            ist = self._projekt(sid) / "ist.json"
            if ist.is_file():
                return json.loads(ist.read_text(encoding="utf-8"))
            name_basis = (self.standort(sid)[1] if kopf is None else kopf).get("basis_szenario")
            if not name_basis:
                return {"name": "ist", "basis": sid, "massnahmen": []}
            d = self._sz_datei(self.standort_von(sid), name_basis)
        else:
            d = self._sz_datei(sid, name)
        if not d.exists():
            raise Meldung("msg.scenario.scenario_not_found", f"Szenario {name!r} gibt es nicht",
                              scenario_name=name)
        return json.loads(d.read_text(encoding="utf-8"))

    def _speichern(self, sid: str, sz: dict) -> None:
        d = self._sz_datei(sid, sz["name"])
        d.parent.mkdir(parents=True, exist_ok=True)
        if d.exists():
            import hashlib
            import tempfile
            import time
            ziel = d.parent / ".verlauf" / sz["name"]
            ziel.mkdir(parents=True, exist_ok=True)
            if not ziel.resolve().is_relative_to(d.parent.resolve()):
                raise Meldung("msg.scenario.backup_outside_project", "Szenariosicherung liegt außerhalb des Projekts")
            name = None
            try:
                h = hashlib.sha256()
                with d.open("rb") as quelle, tempfile.NamedTemporaryFile(dir=ziel, prefix=".", suffix=".tmp", delete=False) as f:
                    name = f.name
                    for block in iter(lambda: quelle.read(1024 * 1024), b""):
                        h.update(block);f.write(block)
                    f.flush();os.fsync(f.fileno())
                os.link(name, ziel / f"{time.time_ns()}-{h.hexdigest()}.json")
            finally:
                if name:
                    Path(name).unlink(missing_ok=True)
        tmp = d.with_suffix(".tmp")
        tmp.write_text(json.dumps(sz, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(d)

    def szenario_versionen(self, sid, name):
        basis = self._sz_datei(sid, name).parent / ".verlauf" / name
        if not basis.resolve().is_relative_to(self._varianten(sid).resolve()):
            raise Meldung("msg.scenario.backup_outside_project", "Szenariosicherung liegt außerhalb des Projekts")
        dateien = sorted(basis.glob("*.json"), reverse=True)
        return {"gesamt": len(dateien), "versionen": [
            {"id": p.stem, "bytes": p.stat().st_size,
             "zeit": datetime.fromtimestamp(int(p.stem.split('-')[0])/1e9, timezone.utc).isoformat()}
            for p in dateien[:200] if re.fullmatch(r"[0-9]{1,20}-[a-f0-9]{64}", p.stem)]}

    def szenario_version(self, sid, name, version):
        import hashlib
        if not re.fullmatch(r"[0-9]{1,20}-[a-f0-9]{64}", version):
            raise Meldung("msg.scenario.version_invalid", "Ungültige Szenarioversion")
        d = self._sz_datei(sid, name).parent / ".verlauf" / name / (version + ".json")
        if not d.resolve().is_relative_to(self._varianten(sid).resolve()):
            raise Meldung("msg.scenario.backup_outside_project", "Szenariosicherung liegt außerhalb des Projekts")
        with d.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != version.split('-')[1]:
                raise Meldung("msg.scenario.backup_checksum_mismatch", "Sicherung verändert: Prüfsumme stimmt nicht")
        return json.loads(d.read_text(encoding="utf-8"))

    def neues_szenario(self, sid: str, name: str, kopie_von: str = "ist", titel: str | None = None) -> dict:
        """titel: Anzeigename mit Umlauten und Leerzeichen (Stufe Einfach, 4b-1b); die Kennung ist name."""
        if titel is not None:
            titel = " ".join(titel.split())
            if not 0 < len(titel) <= 60 or any(ord(c) < 32 for c in titel):
                raise Meldung("msg.scenario.title_invalid", "Name der Idee: 1 bis 60 Zeichen", max_length=60)
        with self._sperre:
            if name == "ist" or self._sz_datei(sid, name).exists():
                raise Meldung("msg.scenario.scenario_exists", f"Szenario {name!r} existiert bereits",
                              scenario_name=name)
            alt = self.szenario(sid, kopie_von)
            sz = {"name": name, "basis": sid, "kopie_von": kopie_von,
                  "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "massnahmen": list(alt["massnahmen"]), **({"titel": titel} if titel else {})}
            self._speichern(sid, sz)
        self.protokolliere("szenario_angelegt", standort=sid, szenario=name, kopie_von=kopie_von)
        return sz

    def szenario_beschreiben(self, sid: str, name: str, beschreibung: str, fokus: str) -> dict:
        """Beschreibung und Lernziel (Fokus) einer Variante; der Ist-Zustand hat keine eigene Datei."""
        if name == "ist":
            raise Meldung("msg.scenario.baseline_no_description", "Der Ist-Zustand bekommt keine Beschreibung; eine Variante anlegen")
        for feld, wert, maximum in (("scenario.description", beschreibung, 2000), ("scenario.focus", fokus, 300)):
            if len(wert) > maximum:
                raise Meldung("msg.common.too_long", "Beschreibung höchstens 2000, Lernziel höchstens 300 Zeichen",
                              field=feld, max_length=maximum)
        with self._sperre:
            sz = self.szenario(sid, name)
            sz["beschreibung"], sz["fokus"] = beschreibung.strip(), fokus.strip()
            self._speichern(sid, sz)
        self.protokolliere("szenario_beschrieben", standort=sid, szenario=name)
        return sz

    @lru_cache(maxsize=32)
    def _kartierbasis_sha256(self, ordner, signatur):
        h = hashlib.sha256()
        for relativ, *_ in signatur:
            h.update(f'{ablage.sha256(ordner / relativ)}  {relativ}\n'.encode('utf-8'))
        return h.hexdigest()

    def _kartierung_signatur(self, sid, sz):
        ordner = self.paket_ordner(sid)
        daten = (self._kartierbasis_sha256(ordner, self._paket_signatur(ordner)), self.katalog, sz['massnahmen'])
        return hashlib.sha256(json.dumps(daten, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()

    def kartierung_bestaetigen(self, sid, name):
        with self._sperre:
            s, kopf = self.standort(sid)
            if name == 'ist' or not kopf.get('opendata_import'):
                raise Meldung('msg.scenario.mapping_confirmation_requires_copy', 'Wähle ein bearbeitbares Szenario aus der OpenData-Importbasis.')
            sz = self.szenario(sid, name)
            self._erfassung(sid, None, sz['massnahmen'])        # A2: bestätigt wird nur eine regelgerechte Kartierung
            sz['kartierung_bestaetigt'] = {'sha256': self._kartierung_signatur(sid, sz),
                                           'zeit': datetime.now(timezone.utc).isoformat(timespec='seconds')}
            self._speichern(sid, sz)
        self.protokolliere('kartierung_bestaetigt', standort=sid, szenario=name, **sz['kartierung_bestaetigt'])

    def kartierungsstatus(self, sid, sz):
        bestaetigung = sz.get('kartierung_bestaetigt')
        if bestaetigung and bestaetigung.get('sha256') == self._kartierung_signatur(sid, sz):
            return bestaetigung
        return None

    def loesche_szenario(self, sid: str, name: str) -> None:
        if name == "ist":
            raise Meldung("msg.scenario.baseline_not_deletable", "Ist-Zustand kann nicht gelöscht werden")
        d = self._sz_datei(sid, name)
        d.rename(d.with_suffix(".geloescht"))            # nichts endgültig löschen
        self.protokolliere("szenario_geloescht", standort=sid, szenario=name, datei=str(d.with_suffix(".geloescht")))

    def dom_kronenkreis(self, sid: str, name: str, x: float, y: float, radius: float) -> dict:
        from klimacheck_core import dom_baum
        _, kopf = self.standort(sid)
        szene, _ = self.angewendet(sid, name)
        return dom_baum.vorschlag(self.paket_ordner(sid), kopf, szene, x, y, radius)

    def massnahme(self, sid: str, name: str, m: dict, *, dom_radius_m: float | None = None,
                 baum_index: int | None = None, baum_vorher: dict | None = None,
                 materialauswahl: dict | None = None, gebaeude_vorher: str | None = None,
                 hoehen: dict | None = None) -> dict:
        if name == "ist":
            raise Meldung("msg.scenario.baseline_no_interventions", "Maßnahmen nur in einem Szenario, nicht im Ist-Zustand")
        with self._sperre:
            sz = self.szenario(sid, name)
            if gebaeude_vorher is not None:
                from .materialeditor import gebaeude
                if m.get('typ') != 'gebaeude_aendern' or gebaeude(self, sid, name, m['x'], m['y'])['sha256'] != gebaeude_vorher:
                    raise Meldung('msg.material_editor.conflict', 'Die Gebäudegruppe wurde inzwischen geändert. Neu auswählen.')
            if materialauswahl:
                from .materialeditor import Materialeditor
                from . import profile
                m = Materialeditor(self.k.daten).binden(self, sid, name, m, materialauswahl)
                profile.massnahmen_pruefen(profile.AKTUELL.get(), [m])
            if m.get("typ") == "belag":
                m = {**m, "stammzellen": "behalten"}       # A6: neue Belagsmaßnahme lässt Stammzellen offen
            neu = list(sz["massnahmen"])
            if dom_radius_m is not None:
                if m.get("typ") != "palm_baum":
                    raise Meldung("msg.dom.palm_required", "Ein DOM-Kronenkreis gehört zu einem PALM-Baum")
                masse = self.dom_kronenkreis(sid, name, m["x"], m["y"], dom_radius_m)
                if any(m.get(k) != masse[k] for k in ("hoehe", "kronendurchmesser")):
                    raise Meldung("msg.dom.preview_changed", "Zeichne den Kreis erneut und prüfe die aktuellen Maße")
                m = {**m, "dom_kronenkreis": masse}
            if baum_index is None:
                nr = len(neu)
                neu.append(m)
            else:
                nr = baum_index
                felder = {"gattung", *PARAMETER}
                if (not 0 <= nr < len(neu) or neu[nr] != baum_vorher or neu[nr].get("typ") != "palm_baum"
                        or {k: v for k, v in neu[nr].items() if k not in felder}
                        != {k: v for k, v in m.items() if k not in felder}):
                    raise Meldung("msg.scenario.tree_edit_conflict", "Baum wurde geändert. Szenario neu laden.")
                quelle = m.get("quellobjekt")
                if isinstance(quelle, dict) and isinstance(quelle.get("massfelder"), list):
                    m = {**m, "quellobjekt": {**quelle, "massfelder": [
                        k for k in quelle["massfelder"] if m.get(k) == neu[nr].get(k)]}}
                neu[nr] = m
            if hoehen is not None:
                self.hoehen_pruefen(sid, sz["massnahmen"], m, hoehen,
                                    vorher=sz["massnahmen"][nr] if baum_index is not None else None)
            # wirft bei Fehler, nichts gespeichert; Erfassungsregeln nur für neue oder geänderte Eingaben (A2)
            hinweise, bericht = self._erfassung(sid, sz["massnahmen"], neu)
            eintrag = next((b for b in bericht["massnahmen"] if b.get("nr") == nr), {})
            if neu[nr].get("stammzellen") == "behalten" and not eintrag.get("stammzellen_behalten"):
                # Merkmal nur speichern, wo es wirkt (ohne betroffene Stammzellen dasselbe Ergebnis)
                neu[nr] = {k: v for k, v in neu[nr].items() if k != "stammzellen"}
            sz["massnahmen"] = neu
            sz.pop('kartierung_bestaetigt', None)
            self._speichern(sid, sz)
        self.protokolliere("massnahme", standort=sid, szenario=name, massnahme=m, nr=nr)
        return {**sz, "erfassung": {"hinweise": [h.objekt() for h in hinweise],
                                    **{k: eintrag[k] for k in ("stammzellen_behalten", "dachbaeume_entfernt", "baeume_entfernt")
                                       if eintrag.get(k)}}}

    def _erfassung(self, sid: str, vorher: list | None, nachher: list):
        """Szenario nach den Maßnahmen nachher gegen vorher prüfen (standort.erfassung_pruefen, creu 28.12.2026):
        abgelehnt wird nur ein Verstoß, der vorher nicht bestand. vorher None: gegen den Ist-Zustand.
        Rückgabe (Hinweise, Bericht von anwenden)."""
        from klimacheck_core.standort import erfassung_pruefen
        basis = self.standort(sid)[0]
        alt, _ = anwenden(basis, vorher or [], self.katalog)
        neu, bericht = anwenden(basis, nachher, self.katalog)
        return erfassung_pruefen(neu, self.katalog, alt), bericht

    def hoehen_pruefen(self, sid: str, bisher: list, m: dict, hoehen: dict, vorher: dict | None = None) -> None:
        """Höchsthöhen beim Setzen und Ändern (creu 26.12.2026): baum, palm_baum (ohne eigene Höhe der Gattungswert),
        vegetation_zellen bis zum Baumwert, Kronenbreite höchstens der Baumwert; gebaeude und gebaeude_aendern bis zum
        Gebäudewert. Vorhandenes bleibt: ein schon höheres Gebäude oder ein geänderter Baum (``vorher``) darf seinen
        Wert behalten, aber nicht höher werden. ``bisher``: Maßnahmen der Variante vor dieser Änderung."""
        typ = m.get("typ")
        baum, geb = float(hoehen["baum"]), float(hoehen["gebaeude"])
        zahl = lambda v: float(v) if v is not None else None  # noqa: E731

        def palmmasse(x):
            if not x:
                return {}
            try:
                from klimacheck_core.palm_baum import aufgeloest
                w, _ = aufgeloest(x)
                return w
            except Exception:                        # ohne Katalog: nur die Werte der Maßnahme
                return {k: x.get(k) for k in ("hoehe", "kronendurchmesser")}

        def masse(x):
            if not x:
                return None, None
            if x.get("typ") == "baum":
                return zahl(x.get("hoehe")), 2 * float(x.get("kronenradius") or 0)
            if x.get("typ") == "palm_baum":
                w = palmmasse(x)
                return zahl(w.get("hoehe")), zahl(w.get("kronendurchmesser"))
            return None, None

        def zu_hoch(wert, grenze, alt=None):
            return wert is not None and wert > max(grenze, alt or 0.0) + 1e-9
        if typ in ("baum", "palm_baum"):
            h, k = masse(m)
            ah, ak = masse(vorher)
            if zu_hoch(h, baum, ah):
                raise Meldung("msg.scenario.tree_height_limit", "Baum höher als die Höchsthöhe des Projekts",
                              max_m=f"{baum:g}")
            if zu_hoch(k, baum, ak):
                raise Meldung("msg.scenario.crown_width_limit", "Krone breiter als die Höchsthöhe für Bäume",
                              max_m=f"{baum:g}")
        elif typ == "vegetation_zellen" and m.get("art") != "keine":
            if zu_hoch(zahl(m.get("hoehe")), baum):
                raise Meldung("msg.scenario.tree_height_limit", "Vegetation höher als die Höchsthöhe des Projekts",
                              max_m=f"{baum:g}")
        elif typ == "gebaeude":
            if zu_hoch(zahl(m.get("hoehe")), geb):
                raise Meldung("msg.scenario.building_height_limit", "Gebäude höher als die Höchsthöhe des Projekts",
                              max_m=f"{geb:g}")
        elif typ == "gebaeude_aendern" and m.get("hoehe") is not None:
            alt = 0.0
            if float(m["hoehe"]) > geb:
                from klimacheck_core.szenario import _zelle
                s, _ = anwenden(self.standort(sid)[0], bisher, self.katalog)
                ze, spa = _zelle(s, m["x"], m["y"])
                if 0 <= ze < s.form[0] and 0 <= spa < s.form[1]:
                    alt = float(s.gebaeude_hoehe[ze, spa])
            if zu_hoch(float(m["hoehe"]), geb, alt):
                raise Meldung("msg.scenario.building_height_limit", "Gebäude höher als die Höchsthöhe des Projekts",
                              max_m=f"{geb:g}")

    def rueckgaengig(self, sid: str, name: str) -> dict:
        with self._sperre:
            sz = self.szenario(sid, name)
            if not sz["massnahmen"]:
                raise Meldung("msg.scenario.nothing_to_undo", "Keine Maßnahme zum Zurücknehmen")
            alt = list(sz["massnahmen"])
            weg = sz["massnahmen"].pop()
            self._erfassung(sid, alt, sz["massnahmen"])         # A2: Rücknahme darf keinen neuen Verstoß erzeugen
            sz.pop('kartierung_bestaetigt', None)
            self._speichern(sid, sz)
        self.protokolliere("massnahme_zurueckgenommen", standort=sid, szenario=name, massnahme=weg)
        return sz

    def quellzuweisung_aufheben(self, sid: str, name: str, ebene: str, kennung: str, art: str) -> dict:
        if name == "ist":
            raise Meldung("msg.scenario.baseline_no_interventions", "Maßnahmen nur in einem Szenario, nicht im Ist-Zustand")
        with self._sperre:
            sz = self.szenario(sid, name)
            alt = sz["massnahmen"]
            neu, alte_indizes = [], []
            for i, m in enumerate(alt):
                quelle = m.get("quellobjekt")
                if isinstance(quelle, dict) and (quelle.get("ebene"), quelle.get("kennung")) == (ebene, kennung):
                    if art == "baum" and m["typ"] in ("baum", "palm_baum"):
                        continue
                    if m["typ"] == "belag" and art in ("belag", "bodenprofil"):
                        m = dict(m)
                        if art == "belag":
                            m.pop("material", None)
                            m.pop("unterboden_beibehalten", None)
                        else:
                            m.pop("boden_typ", None)
                        if m.get("material") is None and "boden_typ" not in m:
                            continue
                neu.append(m)
                alte_indizes.append(i)
            if neu == alt:
                return sz

            basis, _ = self.standort(sid)
            entfernungen = ("baum_entfernen", "palm_baum_entfernen")
            konflikt = Meldung("msg.scenario.assignment_removal_depends_on_tree",
                               "Eine spätere Maßnahme entfernt diesen Baum. Nimm diese Maßnahme zuerst zurück.")
            try:
                _, neuer_bericht = anwenden(basis, neu, self.katalog)
                self._erfassung(sid, alt, neu)                  # A2: keine neuen Verstöße
            except Meldung as e:
                if art == "baum" and e.code in ("msg.scenario.no_tree_within", "msg.scenario.no_tree_present"):
                    raise konflikt from e
                raise
            if art == "baum" and any(m["typ"] in entfernungen for m in neu):
                _, alter_bericht = anwenden(basis, alt, self.katalog)
                entfernte_baeume = {b["nr"]: (b["baum"], b["quellschluessel"])
                                    for b in alter_bericht["massnahmen"] if b["typ"] in entfernungen}
                if any(entfernte_baeume[alte_indizes[b["nr"]]] != (b["baum"], b["quellschluessel"])
                       for b in neuer_bericht["massnahmen"] if b["typ"] in entfernungen):
                    raise konflikt
            sz["massnahmen"] = neu
            sz.pop("kartierung_bestaetigt", None)
            self._speichern(sid, sz)
        self.protokolliere("quellzuweisung_aufgehoben", standort=sid, szenario=name,
                          ebene=ebene, kennung=kennung, art=art)
        return sz

    def angewendet(self, sid: str, name: str):
        s, _ = self.standort(sid)
        return anwenden(s, self.szenario(sid, name)["massnahmen"], self.katalog)

    def kontext_pruefen(self, sid: str, kontext: float | None, paket: Path | None = None) -> None:
        """Umgebung nicht mehr als im Paket (Prüfbericht C10, creu 25.12.2026): höchstens die schmalste vorhandene
        Seite (umgebung_im_paket), damit auf allen Seiten so viel Umgebung liegt wie gewählt. paket: eingefrorenes
        Paket einer Vorlage (rezept_kopieren, Teil 4a-C Punkt 7), sonst das Paket des Projekts."""
        if not kontext:
            return
        ordner = Path(paket) if paket else self.paket_ordner(sid)
        kopf = json.loads((ordner / "paket.json").read_text(encoding="utf-8"))
        seiten = umgebung_im_paket(kopf) or {}
        verfuegbar = min(seiten.values()) if seiten else 0.0
        if float(kontext) > verfuegbar + 1e-9:
            raise Meldung("msg.case_recipe.context_too_large",
                          f"Umgebung {kontext:g} m: das Paket enthält je Seite höchstens {verfuegbar:g} m",
                          field="simulation.context_m", value=f"{float(kontext):g}", available=f"{verfuegbar:g}")

    def fft_vorschau(self, sid: str, vorlage: str | None = None, szenario: str | None = None, **e) -> dict:
        """Vorschau der FFT-Anpassung ohne Fallbau (klimacheck_core.fft_vorschau, creu 25.12.2026): Kern aus dem
        Paket, gewünschter Puffer gleichmäßig oder nach Wind (Reihenkopie wie fall_vorbereiten, Idealtag mit seinem
        Wind), h_max über die Szenarien des Projekts (hmax) wie der Fallbau. vorlage: Rezept bearbeiten, dann Paket,
        Reihenkopie oder Fallwetter und h_max-Anker der eingefrorenen Vorlage (Auftrag „Ein Formular“).
        h_max wie fall_bauen (Prüfbericht C1, creu 25.12.2026): max(Anker, h_max der Szene); Szene aus Paket, Umgebung
        und Szenario (szenario: Name im Projekt; Vorlage: ihre eingefrorene Szenariodatei)."""
        massnahmen = None
        if vorlage:
            d = self.fall_rezept(vorlage)
            ein, rv = d["rezept"]["eingaben"], d["rezept"]["rechnung"]
            if ein.get("antrieb_reihe"):
                e = dict(e, antrieb_reihe=ein["antrieb_reihe"], antrieb=None)
            else:
                e = dict(e, antrieb_reihe=None, _ideal=d["wetter"] or {})
            e["_paket"] = ein.get("paket")
            e.setdefault("_hmax", rv.get("hmax"))
            if ein.get("szenario"):
                massnahmen = json.loads(Path(ein["szenario"]).read_text(encoding="utf-8")).get("massnahmen")
        elif szenario:
            massnahmen = self.szenario(sid, szenario)["massnahmen"]
        from klimacheck_core import fallrezept, fft_vorschau
        from klimacheck_core.ortszeit import versatz_fuer_fall
        if e.get("modus", "les") != "les":
            raise Meldung("msg.case_recipe.fft_adjustment_les_only", "FFT-Anpassung nur bei LES",
                          field="simulation.fft_adjustment", mode=str(e.get("modus")))
        paket = e.get("_paket") or self.paket_ordner(sid)
        rechnung = fallrezept.rechnung({k: e[k] for k in ("von", "bis", "tag", "sonne_ab", "modus", "puffer", "kontext",
                                                          "wind_min", "pufferart", "minuten")
                                        if k in e and e[k] is not None}
                                       | ({"winddamp": True} if e.get("pufferart") == "gleichmaessig" else {}))
        rechnung["utc_versatz"] = versatz_fuer_fall(paket, rechnung["tag"], rechnung["utc_versatz"])["utc_versatz"]
        hm = round(max(e.get("_hmax") or self.hmax(sid),
                       fft_vorschau.szene_hmax(paket, float(rechnung["kontext"] or 0.0), massnahmen,
                                               dz=(e.get("palm") or {}).get("dz_m"))), 2)
        prot = ideal = None
        if e.get("antrieb_reihe"):
            prot = json.loads(Path(e["antrieb_reihe"]).read_text(encoding="utf-8"))
        else:
            w = e["_ideal"] if "_ideal" in e else self.antrieb(e.get("antrieb") or self.ANTRIEB_VORGABE).get("werte") or {}
            ideal = (float(w.get("wind_10m") or 0.0), w.get("richtung"))
        # Modelldauer für die Dauerspanne wie der Fallbau (fallrezept.rechenfenster, Gebietsmitte aus dem Paket)
        from klimacheck_core.standort import lage_aus_paket
        lage = lage_aus_paket(paket) if rechnung["sonne_ab"] is not None else {"breite": None, "laenge": None}
        fenster = fallrezept.rechenfenster(rechnung, lage["breite"], lage["laenge"])
        aus = fft_vorschau.fuer_paket(paket, pufferart=rechnung["pufferart"], faktor=float(rechnung["puffer"]), hm=hm,
                                      kontext_m=float(rechnung["kontext"] or 0.0),
                                      verfeinerung=int((e.get("palm") or {}).get("horizontal_refinement", 1)),
                                      palm=e.get("palm"), prot=prot, rechnung=rechnung if prot else None, ideal=ideal,
                                      dauer_s=fenster and fenster["dauer_s"], anpassung=e.get("fft_anpassung"),
                                      unten=e.get("fft_unten"))
        aus["rechenfenster"] = fenster
        try:                                       # Kernzahl nach Gebietsgröße, höchstens -X dieses Servers
            from klimacheck_core import ressourcen
            hoechstens = ressourcen.kernanforderung(self.k.palmrun_optionen)
        except (Meldung, TypeError):
            hoechstens = None
        return fft_vorschau.kerne_eintragen(aus, hoechstens)

    def hmax(self, sid: str) -> float:
        basis = self.szenario(sid, "ist")["name"]
        namen = self.szenarien(sid)
        return h_max([self.angewendet(sid, n)[0] for n in namen
                      if n != "ist" or basis == "ist" or self.standort_von(sid) != sid])

    @staticmethod
    def _freigabe_aenderbar(sid: str, name: str) -> bool:
        from . import profile, zugaenge as za
        akteur, d = profile.AKTEUR.get(), profile.ORDNUNG.get()
        if name == "ist":
            return False
        if akteur is None or akteur.get("admin"):
            return True
        z = za.nach_id(d, akteur["id"]) if d and "zugaenge" in d else None
        return bool(z) and za.szenario_freigabe_aenderbar(d, z, sid, name)

    def _laub(self, a):
        """(Kronenmaske [Zeile][Spalte] 0/1, Bericht je Baum, Fehlergrund) aus vegetation.lad_bad_feld wie im
        Fallbau. Nur Baumkronen (PALM-Bäume, Ellipsoidbäume, kronen_lad; C2, creu 28.12.2026): Hecken,
        Vegetationszellen und Bestand zeichnet die Karte wie vor 62ebade als Zellen. Nicht berechenbar: (None, None,
        Grund), der Grund steht einmal je Stand im Serverprotokoll (C3)."""
        from dataclasses import replace
        from klimacheck_core.vegetation import lad_bad_feld
        h = hashlib.sha256()
        for teil in (json.dumps([a.pflanzen, [vars(b) for b in a.baeume], a.zelle, a.drehung_grad, a.x0, a.y0,
                                 a.gelaende_ursprung_m_nhn, a.kronen_dz_m], sort_keys=True, default=str),):
            h.update(teil.encode())
        for r in (a.gebaeude_hoehe, a.veg_typ, a.veg_hoehe, a.veg_lad, a.veg_lai, a.gelaende, a.kronen_lad, a.kronen_bad):
            h.update(b"-" if r is None else np.ascontiguousarray(r).tobytes() + str(r.shape).encode())
        schluessel = h.hexdigest()
        cache = self.__dict__.setdefault("_laub_cache", {})
        if schluessel not in cache:
            # dz wie im Fallbau: aufgelöste Kronen nur auf ihrem eigenen dz, sonst die Zellweite (die Grundrissmaske
            # hängt vom dz nur über die Schichtrundung ab)
            dz = a.kronen_dz_m if a.kronen_lad is not None and a.kronen_dz_m else a.zelle
            # Stufe 1 (veg_typ) entfällt; die Kronen der Stufen 2 und 3 und kronen_lad hängen nicht von veg_typ ab
            nur_kronen = a if a.veg_typ is None else replace(a, veg_typ=np.zeros_like(a.veg_typ))
            try:
                _, lad, bad, vb = lad_bad_feld(nur_kronen, self.katalog, dz)
                cache[schluessel] = (((lad > 0) | (bad > 0)).any(axis=0).astype(int).tolist(), vb, None)
            except Exception as e:            # noqa: BLE001 – nur Anzeige; Fallbau prüft und meldet selbst
                # nicht rechenbar (fehlendes palm_csd oder unvollständige Baumwerte): Karte zeigt die eingegebenen
                # Kreise mit Hinweis (C3), keine Sperre; der Fallbau meldet den Fehler selbst
                grund = f"{type(e).__name__}: {e}"[:2000]
                self.protokolliere("fehler", meldung=f"Kronen für die Karte nicht berechnet ({a.name}): {grund}")
                cache[schluessel] = (None, None, grund)
            while len(cache) > 16:
                cache.pop(next(iter(cache)))
        return cache[schluessel]

    def zustand(self, sid: str, name: str) -> dict:
        from klimacheck_core.dom_baum import verfuegbar as dom_verfuegbar
        from . import opendata, profile, vektorvorlagen, zugaenge as za
        s, kopf = self.standort(sid)
        sz = self.szenario(sid, name, kopf)
        festgelegt = np.zeros(s.form, dtype=bool) if sz['massnahmen'] else None
        a, bericht = anwenden(s, sz["massnahmen"], self.katalog, festgelegt=festgelegt)
        laub, gerechnet, laub_fehler = self._laub(a)
        szenarien = self.szenarien(sid)
        sichtbar = [n for n in szenarien if profile.szenario_erlaubt(sid, n)]
        basis = kopf.get("basis_szenario") if self.standort_von(sid) == sid and not (self._projekt(sid) / "ist.json").exists() else None
        if basis != "ist" and basis in sichtbar:
            sichtbar = [n for n in sichtbar if n != "ist"]
            if name == "ist":
                name = basis
        bestaetigt = {}
        if kopf.get('opendata_import'):
            for n in sichtbar:
                status = self.kartierungsstatus(sid, sz if n == name else self.szenario(sid, n, kopf))
                if status:
                    bestaetigt[n] = status
        hoehen = h_max([a, *(anwenden(s, self.szenario(sid, n, kopf)["massnahmen"], self.katalog)[0]
                             for n in szenarien if n != name and (n != "ist" or basis in (None, "ist")))])
        # Anzeige ohne ENVI-met außer bei KAM-Paketen (materialherkunft.anzeige, creu 26.12.2026)
        from .sprachmodul import ANFRAGE
        sprache = ANFRAGE.get() or "de"                     # Herkunftstexte in der Sprache der Oberfläche (Punkt 9)
        anzeige_mat = mh.anzeige("materialien", a.materialien, a.name, sprache) or {}
        paket_boden = anzeige_mat.get("boden") or {}
        bodenparameter = {}
        bodencodes = set(np.unique(a.boden_code))
        if a.boden_profil_code is not None:
            bodencodes.update(np.unique(a.boden_profil_code))
        for code in sorted(bodencodes):
            key = str(int(code))
            definition = paket_boden.get(key, self.katalog["materialien"].get(key, {}).get("palm", {}))
            bodenparameter[key] = {k: definition[k] for k in (
                "soil_type", "vegetation_type", "pavement_type", "water_type", "albedo",
                "emissivity", "z0", "lai", "herkunft") if definition.get(k) is not None}
            if key in paket_boden:
                art = definition['art']
                bodenparameter[key].setdefault(f'{art}_type', 1)
                if art != 'water':
                    bodenparameter[key].setdefault('soil_type', 2)

        def raster(values):
            return None if values is None else np.where(np.isfinite(values), np.round(values, 3), None).tolist()

        kronen_dz = getattr(a, "kronen_dz_m", None)

        def saeule(name):
            values = getattr(a, name, None)
            return None if values is None or kronen_dz is None else raster(
                values.sum(axis=0, dtype=np.float64) * kronen_dz)

        return {
            "standort": sid, "szenario": name, "szenarien": sichtbar,
            # Paketnamen, dazu Anzeigenamen eigener Ideen aus der Szenariodatei (4b-1b)
            "szenario_titel": {**kopf.get("szenario_titel", {}),
                               **{n: t for n in sichtbar if n != "ist"
                                  and (t := (sz if n == name else self.szenario(sid, n, kopf)).get("titel"))}},
            "leerprojekt": kopf.get("leerprojekt") is True,
            "importquellen": opendata.kartierung(self.standort_ordner(sid)) is not None
                or any(vektorvorlagen.ordner(self._projekt(sid)).glob('gpkg_*/kartenausschnitt.json')),
            "vektorvorlagen": (self._projekt(sid) / 'projekt.json').is_file() and not lage_synthetisch(kopf),
            "opendata_import": kopf.get('opendata_import'),
            "dom_baumhoehen": dom_verfuegbar(self.paket_ordner(sid), kopf),
            "kartierung_bestaetigt": bestaetigt.get(name),
            "bestaetigte_kartierungen": list(bestaetigt),
            "unterbau_vorgabe": int(self.katalog['unterbau_belag']['soil_type']),
            "kartenkontext": opendata.kontext_vorhanden(kopf),
            "lage_synthetisch": lage_synthetisch(kopf),
            # Gebietsmitte wie im Fallbau (Sonnenfenster, Vorlaufbeginn im Formular; Projektleiter 22.12.2026, B4)
            "gebietsmitte": self._gebietsmitte(sid),
            # Umgebung je Seite im Paket für das Feld Umgebung des Fallformulars (Prüfbericht C10, creu 25.12.2026)
            "umgebung_m": umgebung_im_paket(kopf),
            "szenario_bearbeitbar": name != "ist" and profile.szenario_erlaubt(sid, name, True),
            # Höchsthöhen, wenn sie für diesen Zugang gelten (creu 26.12.2026), sonst None: max der Eingabefelder
            "hoehen_max": za.hoehengrenzen_aktuell(sid),
            "szenario_organisation": {n: {
                "eigen": (profile.ORDNUNG.get() or {}).get("szenarioeigentum", {}).get(sid+"/"+n, {}).get("ersteller_id") == (profile.AKTEUR.get() or {}).get("id", "admin"),
                "archiviert": (profile.ORDNUNG.get() or {}).get("szenarioeigentum", {}).get(sid+"/"+n, {}).get("archiviert", False),
                # Freigabe für das Projekt (Schritt 4); ändern dürfen Ersteller und Projektleitung
                "freigegeben": (profile.ORDNUNG.get() or {}).get("szenarioeigentum", {}).get(sid+"/"+n, {}).get("freigegeben", False),
                "freigabe_aenderbar": self._freigabe_aenderbar(sid, n)}
                for n in szenarien if profile.szenario_erlaubt(sid, n)},
            "zelle_m": a.zelle, "epsg": a.epsg, "x0": a.x0, "y0": a.y0, "zeilen": a.form[0], "spalten": a.form[1],
            "drehung_grad": a.drehung_grad,
            "paket_materialien": {int(c): {"name": m.get("name") or m.get("herkunft", f"Paket {c}"),
                                           **({"massnahmen_name": m["massnahmen_name"]} if m.get("massnahmen_name") else {}),
                                           "definition": m,
                                           "art": m.get("art"), "vegetation_type": m.get("vegetation_type")}
                                  for c, m in paket_boden.items()},
            "bodenparameter": bodenparameter,
            "gelaende": raster(a.gelaende),
            "gelaende_ursprung_m_nhn": a.gelaende_ursprung_m_nhn,
            "gebaeude_hoehe": np.round(a.gebaeude_hoehe, 1).tolist(),
            # Gebäude: PALM building_type je Zelle (0 = kein Gebäude bzw. Vorgabe), Wand-/Dachsatz aus den
            # Paket-Materialien (0 = Vorgabe des Typs) und die Namen der Sätze für die Auswahl
            "gebaeude_typ": None if a.gebaeude_typ is None else a.gebaeude_typ.astype(int).tolist(),
            "gebaeude_typ_vorgabe": int(self.katalog["gebaeude"]["palm_building_type"]),
            "wand_code": None if a.wand_code is None else a.wand_code.astype(int).tolist(),
            "dach_code": None if a.dach_code is None else a.dach_code.astype(int).tolist(),
            "schattendach_unterkante": raster(a.schattendach_unterkante),
            "schattendach_code": None if a.schattendach_code is None else a.schattendach_code.astype(int).tolist(),
            "gebaeude_materialien": {int(c): m.get("name") or m.get("herkunft", f"Satz {c}")
                                     for c, m in (anzeige_mat.get("gebaeude") or {}).items()},
            "boden_code": a.boden_code.astype(int).tolist(),
            "boden_typ": None if a.boden_typ is None else a.boden_typ.tolist(),
            "boden_profil_code": None if a.boden_profil_code is None else a.boden_profil_code.tolist(),
            "herkunft": a.herkunft.astype(int).tolist(),
            "kartenherkunft": np.where(festgelegt, 4, a.herkunft).tolist()
            if festgelegt is not None and festgelegt.any() else None,
            "baeume": [dict(vars(b), vollstaendig=None not in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte),
                            gerechnet=(gerechnet["baeume"][i] if gerechnet else None))
                       for i, b in enumerate(a.baeume)],
            # A5, A8 (creu 28.12.2026): Laubzellen aus derselben Funktion wie der Fallbau (vegetation.lad_bad_feld),
            # beschnittene Kronen; None, wenn palm_csd fehlt (dann Kronenkreise wie bisher)
            "laub": laub,
            "laub_nicht_berechnet": laub_fehler is not None,       # C3: Hinweis in der Karte, Grund nur im Protokoll
            "veg_typ": None if a.veg_typ is None else a.veg_typ.astype(int).tolist(),
            "veg_hoehe": None if a.veg_hoehe is None else np.round(a.veg_hoehe, 1).tolist(),
            "veg_lad": raster(a.veg_lad), "veg_lai": raster(a.veg_lai),
            "kronen_lai": saeule("kronen_lad"), "kronen_bai": saeule("kronen_bad"),
            **{n: (None if getattr(a, n) is None else np.round(getattr(a, n), 2).tolist())
               for n in ("gruen_eg", "gruen_og", "gruen_dach", "gruen_dach_art")},
            "pflanzen": [dict(mh.anzeige("pflanze", p, a.name, sprache), werte=aufgeloest(p)[0], herkunft_werte=aufgeloest(p)[1],
                              gerechnet=(gerechnet["palm_baeume"][i] if gerechnet else None))
                         for i, p in enumerate(a.pflanzen)],
            "massnahmen": sz["massnahmen"], "bericht": bericht,
            "beschreibung": sz.get("beschreibung", ""),
            "fokus": sz.get("fokus", ""),
            "befunde": pruefe(a, self.katalog, erfassung=True), "h_max_alle_szenarien": hoehen,
            "quellen": kopf.get("quellen", []),
        }

    # PALM-Fälle ----------------------------------------------------------
    def faelle(self, sid: str | None = None) -> list[dict]:
        """Fälle des Standorts, neueste zuerst (Bauzeit = Änderungszeit von <fall>_fall.json)."""
        from datetime import datetime, timezone
        aus = []
        for p in self.k.jobs.glob("*/*_fall.json"):
            f = json.loads(p.read_text(encoding="utf-8"))
            if sid and f.get("standort_id") != sid:
                continue
            f["status"] = self.lauf_status(p.parent.name)
            if f.get("standort_id") and f.get("szenario_name") not in (None, "ist"):
                try:                                                            # Lernziel der Variante, falls noch da
                    d = self._sz_datei(f["standort_id"], f["szenario_name"])
                    if d.exists():
                        f["fokus"] = json.loads(d.read_text(encoding="utf-8")).get("fokus", "")
                except (ValueError, OSError):
                    pass
            f["gebaut_utc"] = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
            f["wetter_art"] = self._wetter_art(f, p.parent / f"{p.parent.name}_antrieb_reihe.json")
            # Gerechneter Tag für die Anzeige (creu 28.12.2026): rechnung.tag des Rezepts im Jobordner; ohne Rezept
            # (alte Läufe) kein Feld, nichts geraten
            try:
                f["lauftag"] = json.loads((p.parent / f"{p.parent.name}_rezept.json").read_text(
                    encoding="utf-8"))["rechnung"]["tag"]
            except (OSError, ValueError, KeyError, TypeError):
                pass
            # Puffer (Karte, Stufe, schmalste Seite) und fehlende Generatorkorrektur für die Ergebnisangabe (Teil 3 B)
            from klimacheck_core import pufferangabe
            f["puffer_angabe"] = pufferangabe.angabe(f)
            f["rand_angabe"] = pufferangabe.rand(f)     # schmaler Rand der Oberflächenrechnung (Prüfbericht C9)
            # nur bei gerechneten Läufen: vor dem Start trägt palm_quelltext.nachtragen die Korrektur nach
            f["generator_korrektur_fehlt"] = (pufferangabe.generator_korrektur_fehlt(f) and f["status"].get("zustand")
                                              in ("laeuft", "fertig", "abgebrochen", "ausgabe_vorhanden"))
            # ohne die Korrekturen der PALM-Randfehler (Westrand v, Südrand q_p; creu 25.12.2026), ebenso nur gerechnete Läufe
            f["randkorrektur_fehlt"] = (pufferangabe.randkorrektur_fehlt(f) and f["status"].get("zustand")
                                             in ("laeuft", "fertig", "abgebrochen", "ausgabe_vorhanden"))
            nd = p.parent / f"{p.parent.name}_notiz.md"
            if nd.exists():                                                     # Notiz (laufnotiz.py) für die Liste
                from . import laufnotiz as ln
                n = ln.lesen_text(nd.read_text(encoding="utf-8", errors="replace"))
                f["notiz"] = {"kurz": ln.kurz(n["text"]), "zweck": n["zweck"], "tags": n["tags"]}
            _, sprachen = self._lauf_bericht_quelle(p.parent, p.parent.name)
            f["bericht"] = bool(sprachen)
            f["bericht_sprachen"] = sprachen
            aus.append(f)
        return sorted(aus, key=lambda f: f["gebaut_utc"], reverse=True)

    @staticmethod
    def _wetter_art(f: dict, kopie: Path | None = None) -> str:
        """Art des Wetters für die Ergebnisangabe (creu 24.12.2026): ideal ohne Messreihe (Idealtag, synthetisch),
        sonst die Quelle der Reihenkopie (quelle.art: TRY, HOSTRADA), alle übrigen Reihen messung; ohne lesbare
        Kopie reihe (Herkunft unbekannt)."""
        r = f.get("antrieb_reihe")
        if not r:
            return "ideal"
        try:                                              # Reihenkopie im Jobordner, sonst der Pfad in fall.json
            d = kopie if kopie is not None and kopie.is_file() else Path(r["datei"])
            kopf = json.loads(d.read_text(encoding="utf-8"))
        except (KeyError, TypeError, OSError, ValueError):
            return "reihe"
        art = str((kopf.get("quelle") or {}).get("art") or "").upper()
        return {"TRY": "try", "HOSTRADA": "hostrada"}.get(art, "messung")

    def fall_loeschen(self, fall: str) -> dict:
        """Jobordner eines KlimaCheck-Falls löschen (Eingaben, Ausgabe, Logs). Nicht während des Laufs."""
        import shutil
        job = self.k.jobs / self._fall(fall)
        if not (job / f"{fall}_fall.json").exists():
            raise Meldung("msg.run.delete_not_klimacheck_case",
                          f"{fall!r} ist kein mit KlimaCheck gebauter Fall; nicht gelöscht", case_id=fall)
        if job.resolve().parent != self.k.jobs.resolve():
            raise Meldung("msg.run.delete_outside_jobs", f"{fall!r} liegt nicht im Jobordner", case_id=fall)
        if self.lauf_status(fall)["zustand"] in ("laeuft", "wartet") or fall in self.aktive_laeufe():
            raise Meldung("msg.run.delete_while_running",
                          f"{fall!r} läuft noch; erst nach Ende oder Abbruch löschen", case_id=fall)
        f = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        shutil.rmtree(job)
        self._prozesse.pop(fall, None)
        self.protokolliere("fall_geloescht", standort=f.get("standort_id"), fall=fall)
        return {"geloescht": fall}

    # Meteo-Profile (Antrieb) --------------------------------------------
    ANTRIEB_VORGABE = "heisser_tag"

    def _antrieb_ordner(self) -> Path:
        return self.daten / "gemeinsam" / "klima" / "meteo"

    def antriebe(self) -> list[dict]:
        sys.path.insert(0, str(FALL_BAUEN.parent))
        from klimacheck_core.antrieb import SimpleForcing
        felder = ("t_min", "h_t_min", "t_max", "h_t_max", "rh_min", "h_rh_min", "rh_max", "h_rh_max",
                  "wind_10m", "richtung", "z0")
        vorgabe = SimpleForcing()
        aus = [{"name": self.ANTRIEB_VORGABE, "fest": True, "werte": {k: getattr(vorgabe, k) for k in felder}}]
        for d in sorted(self._antrieb_ordner().glob("*.json")):
            aus.append({"name": d.stem, "fest": False, **json.loads(d.read_text(encoding="utf-8"))})
        return aus

    # Messreihen: gebaut von site/gemeinsam/scripts/antrieb_bauen.py (<name>_protokoll.json mit Stundenwerten,
    # daneben HERKUNFT.md); Kennung = Pfad relativ zum Datenordner, damit der Browser keine Pfade schickt
    def messreihen(self) -> list[dict]:
        aus = []
        for d in sorted(self.daten.glob("projekte/*/klima/**/*_protokoll.json")) + \
                sorted(self.daten.glob("gemeinsam/klima/**/*_protokoll.json")):
            if any(t.startswith(".") for t in d.relative_to(self.daten).parts):    # .sicherung/ (alte Stände)
                continue
            try:
                p = json.loads(d.read_text(encoding="utf-8"))
                st = p["stunden"]
            except (OSError, ValueError, KeyError):
                continue
            t = [h["t_c"] for h in st if h.get("t_c") is not None]
            dwd = p.get("dwd") or {}
            sid = next((v.get("station_id") for v in dwd.values() if isinstance(v, dict) and v.get("station_id")), None)
            teile = d.relative_to(self.daten).parts
            aus.append({"id": str(d.relative_to(self.daten)), "name": d.stem.removesuffix("_protokoll"),
                        "projekt": teile[1] if teile[0] == "projekte" else "gemeinsam",
                        "tage": p.get("tage", []), "stunden": len(st),
                        "von": st[0].get("modellzeit"), "bis": st[-1].get("modellzeit"),
                        "t_min": min(t) if t else None, "t_max": max(t) if t else None,
                        "wind_min": p.get("wind_min"), "wind_angehoben": p.get("wind_angehoben"),
                        "richtung": p.get("richtung"), "gesamt": bool(p.get("gesamt")),
                        "quelle_art": (p.get("quelle") or {}).get("art") or ("Station" if p.get("dwd") is not None else None),
                        "station": Path(str(p.get("station", ""))).name, "dwd_station": sid,
                        "strahlung": "gemessen (DWD)" if dwd.get("strahlung") else
                        f"aus der Quelle ({(p.get('quelle') or {}).get('art', '?')})" if "sw_global" in st[0] else
                        "keine (PALM rechnet clear-sky)",
                        "herkunft": next((str(h.relative_to(self.daten)) for h in (d.parent / "HERKUNFT.md",
                                          d.parent.parent / "HERKUNFT.md") if h.exists()), None),
                        # Zuordnung (Projektleiter 22.12.2026, Festlegung 6): eigene Messreihen brauchen Standort und
                        # Stationslage, bevor ein Fall sie verwendet; TRY und HOSTRADA tragen ihre Zelle selbst
                        "standort": p.get("standort"), "zelle_3034": p.get("zelle_3034"),
                        "station_lage": p.get("station_lage"),
                        "messhoehen_m": p.get("messhoehen_m") or {},
                        "zuordnung_fehlt": (p.get("quelle") or {}).get("art") not in ("TRY", "HOSTRADA")
                        and not (p.get("standort") and p.get("zelle_3034") and isinstance(p.get("station_lage"), dict)),
                        # Tags der Reihe (reihe_tags.py, Teil 3 A): sehen alle, die die Reihe sehen
                        **self._reihe_tags_lesen(d)})
        return aus

    @staticmethod
    def _reihe_tags_lesen(protokoll: Path) -> dict:
        """Tags der Reihe für Listen; eine defekte Tagdatei: keine Tags und die Meldung (wie die Periodenmerker)."""
        from klimacheck_core import reihe_tags
        try:
            return {"tags": reihe_tags.lesen(protokoll), "tags_fehler": None}
        except Meldung as e:
            if e.code != "msg.series_tags.file_invalid":
                raise
            return {"tags": [], "tags_fehler": e.objekt()}

    def messreihe_tags_setzen(self, kennung: str, tags) -> dict:
        """Tags einer Reihe ersetzen (nur Verwaltung, POST /api/admin/messreihe/tags); leer entfernt sie."""
        from klimacheck_core import reihe_tags
        neu = reihe_tags.setzen(self.messreihe_pfad(kennung), tags, self.daten)
        self.protokolliere("messreihe_tags", reihe=kennung, anzahl=len(neu))
        return {"id": kennung, "tags": neu}

    def messreihe_zuordnen(self, kennung: str, standort: str, lage: dict, messhoehen_m: dict | None, angaben: str) -> dict:
        """Standort, Stationslage und Messhöhen einer eigenen Messreihe nachtragen (wie reihe_bauen.py zuordnen)."""
        from klimacheck_core import messreihe
        d = self.messreihe_pfad(kennung)
        p = json.loads(d.read_text(encoding="utf-8"))
        if (p.get("quelle") or {}).get("art") in ("TRY", "HOSTRADA"):
            raise Meldung("msg.forcing.series_assignment_own_only", "Zuordnen gilt nur für eigene Messreihen")
        if not isinstance(angaben, str) or not angaben.strip():
            raise Meldung("msg.forcing.series_assignment_source_required", "Woher die Angaben stammen, fehlt")
        z = messreihe.zuordnung(standort, lage, messhoehen_m)
        messreihe.zuordnen(d, z, angaben.strip(), self.daten)
        return z

    def messreihe_pfad(self, kennung: str) -> Path:
        """Pfad einer Messreihe aus ihrer Kennung; nur gebaute Reihen im Datenordner."""
        # ohne messreihen() zu lesen (Gesamtreihen sind einige MB groß): dieselben Regeln wie dort
        teile = Path(kennung).parts
        d = (self.daten / kennung).resolve()
        from klimacheck_core.messreihe import ENTFALLEN_0_2, ENTFALLEN_TEXT
        if kennung in ENTFALLEN_0_2 and not d.is_file():  # Schnitt 0.2 (DECISIONS W6): nur die wörtliche Kennung
            raise Meldung("msg.forcing.series_removed_0_2", ENTFALLEN_TEXT, series=kennung, nur_protokoll={"path": str(d)})
        if (".." in teile or Path(kennung).is_absolute() or any(t.startswith(".") for t in teile)
                or not kennung.endswith("_protokoll.json") or teile[:1] not in (("projekte",), ("gemeinsam",))
                or (teile[0] == "projekte" and (len(teile) < 4 or teile[2] != "klima"))
                or (teile[0] == "gemeinsam" and teile[1:2] != ("klima",))
                or not d.is_relative_to(self.daten.resolve()) or not d.is_file()):
            raise Meldung("msg.forcing.series_not_found", f"Messreihe {kennung!r} gibt es nicht (gebaut mit antrieb_bauen.py oder reihe_bauen.py)",
                          series=kennung if not Path(kennung).is_absolute() and ".." not in Path(kennung).parts else "",
                          nur_protokoll={"path": str(d)})
        return self.daten / kennung

    def messreihe_tag(self, kennung: str, tag: str) -> dict:
        """Stundenwerte eines Tages (Modellzeit) für die Tagesgang-Vorschau."""
        st = [h for h in json.loads(self.messreihe_pfad(kennung).read_text(encoding="utf-8"))["stunden"]
              if str(h.get("modellzeit", "")).startswith(tag)]
        if not st:
            raise Meldung("msg.forcing.series_no_hours_on_date", f"Messreihe {kennung}: keine Stunden am {tag}", series=kennung, date=tag)
        return {"stunde": [int(h["modellzeit"][11:13]) for h in st],
                **{k: [h.get(k) for h in st] for k in ("t_c", "rh", "wind", "wind_gemessen", "sw_global", "lw")}}

    # Kalender einer Reihe: je Ortstag Herkunft, Nutzbarkeit für einen Fall und Kennwerte (Oberfläche „Wetter“)
    def messreihe_kalender(self, kennung: str) -> dict:
        p = json.loads(self.messreihe_pfad(kennung).read_text(encoding="utf-8"))
        art = (p.get("quelle") or {}).get("art") or ("Station" if p.get("dwd") is not None else "Messung")
        nutzbar = set(p.get("tage", []))
        tage: dict[str, dict] = {}
        for h in p["stunden"]:
            d = tage.setdefault(h["modellzeit"][:10], {"t": [], "w": [], "quellen": set()})
            if h.get("t_c") is not None:
                d["t"].append(h["t_c"])
            d["w"].append(h.get("wind_gemessen", h.get("wind")))
            d["quellen"].add(h.get("quelle", art))
        perioden, perioden_fehler = self.messreihe_perioden(kennung)
        return {"name": Path(kennung).stem.removesuffix("_protokoll"), "gesamt": bool(p.get("gesamt")),
                "perioden": perioden, "perioden_fehler": perioden_fehler,
                "art": art, "tage": [{"tag": k, "stunden": len(v["t"]), "nutzbar": k in nutzbar,
                                      "quelle": "/".join(sorted(v["quellen"])),
                                      "t_max": max(v["t"]) if v["t"] else None,
                                      "wind": round(sum(x for x in v["w"] if x is not None) / max(1, len(v["w"])), 1)}
                                     for k, v in sorted(tage.items())]}

    def messreihe_perioden(self, kennung: str) -> tuple[list[dict], dict | None]:
        """Periodenmerker der Reihe (klimacheck_core.perioden); defekte Datei: leere Liste und die Meldung."""
        from klimacheck_core import perioden
        try:
            return perioden.lesen(self.messreihe_pfad(kennung)), None
        except Meldung as e:
            if e.code != "msg.series_period.file_invalid":
                raise
            return [], e.objekt()

    def messreihe_periode_anlegen(self, kennung: str, name: str, von: str, bis: str, bemerkung: str = "") -> dict:
        from klimacheck_core import perioden
        m = perioden.anlegen(self.messreihe_pfad(kennung), name, von, bis, bemerkung, self.daten)
        self.protokolliere("periode_angelegt", messreihe=kennung, periode=m["name"], von=m["von"], bis=m["bis"])
        return m

    def messreihe_periode_entfernen(self, kennung: str, name: str) -> list[dict]:
        from klimacheck_core import perioden
        rest = perioden.entfernen(self.messreihe_pfad(kennung), name, self.daten)
        self.protokolliere("periode_entfernt", messreihe=kennung, periode=name)
        return rest

    # Reihen-Import in der Oberfläche (DECISIONS W5, Block C, creu 24.12.2026): eigene CSV ins Projekt, immer als
    # Gesamtreihe; Rohdatei mit HERKUNFT.md unter projekte/<p>/eingaben/<name>/ (docs/palm/antrieb-wege.md,
    # Abschnitt 7), Reihe unter projekte/<p>/klima/<name>/. Alles wird vorbereitet und dann an den Ort gesetzt;
    # bei einem Fehler bleibt nichts zurück.
    def messreihe_hochladen(self, standort: str, angaben: dict, inhalt: bytes, datei: str = "reihe.csv") -> dict:
        import hashlib
        import os
        import shutil
        from klimacheck_core import messreihe, reihen_import as ri
        self._sid(standort)
        projekt = self._projekt(standort)
        if not projekt.is_dir():
            raise Meldung("msg.series_import.project_required", "Eigene Reihen gehören in ein Projekt unter projekte/",
                          project_id=standort)
        a = ri.upload_angaben(angaben)
        zu = messreihe.zuordnung(standort, a["lage"], a["messhoehen_m"])
        from klimacheck_core.antrieb import lage_wgs84
        text, kodierung = ri.csv_dekodieren(inhalt)                # UTF-8, sonst Windows-1252 (deutsches Excel)
        # dieselbe Prüfung wie reihe_bauen.py csv (Spalten, Zeitbezug, Wertebereiche nach Sonnenstand, Druck)
        gelesen = ri.csv_lesen(text, nicht_verwenden=a["nicht_verwenden"], zeitbezug=a["zeitbezug"], kodierung=kodierung,
                               lage=lage_wgs84(zu["station_lage"]))
        stunden = gelesen["stunden"]
        ri.richtung_pruefen(stunden, a["richtung"])                # Richtungsregel wie die Kommandozeile
        name = a["name"]
        klima, eingaben = projekt / "klima" / name, projekt / "eingaben" / name
        jetzt = ri.jetzt_utc()
        roh_text = ri.roh_herkunft_text(a, zu, stunden, Path(str(datei)).name, jetzt)
        prot, herkunft = ri.csv_reihe(eingaben / "reihe.csv", eingaben / "HERKUNFT.md", name, klima, ganz=True,
                                      richtung=a["richtung"], zu=zu, jetzt=jetzt, text=roh_text, gelesen=gelesen,
                                      datei_sha=hashlib.sha256(inhalt).hexdigest(),
                                      werkzeug="KlimaCheck-Weboberfläche, Reihe hochladen",
                                      woher="Upload in der Weboberfläche")
        with self._sperre:
            if klima.exists() or eingaben.exists():
                raise Meldung("msg.series_import.name_exists", f"Reihe {name!r} gibt es im Projekt schon; anderen Namen wählen",
                              name=name)
            neu = [o for o in (projekt / "klima", projekt / "eingaben") if not o.exists()]
            for o in neu:
                o.mkdir()
            gesetzt, temp = [], []
            try:
                temp = [ri.vorbereitungsordner(projekt / "eingaben"), ri.vorbereitungsordner(projekt / "klima")]
                (temp[0] / "reihe.csv").write_bytes(inhalt)
                (temp[0] / "HERKUNFT.md").write_text(roh_text, encoding="utf-8")
                ri.schreiben(temp[1], name, prot, herkunft)
                for quelle, ziel in zip(temp, (eingaben, klima)):
                    os.rename(quelle, ziel)
                    gesetzt.append(ziel)
            except BaseException:
                for g in gesetzt:
                    shutil.rmtree(g, ignore_errors=True)
                for t in temp:
                    shutil.rmtree(t, ignore_errors=True)
                for o in reversed(neu):
                    if o.exists() and not any(o.iterdir()):
                        o.rmdir()
                raise
        kennung = f"projekte/{standort}/klima/{name}/{name}_protokoll.json"
        self.protokolliere("messreihe_hochgeladen", standort=standort, messreihe=kennung, stunden=len(stunden))
        # Strahlung (Originalzeilen) und Druck: dieselben Zahlen wie in HERKUNFT.md, None ohne Strahlung
        return {"id": kennung, "name": name, "stunden": len(stunden), "tage": [prot["tage"][0], prot["tage"][-1]],
                "strahlung": gelesen["strahlung"], "druck": gelesen["druck"], "zeitbezug": gelesen["zeitbezug"],
                "nicht_verwendet": gelesen["nicht_verwendet"], "entfallen_utc": gelesen["entfallen_utc"]}

    def try_hochladen(self, dateiname: str, inhalt: bytes, abruf: str, reihen: list[str]) -> dict:
        """TRY-ZIP oder .dat einer Kachel ablegen und gewählte Gesamtreihen bauen (nur Verwaltung)."""
        from klimacheck_core import reihen_import as ri
        dateien = ri.try_upload_dateien(inhalt, dateiname)
        with self._sperre:
            r = ri.try_hochladen(dateien, Path(str(dateiname)).name, abruf, reihen,
                                 wurzel=self.daten / "gemeinsam" / "klima" / "try")
        self.protokolliere("try_hochgeladen", kachel=r["kachel"], neu=r["neu"], gebaut=r["reihen_gebaut"])
        return r

    def antrieb(self, name: str) -> dict:
        for a in self.antriebe():
            if a["name"] == name:
                return a
        raise Meldung("msg.forcing.profile_not_found", f"Meteo-Profil {name!r} gibt es nicht", forcing_name=name)

    def antrieb_speichern(self, name: str, werte: dict) -> dict:
        if not NAME.match(name) or name == self.ANTRIEB_VORGABE:
            raise Meldung("msg.forcing.profile_name_invalid", "Profilname: 1–24 Zeichen a–z, 0–9, _ (nicht 'heisser_tag')",
                          max_length=24, reserved_name="hot_day")
        from klimacheck_core.antrieb import SimpleForcing, stundenprofile
        werte = dict(werte)
        wasser = werte.pop("wasser_t", None)                   # Wassertemperatur der Wasserflächen (fall_bauen.py)
        if wasser in ("", None):
            wasser = None
        elif not 0.0 <= float(wasser) <= 40.0:
            raise Meldung("msg.common.out_of_range", "Wassertemperatur: 0 bis 40 °C",
                          field="forcing.water_temperature_c", min=0, max=40)
        # richtung None: Windstille ohne Richtung, nur bei Wind 0 (Grundsatz W2, creu 24.12.2026)
        f = SimpleForcing(**{k: (None if k == "richtung" and v is None else float(v))
                             if k.startswith(("t_", "rh_", "wind", "richtung", "z0")) else int(v)
                             for k, v in werte.items()})
        if f.richtung is None and f.wind_10m != 0:
            raise Meldung("msg.forcing.wind_without_direction", "Wind über 0 ohne Richtung", hours=24,
                          field="forcing.wind_direction_deg")
        stundenprofile(f)                                      # prüft die Eingaben (Uhrzeiten, Werte)
        if not (f.t_min < f.t_max and f.rh_min < f.rh_max and f.wind_10m >= 0 and f.z0 > 0):
            raise Meldung("msg.forcing.profile_values_inconsistent", "Profil: t_min < t_max, rh_min < rh_max, Wind >= 0 (0 = windstill), z0 > 0")
        self._antrieb_ordner().mkdir(parents=True, exist_ok=True)
        d = {"werte": {k: getattr(f, k) for k in werte}, "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if wasser is not None:
            d["werte"]["wasser_t"] = float(wasser)
        (self._antrieb_ordner() / f"{name}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        self.protokolliere("meteo_profil_gespeichert", profil=name, werte=d["werte"])
        return self.antrieb(name)

    # Szenario-Austausch --------------------------------------------------
    def szenario_import(self, sid: str, name: str, inhalt: dict, *, kopie_von=None, vorlagenversion=None) -> dict:
        m = inhalt.get("massnahmen")
        if not isinstance(m, list):
            raise Meldung("msg.scenario.import_without_interventions", "Szenario-Datei ohne Liste 'massnahmen'")
        # prüft alles vor dem Speichern; Erfassungsregeln gegen den Ist-Zustand, bei der Kopie einer gespeicherten
        # Fassung (vorlagenversion) gegen diese selbst: deren alte Verstöße sind keine neue Eingabe (A2)
        self._erfassung(sid, m if vorlagenversion else None, m)
        with self._sperre:
            if name == "ist" or self._sz_datei(sid, name).exists():
                raise Meldung("msg.scenario.scenario_exists", f"Szenario {name!r} existiert bereits",
                              scenario_name=name)
            sz = {"name": name, "basis": sid, "importiert_aus": inhalt.get("name"),
                  **({"kopie_von": kopie_von, "vorlagenversion": vorlagenversion} if vorlagenversion else {}),
                  "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "massnahmen": m,
                  **{k: str(inhalt[k]) for k in ("beschreibung", "fokus") if inhalt.get(k)}}
            self._speichern(sid, sz)
        self.protokolliere("szenario_importiert", standort=sid, szenario=name, massnahmen=len(m))
        return sz

    # Läufe ---------------------------------------------------------------
    def aktive_laeufe(self, alter_s: float = 180.0) -> list[str]:
        """PALM-Läufe mit frischem RUN_CONTROL im palmrun-Arbeitsordner (auch von außerhalb gestartet)."""
        if self.k.rolle == "web":
            from .rechenknoten import AUFTRAGSDATEI, Laufauftraege
            auftraege = Laufauftraege(self.k)
            return sorted(p.parent.name for p in self.k.jobs.glob(f"*/{AUFTRAGSDATEI}")
                          if (s := auftraege.status(p.parent)) and s["zustand"] == "laeuft")
        import time
        aus = []
        from .palmteile import arbeitskataloge
        grenze = time.time() - alter_s
        for katalog in arbeitskataloge(self.k.palm_arbeit, self.k.palmrun_optionen):
            for rc in katalog.glob("*/RUN_CONTROL"):
                try:
                    if rc.stat().st_mtime > grenze:
                        aus.append(rc.parent.name.rsplit(".", 1)[0])
                except FileNotFoundError:
                    continue
        # Läufe der Warteschlange, auch in Fallbau und pmeteo vor RUN_CONTROL
        from . import warteschlange as ws
        for datei in self.k.jobs.glob("*/status.json"):
            st = ws.status(datei.parent)
            if st and st["zustand"] in ws.AKTIV and ws.lebt(st):
                aus.append(datei.parent.name)
        return sorted(set(aus))

    def _fortschritt(self, fall: str) -> dict | None:
        from .batch import run_control
        from .pipeline import modellsekunden

        job = self.k.jobs / fall
        datei = run_control(self.k, job)
        if datei is None:
            return None
        try:
            with datei.open("rb") as kontrolle:
                stat = os.fstat(kontrolle.fileno())
                offset = max(0, stat.st_size - 65536)
                kontrolle.seek(offset)
                zeilen = kontrolle.read(65536).decode(errors="replace").splitlines()
        except OSError:
            return None
        t = modellsekunden(zeilen[bool(offset):])
        if t is None:
            return None
        f = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        ende = 0.0 if f.get("modus") == "oberflaeche" else (f["les_ortszeit"][1] - f["les_ortszeit"][0]) * 3600.0
        if ende > 0 and f.get("les_minuten") is not None:
            ende = f["les_minuten"] * 60
        # Anteil pro Phase, weil Oberflächenvorlauf und Atmosphäre sehr unterschiedlich schnell rechnen.
        if t < 0 or ende <= 0:
            vorlauf_s = f.get("oberflaechenvorlauf_s", 86400.0)
            anteil = (t + vorlauf_s) / vorlauf_s if vorlauf_s > 0 else 0
        else:
            anteil = t / ende
        # Restzeit aus dem beobachteten Tempo dieser Phase (Wandzeit = Änderungszeit von RUN_CONTROL),
        # erst nach mindestens 5 min Beobachtung; nach einem Neustart des Servers beginnt sie neu
        phase = "vorlauf" if t < 0 or ende <= 0 else f.get("modus", "les")
        wand = stat.st_mtime
        # Pausen gehören nicht ins Tempo: neu beobachten, sobald sich angehalten oder pausen_s ändert, gleich ob
        # über die Oberfläche, die Kommandozeile oder sichern() fortgesetzt wurde
        from . import warteschlange as ws
        st = ws.status(self.k.jobs / fall) or {}
        pause = (bool(st.get("angehalten")), st.get("pausen_s"))
        erst = self._tempo.get(fall)
        if erst is None or erst[0] != phase or t < erst[2] or erst[3:] != (pause,):
            self._tempo[fall] = erst = (phase, wand, t, pause)
        rest_h = None
        if wand - erst[1] >= 300.0 and t > erst[2]:
            tempo = (t - erst[2]) / (wand - erst[1])             # simulierte s je Wand-s
            ziel = 0.0 if phase == "vorlauf" else ende
            rest_h = round(max(0.0, ziel - t) / tempo / 3600.0, 1)
        return {"simulierte_zeit_s": t, "vorlauf": t < 0, "anteil": max(0.0, min(1.0, anteil)), "phase": phase,
                "rest_h": rest_h, "ortszeit_h": f.get("zeit_null_ortszeit", f["les_ortszeit"][0]) + t / 3600.0}

    # Laufname <kürzel>_<szenario>_<kennung> (creu 29.12.2026, ersetzt kc_<projekt>_…_<n> vom 28.12.2026): Der Fall
    # wird unter einem vorläufigen Namen vorbereitet; aus dem fertigen Rezept bildet laufkennung die Kennung
    # (Prüfsumme der Rechenparameter, ohne Name, Pfade, Prozesszahl und Drucklöser). Gleiche Parameter ergeben
    # denselben Namen: Gibt es ihn schon als Laufordner oder in der Ablage, entsteht kein zweiter Lauf.
    @staticmethod
    def _vorlaeufiger_fall() -> str:
        import uuid
        return f"neu_{uuid.uuid4().hex[:16]}"

    def _abgelegt(self, sid: str, fall: str) -> bool:
        return any(p.exists() for p in (self.daten / "projekte" / sid / "ergebnisse" / fall,
                                         self.daten / "ergebnisse" / fall))

    def _kennung_vergeben(self, vorlaeufig: str) -> str:
        """Endgültiger Name für einen vorläufig vorbereiteten Fall: Ordner und Dateien umbenennen, den Namen in den
        Texten des Ordners (Rezept, Pfade) ersetzen, Register und <fall>_kennung.txt schreiben."""
        import shutil
        from klimacheck_core import fallrezept
        alt = self.k.jobs / vorlaeufig
        r = fallrezept.laden(alt / f"{vorlaeufig}_rezept.json", quellen_pruefen=False)
        k = lk.kennung(r)
        sid = r["projekt"]["kennung"]
        fall = lk.laufname(self.projekt_kuerzel(sid), r["projekt"]["szenario"], k)
        if len(fall) > 80:                                   # PALM run_identifier (LEN=80); Kürzel 8, Szenario 24
            shutil.rmtree(alt, ignore_errors=True)
            raise Meldung("msg.case_recipe.case_id_too_long", f"Fallname {fall} länger als 80 Zeichen (PALM run_identifier)",
                          case_id=fall, max_length=80)
        with self._sperre:
            if (self.k.jobs / fall).exists() or self._abgelegt(sid, fall):
                shutil.rmtree(alt, ignore_errors=True)
                raise Meldung("msg.run.same_run_exists",
                              f"Einen Lauf mit diesen Parametern gibt es schon: {fall}", case_id=fall)
            alt.rename(self.k.jobs / fall)
        job = self.k.jobs / fall
        for p in sorted(job.iterdir()):
            if p.name.startswith(vorlaeufig):
                p.rename(job / (fall + p.name[len(vorlaeufig):]))
        for p in sorted(job.rglob("*")):
            if p.is_file() and p.suffix in (".json", ".txt", ".log", ".yaml"):
                inhalt = p.read_text(encoding="utf-8")
                if vorlaeufig in inhalt:
                    p.write_text(inhalt.replace(vorlaeufig, fall), encoding="utf-8")
        e = lk.eintrag(fall, fallrezept.laden(job / f"{fall}_rezept.json"))
        if e["kennung"] != k:
            raise RuntimeError(f"Laufkennung nach dem Umbenennen verändert: {k} → {e['kennung']}")
        lk.register_schreiben(self.daten, e)
        (job / f"{fall}_kennung.txt").write_text(self.kennung_text(e), encoding="utf-8")
        return fall

    def kennung_zeilen(self, e: dict, fall_json: dict | None = None, sprache: str = "de") -> list[dict]:
        """Rückwandlung eines Registereintrags in beschriftete Zeilen (ui.run_id.*); Wetter mit Kurzform."""
        from . import sprachmodul
        aus = []
        for schluessel, wert in lk.anzeige(e["inhalt"], wetter=e.get("wetter"), fall_json=fall_json):
            if schluessel == "weather" and wetter_kurzform(wert) != wert:
                wert = f"{wetter_kurzform(wert)} ({wert})"
            aus.append({"schluessel": schluessel, "titel": sprachmodul.text(f"ui.run_id.{schluessel}", None, sprache),
                        "wert": wert})
        return aus

    def kennung_text(self, e: dict, fall_json: dict | None = None, sprache: str = "de") -> str:
        """Inhalt von <fall>_kennung.txt und Kopf der Protokolle: dieselben Zeilen wie der Knopf „Parameter“ und scripts/kennung.py."""
        from . import sprachmodul
        zeilen = self.kennung_zeilen(e, fall_json, sprache)
        breite = max(len(z["titel"]) for z in zeilen)
        kopf = sprachmodul.text("ui.run_id.heading", {"run_id": e["kennung"], "case_id": e["fall"]}, sprache)
        return "\n".join([kopf] + [f"{z['titel']:<{breite}}  {z['wert']}" for z in zeilen]) + "\n"

    def lauf_kennung(self, fall: str, vergleich: str | None = None, sprache: str = "de") -> dict:
        """Parameter eines Laufs (Knopf „Parameter“, scripts/kennung.py): aus dem Rezept im Laufordner, sonst aus der Ablage, sonst
        aus dem Register; mit ``vergleich`` dazu die Unterschiede. Auch für Läufe mit altem Namen (Kennung aus dem
        Rezept berechnet)."""
        a = self._kennung_eintrag(fall)
        aus = {"fall": fall, "kennung": a["kennung"], "im_namen": lk.kennung_im_namen(fall) == a["kennung"],
               "zeilen": self.kennung_zeilen(a, a.get("fall_json"), sprache)}
        if vergleich:
            b = self._kennung_eintrag(vergleich)
            aus["vergleich"] = vergleich
            aus["unterschiede"] = [{"feld": f, "a": x, "b": y} for f, x, y in lk.unterschiede(a["inhalt"], b["inhalt"])]
        return aus

    def _kennung_eintrag(self, fall: str) -> dict:
        from klimacheck_core import fallrezept
        from .ablegen import ziel_ordner
        if not re.match(r"^[A-Za-z0-9_]{1,80}$", fall or ""):        # auch ohne Laufordner (abgelegt, archiviert)
            raise Meldung("msg.run.case_unknown", f"Fall {fall!r} unbekannt", case_id=fall)
        job = self.k.jobs / fall
        orte = [job, ziel_ordner(self.k.daten, job, fall) / "lauf"]
        for ort in orte:
            rezept = ort / f"{fall}_rezept.json"
            if rezept.is_file():
                e = lk.eintrag(fall, fallrezept.laden(rezept, quellen_pruefen=False))
                fj = ort / f"{fall}_fall.json"
                if fj.is_file():
                    e["fall_json"] = json.loads(fj.read_text(encoding="utf-8"))
                return e
        e = lk.register_lesen(self.daten, lk.kennung_im_namen(fall) or "")
        if e is None or e.get("fall") != fall:
            raise Meldung("msg.run.run_id_unknown", f"Zu {fall} sind keine Parameter vorhanden", case_id=fall)
        return e

    # Projektkürzel (creu 29.12.2026): höchstens 8 Zeichen a–z, 0–9, _, vorgeschlagen <5 Buchstaben>_<n>, in projekt.json
    def _projektdatei(self, sid: str) -> Path:
        """projekt.json des Projekts; bei einem Projekt der Altablage (KC_PAKETE/<id>/, ohne projekte/<id>/) die Datei
        neben paket.json, die nur titel und kuerzel hält (legacy_hof, creu 29.12.2026). Sie zählt nicht zu den
        Paketdateien (fallrezept.PAKET_DATEIEN) und ändert keine Laufkennung."""
        if not self._projekt(sid).is_dir() and (self.k.pakete / sid / "paket.json").is_file():
            return self.k.pakete / sid / "projekt.json"
        return self._projekt(sid) / "projekt.json"

    def _projekttitel(self, sid: str) -> str:
        pj = self._projektdatei(sid)
        if pj.is_file() and (titel := json.loads(pj.read_text(encoding="utf-8")).get("titel")):
            return titel
        try:
            return json.loads((self.paket_ordner(sid) / "paket.json").read_text(encoding="utf-8")).get("name") or sid
        except OSError:
            return sid

    def _kuerzel_belegt(self, ohne: str | None = None) -> set[str]:
        belegt = set()
        for pj in [*self.daten.glob("projekte/*/projekt.json"), *self.k.pakete.glob("*/projekt.json")]:
            if pj.parent.name == ohne:
                continue
            try:
                k = json.loads(pj.read_text(encoding="utf-8")).get("kuerzel")
            except (OSError, ValueError):
                continue
            if k:
                belegt.add(k)
        return belegt

    def kuerzel_neu(self, titel: str, kuerzel: str | None = None, ohne: str | None = None) -> str:
        """Kürzel für ein neues Projekt: das angegebene (geprüft) oder der Vorschlag aus dem Titel."""
        belegt = self._kuerzel_belegt(ohne)
        if not kuerzel:
            return lk.kuerzel_vorschlag(titel, belegt)
        if not lk.KUERZEL.match(kuerzel):
            raise Meldung("msg.project.short_name_invalid", "Projektkürzel: 1–8 Zeichen a–z, 0–9 und _, Anfang ein Buchstabe",
                          max_length=lk.KUERZEL_MAX)
        if kuerzel in belegt:
            raise Meldung("msg.project.short_name_taken", f"Projektkürzel {kuerzel} ist schon vergeben",
                          short_name=kuerzel)
        return kuerzel

    def projekt_kuerzel(self, sid: str, *, festhalten: bool = True) -> str:
        """Kürzel aus projekt.json. Ein Projekt ohne Kürzel (vor dem 29.12.2026 angelegt) bekommt den Vorschlag;
        mit ``festhalten`` wird er in projekt.json eingetragen (beim ersten Lauf). Projekte der Altablage ohne
        projekt.json behalten den Vorschlag ohne Eintrag; ihr Kürzel steht in KC_PAKETE/<id>/projekt.json
        (_projektdatei, eingetragen mit scripts/projektkuerzel_vergeben.py)."""
        pj = self._projektdatei(sid)
        d = json.loads(pj.read_text(encoding="utf-8")) if pj.is_file() else {}
        if d.get("kuerzel"):
            return d["kuerzel"]
        with self._sperre:
            k = self.kuerzel_neu(self._projekttitel(sid), ohne=sid)
            if festhalten and pj.is_file():
                d["kuerzel"] = k
                tmp = pj.with_name(pj.name + ".tmp")
                tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                os.replace(tmp, pj)
        return k

    # utc_versatz ist keine Einstellung: bestimmt aus der Paketzeitzone (ortszeit, creu 24.12.2026)
    EINSTELLUNGEN = ("von", "bis", "tag", "winddamp", "baeume_weglassen", "sonne_ab", "modus", "antrieb",
                     "puffer", "transpiration", "kontext", "antrieb_reihe", "ensemble", "wind_min", "vorlauf_verfahren",
                     "boden_quelle", "boden_tief_c", "boden_begruendung", "pufferart", "fft_anpassung", "fft_unten")

    def fall_vorbereiten(self, sid: str, name: str,
                         von: int = FALLVORGABEN["von"],
                         bis: int = FALLVORGABEN["bis"], tag: str = FALLVORGABEN["tag"],
                         winddamp: bool | None = None,
                         baeume_weglassen: bool = FALLVORGABEN["baeume_weglassen"],
                         sonne_ab: float | None = FALLVORGABEN["sonne_ab"],
                         modus: str = FALLVORGABEN["modus"], antrieb: str | None = None,
                         puffer: float | None = FALLVORGABEN["puffer"],
                         pufferart: str = FALLVORGABEN["pufferart"],
                         fft_anpassung: str | None = None, fft_unten: dict | None = None,
                         transpiration: bool = FALLVORGABEN["transpiration"],
                         kontext: float = FALLVORGABEN["kontext"], notizen: dict | None = None,
                         antrieb_reihe: str | None = None, ensemble: int = FALLVORGABEN["ensemble"],
                         wind_min: float | None = FALLVORGABEN["wind_min"],
                         vorlauf_verfahren: str | None = FALLVORGABEN["vorlauf_verfahren"],
                         boden_quelle: str | None = FALLVORGABEN["boden_quelle"],
                         boden_tief_c: float | None = FALLVORGABEN["boden_tief_c"],
                         boden_begruendung: str | None = FALLVORGABEN["boden_begruendung"],
                         zweck: str | None = None, tags: list[str] | None = None,
                         rechenwerte: dict | None = None, wetter_werte: dict | None = None,
                         richtung_fest: float | None = None, oberflaeche_windpuffer: bool = False,
                         hmax_anker: float | None = None) -> dict:
        """Fallnamen reservieren (Jobordner), Szenario und Antrieb einfrieren, Befehl für fall_bauen.py bilden.
        Gebaut wird nicht; das macht fall_bauen() oder das Startskript eines Batchs.
        richtung_fest: feste Richtung des Falls (Grad), nur bei einer Reihe ohne Richtung mit Rechenwind über 0
        (Grundsatz W2, creu 24.12.2026); steht in der Reihenkopie mit Herkunft „im Fall vorgegeben“.
        winddamp None: Vorgabe der Pufferart (gleichmäßig ein, sonst aus; creu 25.12.2026).
        Oberflächenrechnung: immer der schmale Rand (fallrezept.PUFFER_RAND, creu 25.12.2026, Teil 4a-B), ein
        gelieferter Faktor zählt nicht; oberflaeche_windpuffer=True nur für Vergleichsrechnungen
        (scripts/legacy_hof_randvergleich.py), kein Server-Weg."""
        from klimacheck_core import fallrezept
        if modus == "oberflaeche" and not oberflaeche_windpuffer:
            puffer = fallrezept.PUFFER_RAND
        from klimacheck_core.laufkennzeichnung import erstellen, pruefen
        from . import profile
        kennung = (profile.ORDNUNG.get() or {}).get("szenarioeigentum", {}).get(sid+"/"+name, {})
        if zweck is None:
            zweck = kennung.get("typ")
        if tags is None:
            tags = kennung.get("tags")
        zweck, tags = pruefen(zweck, tags)
        fallrezept.von_aussen_ablehnen(rechenwerte or {})   # Pufferstufe, Wind-/Pufferregel (DECISIONS W2/W3)
        rechnung = fallrezept.rechnung(dict(von=von, bis=bis, tag=tag,
            **({} if winddamp is None else {"winddamp": winddamp}), pufferart=pufferart,
            # FFT-Anpassung (creu 25.12.2026): None bei LES = Vorgabe „kleiner“ (fallrezept.vorbereiten)
            fft_anpassung=fft_anpassung, fft_unten=fft_unten,
            baeume_weglassen=baeume_weglassen, sonne_ab=sonne_ab, modus=modus, puffer=puffer,
            transpiration=transpiration, kontext=kontext, ensemble=ensemble, wind_min=wind_min,
            vorlauf_verfahren=vorlauf_verfahren, boden_quelle=boden_quelle, boden_tief_c=boden_tief_c,
            boden_begruendung=boden_begruendung, **(rechenwerte or {})))
        self.kontext_pruefen(sid, rechnung["kontext"])
        if wetter_werte is not None:
            wetter_werte = self.rezept_wetter_pruefen(wetter_werte)
            if antrieb_reihe:
                raise Meldung("msg.forcing.series_not_replaceable_by_ideal", "Messreihe kann nicht durch ideale Wetterwerte ersetzt werden")
        if antrieb and antrieb_reihe:
            raise Meldung("msg.forcing.profile_or_series", "Meteo-Profil oder Messreihe, nicht beides")
        if wind_min is not None and not antrieb_reihe:
            raise Meldung("msg.forcing.wind_min_requires_series", "Mindestwind nur mit Messreihe")
        fallrezept.mindestwind_les_pruefen(rechnung["wind_min"], rechnung["modus"])   # LES wie gemessen (W1, F2)
        reihe = Path(antrieb_reihe).expanduser() if antrieb_reihe else None
        if reihe is not None and not reihe.is_file():
            relativ = reihe.resolve()
            basis = self.daten.resolve()
            kennung = relativ.relative_to(basis).as_posix() if relativ.is_relative_to(basis) else ""
            from klimacheck_core.messreihe import entfallen_meldung
            entfallen_meldung(reihe)                     # Schnitt 0.2 (DECISIONS W6): Meldung statt „nicht vorhanden“
            raise Meldung("msg.forcing.series_not_found", "Messreihe nicht vorhanden (Protokoll aus antrieb_bauen.py)",
                          series=kennung, nur_protokoll={"path": str(reihe)})
        if richtung_fest is not None and reihe is None:
            raise Meldung("msg.forcing.case_direction_not_allowed", "Feste Richtung im Fall nur mit Messreihe",
                          field="forcing.case_direction_deg")
        # Ortszeit aus der Paketzeitzone und dem Lauftag (creu 24.12.2026); ein mitgegebener gleicher Wert gilt
        from klimacheck_core.ortszeit import versatz_fuer_fall
        rechnung["utc_versatz"] = versatz_fuer_fall(self.paket_ordner(sid), rechnung["tag"],
                                                    rechnung["utc_versatz"])["utc_versatz"]
        aus = None
        if reihe is not None:
            # Mindestwind je Fall und Rechenart (DECISIONS W1), Tagesausschnitt der Gesamtreihe, Richtung des Falls
            # (W2) und Richtung je Stunde (LES): fallrezept.reihenkopie, dieselbe Funktion wie im Direktaufruf (Punkt 6)
            prot = json.loads(reihe.read_text(encoding="utf-8"))
            aus, rechnung["wind_min"], _herkunft = fallrezept.reihenkopie(prot, rechnung, paket=self.paket_ordner(sid),
                                                                          feste_richtung=richtung_fest)
            aus["ausschnitt_quelle"] = str(reihe)
        sz = self.szenario(sid, name)
        if sz["name"] == "ist" and not sz["massnahmen"]:
            sz = None
        profil = ({"name": f"reihe_{reihe.stem.removesuffix('_protokoll')}"} if reihe is not None
                  else self.antrieb(antrieb or self.ANTRIEB_VORGABE))
        if wetter_werte is not None:
            profil = {"name": "fallwetter", "werte": wetter_werte}
        kennzeichnung = erstellen(self.standort_von(sid), zweck=zweck, tags=tags, szenario=name, ensemble=ensemble,
                                  typen=[m["typ"] for m in (sz or {}).get("massnahmen", [])])
        fall = self._vorlaeufiger_fall()                 # endgültiger Name nach dem Rezept (_kennung_vergeben)
        job = self.k.jobs / fall
        job.mkdir(parents=True)
        kenn_datei = job / f"{fall}_kennzeichnung.json"
        kenn_datei.write_text(json.dumps(kennzeichnung, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        eingaben = dict(paket=str(self.paket_ordner(sid)), quelle=None, szenario=None,
                        antrieb=None, antrieb_reihe=None)
        if sz is not None:
            sz_datei = job / f"{fall}_szenario.json"
            sz_datei.write_text(json.dumps(sz, ensure_ascii=False, indent=2), encoding="utf-8")
            eingaben["szenario"] = str(sz_datei)
        if reihe is not None:
            kopie = job / f"{fall}_antrieb_reihe.json"
            kopie.write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            eingaben["antrieb_reihe"] = str(kopie)
        else:
            kopie = job / f"{fall}_antrieb.json"
            kopie.write_text(json.dumps(profil, ensure_ascii=False, indent=2), encoding="utf-8")
            eingaben["antrieb"] = str(kopie)
        notizen = {"standort_id": sid, "szenario_name": name, "antrieb_name": profil["name"], **(notizen or {}),
                   "code_stand": lk.code_stand()}                 # Teil der Laufkennung (creu 29.12.2026)
        if reihe is not None:
            # Tags der Reihe einfrieren (Teil 3 A, creu 25.12.2026): Stand beim Anlegen, als Text in den Notizen;
            # ohne Tags kein Eintrag, alte Fälle bleiben unverändert. Eine defekte Tagdatei hält den Fall nicht auf.
            tags = self._reihe_tags_lesen(reihe)["tags"]
            if tags:
                from klimacheck_core import reihe_tags
                notizen["reihe_tags"] = reihe_tags.notiz(tags)
        rezept = fallrezept.vorbereiten(fall=fall, jobs=self.k.jobs, eingaben=eingaben,
            # hmax_anker: Oberfläche in Einfach und Unterricht ohne festes h_max, der größere Höchstwert des Projekts
            # (server._hmax_anker, creu 26.12.2026); sonst wie bisher h_max über die Szenarien des Projekts.
            # Beim Bau gilt max(Anker, Szene).
            werte={**rechnung, "hmax": (rechenwerte or {}).get(
                "hmax", round(hmax_anker if hmax_anker is not None else self.hmax(sid), 2))},
            notizen=notizen, kennzeichnung=kennzeichnung, oberflaeche_windpuffer=oberflaeche_windpuffer,
            projekt=dict(kennung=sid, domain=self.standort_von(sid), szenario=name),
            ausfuehrung=dict(palm_arbeit=str(self.k.palm_arbeit), palmrun=self.k.palmrun,
                            palmrun_optionen=self.k.palmrun_optionen, pmeteo_venv=str(self.k.pmeteo_venv)) if self.k.palmrun and self.k.rolle != "web" else None)
        fallrezept.speichern(rezept)
        fall = self._kennung_vergeben(fall)
        job = self.k.jobs / fall
        datei = job / f"{fall}_rezept.json"
        rezeptinfo = dict(datei=str(datei), sha256=fallrezept.sha256(datei), version=rezept["version"])
        cmd = [self.k.python, str(FALL_BAUEN), "--rezept", str(datei), "--rezept-sha256", rezeptinfo["sha256"]]
        return {"fall": fall, "job": job, "befehl": cmd, "profil": profil["name"], "standort": sid, "szenario": name,
                "laufkennzeichnung": kennzeichnung, "fallrezept": rezeptinfo,
                "utc_versatz": rezept["rechnung"]["utc_versatz"]}

    @staticmethod
    def rezept_wetter_pruefen(werte):
        from klimacheck_core.fallrezept import _wetter
        from klimacheck_core.antrieb import SimpleForcing, ANTRIEB_FELDER, stundenprofile
        w = _wetter({"werte": werte})["werte"]
        f = SimpleForcing(**{k:w[k] for k in ANTRIEB_FELDER})
        if not (f.t_min < f.t_max and 0 <= f.rh_min < f.rh_max <= 100 and f.wind_10m >= 0
                and f.z0 > 0 and (f.richtung is None or 0 <= f.richtung <= 360)):   # None: Windstille (W2, _wetter)
            raise Meldung("msg.forcing.weather_values_invalid", "Wetter: Min < Max, Feuchte 0–100 %, Wind ≥ 0, Rauigkeit > 0, Richtung 0–360°")
        if "wasser_t" in w and not 0 <= w["wasser_t"] <= 40:
            raise Meldung("msg.common.out_of_range", "Wassertemperatur: 0–40 °C",
                          field="forcing.water_temperature_c", min=0, max=40)
        if any(type(w[k]) is not int for k in ("h_t_min", "h_t_max", "h_rh_min", "h_rh_max")):
            raise Meldung("msg.forcing.weather_times_whole_hours", "Wetterzeitpunkte müssen ganze Stunden sein")
        stundenprofile(f)
        return w

    def rezept_kopieren(self, fall, sha256, rechnung, *, zweck=None, tags=None, wetter_werte=None, ablauf=None):
        """Gefrorene Eingaben als Vorlage verwenden, ohne den heutigen Projektstand zu laden."""
        from klimacheck_core import fallrezept
        from klimacheck_core.laufkennzeichnung import erstellen
        self.fall_rezept(fall)
        alt = fallrezept.laden(self.k.jobs / fall / f"{fall}_rezept.json", erwartet=sha256)
        if "wasser_temperatur" not in rechnung:   # Kopie erbt die Wassertemperatur der Vorlage (DECISIONS 21.12., Entscheidung 6)
            rechnung = {**rechnung, "wasser_temperatur": alt["rechnung"]["wasser_temperatur"]}
        if "wind_min" not in rechnung:            # Mindestwind ist mit der eingefrorenen Reihe festgelegt (DECISIONS W1)
            rechnung = {**rechnung, "wind_min": alt["rechnung"]["wind_min"]}
        # Pufferstufe und Wind-/Pufferregel bestimmt die Kopie als neues Rezept (DECISIONS W2/W3, creu 23.12.2026):
        # mitgegebene Werte (etwa die Rechnung der Vorlage) gelten nicht; von außen lehnt sie schon
        # server.formular_speichern ab. Eine Vorlage mit Pufferstufe braucht in der Kopie den Faktor.
        rechnung = {k: v for k, v in rechnung.items() if k not in fallrezept.GESPERRT}
        # FFT-Anpassung nur bei LES (creu 25.12.2026): eine von der Vorlage geerbte Angabe entfällt bei einem anderen
        # Ziel; eine andere mitgegebene Angabe lehnt fallrezept.fft_pruefen ab
        if rechnung.get("modus", alt["rechnung"]["modus"]) != "les":
            rechnung = {k: (None if k in ("fft_anpassung", "fft_unten") and v == alt["rechnung"].get(k) else v)
                        for k, v in rechnung.items()}
        # Drucklöser (creu 28.12.2026): Löser der Vorlage; eine alte LES-Vorlage ohne Angabe ergibt ausdrücklich poisfft
        rechnung = {**rechnung, "druckloeser": fallrezept.druckloeser_kopie(alt["rechnung"], rechnung)}
        # Ortszeit (creu 24.12.2026): der geerbte Versatz der Vorlage gilt nicht als Angabe, die Kopie bestimmt ihn zu
        # ihrem Tag neu (fallrezept.vorbereiten); ein anderer mitgegebener Wert wird dort geprüft
        if alt["eingaben"]["paket"] and rechnung.get("utc_versatz") == alt["rechnung"]["utc_versatz"]:
            rechnung = {k: v for k, v in rechnung.items() if k != "utc_versatz"}
        r = fallrezept.rechnung(fallrezept.puffer_nach_rechenart(rechnung))   # Rand oder Faktor (Teil 4a-B)
        if alt["eingaben"]["antrieb_reihe"] and any(r[k] != alt["rechnung"][k] for k in ("tag", "wind_min")):
            raise Meldung("msg.forcing.frozen_series_date_wind_fixed", "Tag/Mindestwind der eingefrorenen Messreihe bleiben fest; dafür einen neuen Fall aus der Reihe anlegen")
        # LES rechnet mit dem gemessenen Wind (DECISIONS W1, F2), auch aus älteren Vorlagen; vor dem neuen Jobordner
        fallrezept.kopie_les_pruefen(alt["eingaben"]["antrieb_reihe"], r["modus"])
        if wetter_werte is not None:
            wetter_werte = self.rezept_wetter_pruefen(wetter_werte)
            if not alt["eingaben"]["antrieb"]:
                raise Meldung("msg.forcing.series_has_no_ideal_values", "Messreihe besitzt keine idealen Wetterparameter")
        sid, name = alt["projekt"]["kennung"], alt["projekt"]["szenario"]
        self.kontext_pruefen(sid, r["kontext"], alt["eingaben"]["paket"])   # wie fall_vorbereiten (Teil 4a-C Punkt 7)
        kenn = erstellen(alt["projekt"]["domain"],zweck=zweck or alt["laufkennzeichnung"]["zweck"],
                         tags=alt["laufkennzeichnung"]["tags"] if tags is None else tags)
        notizen = {k:v for k,v in alt["notizen"].items() if not k.startswith("batch")}
        notizen["vorlage_fall"] = fall
        notizen["code_stand"] = lk.code_stand()
        if ablauf is not None:
            notizen["arbeitsablauf"] = ablauf
        # Wind- und Pufferregel der Kopie bestimmt fallrezept.vorbereiten (wind_regeln) nach der Rechenart der Kopie;
        # eine LES-Kopie ohne richtung_fall erhält dort die Richtung je Stunde in der neuen Reihenkopie (F-c), die
        # Prüfsummen bilden sich aus den neuen Dateien. Vorlage und ihre Kopie bleiben unverändert.
        neu = self._vorlaeufiger_fall()                   # endgültiger Name nach dem Rezept (_kennung_vergeben)
        (self.k.jobs / neu).mkdir(parents=True)
        entwurf = fallrezept.vorbereiten(fall=neu,jobs=self.k.jobs,eingaben=alt["eingaben"],werte=r,
            notizen=notizen,kennzeichnung=kenn,projekt=alt["projekt"],ausfuehrung=alt["ausfuehrung"])
        if wetter_werte is not None:
            # Nur die neue, noch unveröffentlichte Eingabekopie verändern.
            Path(entwurf["eingaben"]["antrieb"]).write_text(json.dumps({"werte":wetter_werte},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            entwurf["notizen"]["antrieb_name"] = "fallwetter"
            entwurf["pruefsummen"] = fallrezept._quellen(entwurf["eingaben"])
        fallrezept.speichern(entwurf)
        return self.fall_rezept(self._kennung_vergeben(neu))

    def rezept_vom_basislauf(self, basis: str, sid: str, name: str, *, zweck=None, tags=None, ablauf=None) -> dict:
        """Neues Rezept eines Kurszugangs vom Basislauf des Kurses (4b-2 Punkt 3, creu 26.12.2026): Tag, Wetter samt
        eingefrorener Reihe, Rand, Umgebung, Bodenquelle, h_max-Anker und alle Rechenwerte kommen aus dem Rezept des
        Basislaufs, das Szenario ist der heutige Stand der Variante ``name``. Werte einer Anfrage zählen nicht.
        Nur Oberfläche. Wäre die Variante höher als der Basislauf, ergäbe das ein anderes Gitter und keinen Vergleich:
        dann Meldung msg.course.idea_changes_grid vor dem Anlegen, kein Jobordner."""
        from klimacheck_core import fallrezept, fft_vorschau
        from klimacheck_core.laufkennzeichnung import erstellen, pruefen
        self.fall_rezept(basis)
        alt = fallrezept.laden(self.k.jobs / basis / f"{basis}_rezept.json")
        if alt["projekt"]["kennung"] != sid:
            raise Meldung("msg.course.baseline_other_project", "Der Basislauf des Kurses gehört zu einem anderen Projekt")
        if alt["rechnung"]["modus"] != "oberflaeche":
            raise Meldung("msg.course.baseline_not_surface", "Der Basislauf des Kurses ist keine Oberflächenrechnung")
        gebaut = self.k.jobs / basis / f"{basis}_fall.json"
        if not gebaut.is_file():
            raise Meldung("msg.course.baseline_not_built", "Der Basislauf des Kurses ist noch nicht gebaut")
        basis_hm = json.loads(gebaut.read_text(encoding="utf-8")).get("h_max_m")
        sz = self.szenario(sid, name)
        if sz["name"] == "ist" and not sz["massnahmen"]:
            sz = None
        if basis_hm is None:
            raise Meldung("msg.course.baseline_not_built", "Der Basislauf des Kurses ist noch nicht gebaut")
        r = {k: v for k, v in alt["rechnung"].items() if k not in fallrezept.GESPERRT}
        # Anker: der des Basisrezepts; ohne festen Anker („Aus Modell bestimmen“) die gebaute Höhe des Basislaufs,
        # damit das Gitter gleich bleibt (h_max beim Bau = max(Anker, Szene))
        if r.get("hmax") is None:
            r["hmax"] = float(basis_hm)
        anker = r["hmax"]
        hm = round(max(float(anker), fft_vorschau.szene_hmax(
            alt["eingaben"]["paket"], float(r.get("kontext") or 0.0), (sz or {}).get("massnahmen"),
            dz=(r.get("palm") or {}).get("dz_m"))), 2)
        if hm > float(basis_hm) + 1e-9:
            raise Meldung("msg.course.idea_changes_grid",
                          "Die Idee ist höher als der Basislauf; das Gitter ändert sich und ein Vergleich ist nicht möglich",
                          height=f"{hm:g}", baseline_height=f"{float(basis_hm or 0):g}")
        from . import profile
        kennung = (profile.ORDNUNG.get() or {}).get("szenarioeigentum", {}).get(sid + "/" + name, {})
        zweck, tags = pruefen(zweck if zweck is not None else kennung.get("typ"),
                              tags if tags is not None else kennung.get("tags"))
        kenn = erstellen(alt["projekt"]["domain"], zweck=zweck, tags=tags, szenario=name,
                         ensemble=r.get("ensemble", 0), typen=[m["typ"] for m in (sz or {}).get("massnahmen", [])])
        notizen = {k: v for k, v in alt["notizen"].items() if not k.startswith("batch") and k != "vorlage_fall"}
        notizen.update(szenario_name=name, kursbasis=basis, code_stand=lk.code_stand())
        if ablauf is not None:
            notizen["arbeitsablauf"] = ablauf
        neu = self._vorlaeufiger_fall()                   # endgültiger Name nach dem Rezept (_kennung_vergeben)
        (self.k.jobs / neu).mkdir(parents=True)
        eingaben = {**alt["eingaben"], "szenario": None}
        if sz is not None:
            sz_datei = self.k.jobs / neu / f"{neu}_szenario.json"
            sz_datei.write_text(json.dumps(sz, ensure_ascii=False, indent=2), encoding="utf-8")
            eingaben["szenario"] = str(sz_datei)
        entwurf = fallrezept.vorbereiten(fall=neu, jobs=self.k.jobs, eingaben=eingaben, werte=r, notizen=notizen,
                                         kennzeichnung=kenn, projekt={**alt["projekt"], "szenario": name},
                                         ausfuehrung=alt["ausfuehrung"])
        fallrezept.speichern(entwurf)
        return self.fall_rezept(self._kennung_vergeben(neu))

    def fall_bauen(self, sid: str, name: str, **kw) -> dict:
        self.lokaler_auftrag()
        v = self.fall_vorbereiten(sid, name, **kw)
        return self.rezept_bauen(v["fall"], v["fallrezept"]["sha256"])

    def fall_rezept(self, fall: str) -> dict:
        """Gespeicherter Plan, ohne Modellfelder oder externe Installationen zu laden."""
        from klimacheck_core import fallrezept
        job = self.k.jobs / self._fall(fall)
        pfad = job / f"{fall}_rezept.json"
        r = fallrezept.laden(pfad, quellen_pruefen=False)
        if r["fall"] != fall or Path(r["jobs"]).resolve() != self.k.jobs.resolve():
            raise Meldung("msg.case_recipe.recipe_wrong_job_folder", "Rezept gehört nicht zu diesem Jobordner")
        antrieb = r["eingaben"]["antrieb"]
        _, wetter = fallrezept.eingabe_json_lesen(antrieb, "antrieb") if antrieb else (b"", None)
        gebaute_datei = job / f"{fall}_fall.json"
        gebaut = gebaute_datei.is_file()
        if gebaut:
            bau = json.loads(gebaute_datei.read_text(encoding="utf-8"))
            palm_eingaben = (bau.get("palm_parameter") or {}).get("eingabewerte")
        else:
            palm_eingaben = None
        from klimacheck_core.standardfaelle import rezept_freigabe_noetig
        # rechenfenster: Modellzeit wie im Fallbau (Anzeige statt „9–18 Uhr (Sonnenfenster)“); palm_freigabe: dieselbe
        # Regel wie server._palm_rezeptfreigabe_pruefen (Auftrag „Ein Formular“, creu 25.12.2026)
        return dict(fall=fall, rezept=r, wetter=None if wetter is None else wetter.get("werte", wetter),
                    sha256=fallrezept.sha256(pfad), gebaut=gebaut, palm_eingaben=palm_eingaben,
                    rechenfenster=fallrezept.rezept_rechenfenster(r),
                    palm_freigabe=rezept_freigabe_noetig(r["rechnung"]))

    def fall_rezepte(self, sid: str) -> list[dict]:
        from klimacheck_core import fallrezept

        # Reihenfolge (Prüfbericht C11c, creu 25.12.2026): nicht gebaute zuerst, darin das neueste oben (Zeitpunkt des
        # Rezepts: Änderungszeit der Rezeptdatei, die nach dem Anlegen unverändert bleibt), dann die gebauten ebenso
        aus = []
        for p in self.k.jobs.glob("*/*_rezept.json"):
            r = fallrezept.rezept_json_lesen(p)
            if r.get("projekt", {}).get("kennung") == sid:
                aus.append((p.stat().st_mtime_ns, dict(fall=r["fall"], szenario=r["projekt"]["szenario"],
                                                       gebaut=(p.parent / f'{r["fall"]}_fall.json').exists())))
        aus.sort(key=lambda e: (e[1]["fall"]), reverse=True)
        aus.sort(key=lambda e: e[0], reverse=True)
        aus.sort(key=lambda e: e[1]["gebaut"])
        return [r for _, r in aus]

    def rezept_bauen(self, fall: str, sha256: str, *, starten=False, prozess_starten=None) -> dict:
        """Genau den angezeigten Plan bauen; keine aktuellen Formularwerte übernehmen."""
        if self.k.rolle == "web":
            from . import profile
            from .rechenknoten import Laufauftraege
            with self._sperre:
                erteiler = (profile.AKTEUR.get() or {}).get("id", "admin")
                return Laufauftraege(self.k).bauen(self._fall(fall), sha256, starten, erteiler)
        import fcntl
        job = self.k.jobs / self._fall(fall)
        if (job / "FERTIG").exists():
            raise Meldung("msg.case_recipe.run_finished_unchanged", "Abgeschlossener Lauf bleibt unverändert; ein neues Fallrezept verwenden")
        with (job / ".web-fallbau.lock").open("a") as sperre:
            try:
                fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as e:
                raise Meldung("msg.case_recipe.build_in_progress", "Dieser Fall wird bereits gebaut") from e
            return self._rezept_bauen(fall, sha256, prozess_starten=prozess_starten)

    def _rezept_bauen(self, fall: str, sha256: str, *, prozess_starten=None) -> dict:
        from klimacheck_core import fallrezept
        d = self.fall_rezept(fall)
        if d["gebaut"]:
            raise Meldung("msg.case_recipe.already_built", "Fall bereits gebaut; Starten in der Simulationstabelle")
        job = self.k.jobs / fall
        pfad = job / f"{fall}_rezept.json"
        rezept = fallrezept.laden(pfad, erwartet=sha256)
        if rezept["notizen"].get("batch"):
            raise Meldung("msg.case_recipe.belongs_to_batch", "Dieser Fall gehört zu einem Batch; bitte dort bauen und starten", batch_id=rezept["notizen"]["batch"])
        sid, name = rezept["projekt"]["kennung"], rezept["projekt"]["szenario"]
        from . import sprachmodul                                  # Baulog in der Sprache der Anfrage
        cmd = [self.k.python, str(FALL_BAUEN), "--rezept", str(pfad), "--rezept-sha256", sha256]
        if rezept["ausfuehrung"] is None and self.k.palmrun:
            # Rezept ohne Startkonfiguration (getrennte Rolle: angelegt auf dem Webknoten): die PALM-Quelltextkorrektur
            # nimmt die Konfiguration dieses Rechners, mit der er den Lauf auch startet (DECISIONS, creu 24.12.2026)
            cmd += ["--palm-arbeit", str(self.k.palm_arbeit), "--palmrun-optionen", self.k.palmrun_optionen]
        if self.k.rolle == "rechner":
            from .rechenknoten import ressourcen_befehl
            start = ressourcen_befehl(self.k, fall, job, cmd)
            r = (prozess_starten or partial(subprocess.run, env=sprachmodul.mit_sprache()))(start, capture_output=True,
                                                                                             text=True)
            (job / "starten.pid").unlink(missing_ok=True)
        else:
            r = subprocess.run(cmd, capture_output=True, text=True, env=sprachmodul.mit_sprache())
        (job / "fall_bauen.log").write_text(lk.kopf(job, fall) + r.stdout + r.stderr, encoding="utf-8")
        if r.returncode:
            self.protokolliere("fall_fehler", standort=sid, szenario=name, fall=fall, befehl=cmd, fehler=r.stderr[-2000:],
                               befehle=[self.befehl_text(cmd)], rc=r.returncode)
            meldung = prozessmeldung(r.stderr)
            if meldung:
                raise meldung
            raise Laufzeitfehler("msg.case_build.build_failed", "fall_bauen fehlgeschlagen", case_id=fall,
                                 nur_protokoll={"stderr": r.stderr[-2000:], "command": cmd})
        f = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        self.protokolliere("fall_gebaut", standort=sid, szenario=name, fall=fall, modus=rezept["rechnung"]["modus"],
                           profil=rezept["notizen"].get("antrieb_name"), befehl=cmd, zellen=f.get("zellen"), h_max_m=f.get("h_max_m"),
                           fenster=f.get("les_ortszeit"), befehle=[self.befehl_text(cmd)])
        return f

    def _fall(self, fall: str) -> str:
        if not re.match(r"^[A-Za-z0-9_]{1,80}$", fall or "") or not (self.k.jobs / fall).is_dir():
            raise Meldung("msg.run.case_unknown", f"Fall {fall!r} unbekannt", case_id=fall)
        return fall

    def palmrun_pruefen(self, konfig=None) -> None:
        k = self.k if konfig is None else konfig
        if not k.palmrun or not os.access(k.palmrun, os.X_OK):
            raise Meldung("msg.run.palmrun_not_found",
                          "palmrun nicht gefunden: Server mit PALM im PATH starten, KC_PALMRUN setzen "
                          "oder bash install/04_klimacheck.sh ausführen und web/starten.sh neu starten",
                          env_var="KC_PALMRUN", nur_protokoll={"path": k.palmrun})

    def lauf_starten(self, fall: str, *, ressourcen_override: bool = False, sicherung_verwerfen: bool = False) -> dict:
        """Start von vorn. Hat der Fall Sicherungsdaten, nur mit sicherung_verwerfen (ausdrücklich bestätigt)."""
        with self._sperre:
            if ressourcen_override and self.k.rolle != "gesamt":
                from .rechenknoten import nicht_verfuegbar
                raise nicht_verfuegbar()
            if self.k.rolle == "web":
                from . import profile
                from .rechenknoten import Laufauftraege
                erteiler = (profile.AKTEUR.get() or {}).get("id", "admin")
                fall = self._fall(fall)
                self.sicherung_pruefen(fall, sicherung_verwerfen)
                return Laufauftraege(self.k).start(fall, erteiler)
            return self._lauf_starten(fall, ressourcen_override=ressourcen_override,
                                      sicherung_verwerfen=sicherung_verwerfen)

    def sicherung_pruefen(self, fall: str, verwerfen: bool = False) -> None:
        """Ein Start von vorn löscht die Sicherungsdaten (palmteile, RESTART/). Ohne ausdrückliche Bestätigung
        lehnen alle Startwege ab und nennen die gesicherte Modellzeit (creu 24.12.2026; warteschlange.sicherung_pruefen,
        dieselbe Prüfung auf der Kommandozeile)."""
        from . import warteschlange as ws
        ws.sicherung_pruefen(self.k, fall, verwerfen)

    def palm_quelltext_nachtragen(self, fall: str, k) -> None:
        """PALM-Quelltextkorrekturen vor Start und Weiterrechnen für gebaute LES, je fehlender USER_CODE-Datei (Altfälle,
        Bau ohne bekannte palmrun-Konfiguration); mit der Konfiguration, mit der der Lauf startet."""
        from klimacheck_core import palm_quelltext
        for n in palm_quelltext.nachtragen(self.k.jobs / fall, fall, k.palm_arbeit, k.palmrun_optionen) or []:
            self.protokolliere("palm_quelltext_nachgetragen", fall=fall, datei=n["datei"], grund=n["grund"],
                               quelle_sha256=n["quelle_sha256"], sha256=n["sha256"])

    def lauf_abbrechen(self, fall: str) -> dict:
        """Wartenden Lauf aus der Warteschlange nehmen oder laufenden beenden (docs/laufverwaltung.md)."""
        self.lokaler_auftrag()
        from . import warteschlange as ws
        fall = self._fall(fall)
        with self._sperre:
            ws.abbrechen(self.k, fall)
        self.protokolliere("lauf_abgebrochen_von_hand", fall=fall,
                           befehle=[f"python3 -m klimacheck_web.warteschlange abbrechen {fall}"])
        return self.lauf_status(fall)

    def lauf_anhalten(self, fall: str, angehalten: bool) -> dict:
        """Laufenden Lauf schlafen legen oder fortsetzen; Kerne und Speicher bleiben reserviert (docs/laufverwaltung.md)."""
        self.lokaler_auftrag()
        from . import warteschlange as ws
        fall = self._fall(fall)
        with self._sperre:
            ws.anhalten(self.k, fall, angehalten)
        self._tempo.pop(fall, None)            # Restzeit nach dem Fortsetzen neu aus dem beobachteten Tempo
        befehl = "anhalten" if angehalten else "fortsetzen"
        self.protokolliere(f"lauf_{befehl}", fall=fall, befehle=[f"python3 -m klimacheck_web.warteschlange {befehl} {fall}"])
        return self.lauf_status(fall)

    def lauf_sichern(self, fall: str) -> dict:
        """Laufende LES nach einer Sicherung beenden; Kerne und RAM werden frei (docs/laufverwaltung.md)."""
        self.lokaler_auftrag()
        from . import warteschlange as ws
        fall = self._fall(fall)
        with self._sperre:
            ws.sichern(self.k, fall)
        self._tempo.pop(fall, None)
        self.protokolliere("lauf_sichern", fall=fall, befehle=[f"python3 -m klimacheck_web.warteschlange sichern {fall}"])
        return self.lauf_status(fall)

    def lauf_weiterrechnen(self, fall: str) -> dict:
        """Lauf ab der letzten Sicherung wieder einreihen (nach Sichern, Abbruch oder Absturz)."""
        self.lokaler_auftrag()
        from . import warteschlange as ws
        fall = self._fall(fall)
        job = self.k.jobs / fall
        fj = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        from .batch import fall_konfig
        k = fall_konfig(self.k, fall, job, fj.get("fallrezept"))
        self.palmrun_pruefen(k)
        from klimacheck_core import palm_stufe     # Sicherung nur mit derselben PALM-Fassung (creu 25.12.2026)
        palm_stufe.vor_start(job, fall, k.palm_arbeit, k.palmrun_optionen, fortsetzen=True, schreiben=False)
        with self._sperre:
            self.palm_quelltext_nachtragen(fall, k)
            ws.weiterrechnen(self.k, fall)
        self._tempo.pop(fall, None)
        self.protokolliere("lauf_weiterrechnen", fall=fall,
                           befehle=[f"python3 -m klimacheck_web.warteschlange weiterrechnen {fall}"])
        return self.lauf_status(fall)

    def _lauf_starten(self, fall: str, *, ressourcen_override: bool = False, sicherung_verwerfen: bool = False) -> dict:
        from . import warteschlange as ws
        job = self.k.jobs / self._fall(fall)
        if (job / "FERTIG").exists():
            raise Meldung("msg.case_recipe.run_finished_unchanged",
                          "Abgeschlossener Lauf bleibt unverändert; für eine neue Rechnung eine Kopie verwenden")
        if (ressourcen_override and (ws.status(job) or {}).get("zustand") == ws.WARTEND
                and fall not in self.aktive_laeufe()):
            ws.override_wartend(self.k, fall)
            return self.lauf_status(fall)
        if not (job / f"{fall}_fall.json").exists():
            raise Meldung("msg.run.case_not_built", f"Fall {fall!r} nicht gebaut", case_id=fall)
        if self.lauf_status(fall)["zustand"] in ("laeuft", "wartet", "fertig") or fall in self.aktive_laeufe():
            raise Meldung("msg.run.case_running_or_done",
                          f"Fall {fall!r} läuft bereits oder ist fertig", case_id=fall)
        from . import palmteile
        verworfen = bool(palmteile.sicherungen(job, fall))
        self.sicherung_pruefen(fall, sicherung_verwerfen)
        fj = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        from .batch import lauf_befehle, fall_konfig
        k = fall_konfig(self.k, fall, job, fj.get("fallrezept"))
        self.palmrun_pruefen(k)
        from klimacheck_core import palm_stufe     # CPU kann die PALM-Stufe (creu 25.12.2026); fall.json beim Lauf
        palm_stufe.vor_start(job, fall, k.palm_arbeit, k.palmrun_optionen, fortsetzen=False, schreiben=False)
        self.palm_quelltext_nachtragen(fall, k)
        ws.einreihen(self.k, fall, ressourcen_override=ressourcen_override,
                     sicherung_verwerfen=verworfen and sicherung_verwerfen)
        innen = lauf_befehle(fall, job, k.palm_arbeit, k.palmrun_optionen, k.pmeteo_venv,
                             fj.get("pmeteo_noetig", True), palmrun=k.palmrun,
                             verwerfen=verworfen and sicherung_verwerfen)
        self.protokolliere("lauf_eingereiht", standort=fj.get("standort_id"), fall=fall,
                           befehle=list(innen),       # nur Befehle, kein Text (Sprachmodul)
                           **({"sicherung_verworfen": True} if verworfen else {}))
        return self.lauf_status(fall)

    def _ende_protokollieren(self, job: Path, fall: str, aktion: str) -> None:
        marke = job / ".protokolliert"
        if marke.exists():
            return
        try:
            marke.write_text(aktion)
        except OSError:
            return
        log = job / "palmrun.log"
        ende = log.read_text(errors="replace").splitlines()[-3:] if log.exists() else []
        self.protokolliere(aktion, fall=fall, log_ende=ende)

    def _teilausgabe(self, job: Path, fall: str) -> bool:
        """Abgebrochener Lauf mit lesbarer Ausgabe: gerettete NetCDF (ausgabe_retten.sh) oder PLOT2D_XY im tmp."""
        if list((job / "OUTPUT").glob(f"{fall}_xy*.nc")):
            return True
        return any((d / "PLOT2D_XY_000000").exists() for d in (self.k.palm_arbeit / "tmp").glob(f"{fall}.*"))

    def lauf_status(self, fall: str) -> dict:
        job = self.k.jobs / self._fall(fall)
        if self.k.rolle == "web":
            from .rechenknoten import Laufauftraege
            status = Laufauftraege(self.k).status(job)
            if status is not None:
                return status
            if (job / "FERTIG").is_file():
                return {"zustand": "fertig"}
            if (job / "ABGEBROCHEN").is_file():
                return {"zustand": "abgebrochen", "ausgabe": any((job / "OUTPUT").glob(f"{fall}_xy*.nc"))}
            if (job / "BATCH").is_file() and not (job / f"{fall}_fall.json").exists():
                return {"zustand": "geplant", "batch": (job / "BATCH").read_text().strip()}
            if any((job / "OUTPUT").glob(f"{fall}_xy*.nc")):
                return {"zustand": "ausgabe_vorhanden"}
            return {"zustand": "gebaut" if (job / f"{fall}_fall.json").is_file() else "unbekannt"}
        from . import warteschlange as ws
        st = ws.status(job)
        if st is not None:                               # Läufe über die Warteschlange (status.json)
            z = st["zustand"]
            if z == ws.WARTEND:
                # vor: Einträge vor diesem Lauf in der Reihenfolge der Warteschlange (Schritt 4, für die Stufe Einfach)
                vor = [e["fall"] for e in ws.eintraege(self.k)]
                return {"zustand": "wartet", "reasons": st.get("reasons") or [], "message": st.get("message"),
                        "pausiert": st.get("pausiert", False), "vor": vor.index(fall) if fall in vor else None}
            if z in ws.AKTIV and ws.lebt(st):
                log = job / ("fall_bauen.log" if z == "building" else "palmrun.log")
                if not log.exists():
                    log = job / "pmeteo.log"
                fortschritt = self._fortschritt(fall) if z == "running" else None
                if st.get("angehalten") and fortschritt:
                    fortschritt["rest_h"] = None                 # keine Restzeit, solange der Lauf schläft
                return {"zustand": "laeuft", "schritt": st.get("schritt"), "angehalten": st.get("angehalten"),
                        "sichern_angefordert": st.get("sichern_angefordert"), "sicherung": st.get("sicherung"),
                        "teile": st.get("teile") is True,
                        "log": log.read_text(errors="replace").splitlines()[-5:] if log.exists() else [],
                        "fortschritt": fortschritt}
            if z == "done":
                self._ende_protokollieren(job, fall, "lauf_fertig")
                return {"zustand": "fertig"}
            from . import palmteile
            sicherung = st.get("sicherung") if palmteile.sicherungen(job, fall) else None
            if z == "saved":
                return {"zustand": "gesichert", "sicherung": sicherung, "message": st.get("message")}
            self._ende_protokollieren(job, fall, "lauf_abgebrochen")   # failed, cancelled, Prozess ohne Abschluss
            meldung = st.get("message") or {"code": "msg.run.process_ended_unfinished", "params": {"log_file": "lauf.log"}}
            return {"zustand": "abgebrochen", "log": [], "message": meldung, "ausgabe": self._teilausgabe(job, fall),
                    "sicherung": sicherung}
        if wartedatei(job).exists() and (job / "starten.pid").exists():
            try:
                pid = int((job / "starten.pid").read_text())
                from klimacheck_core.ressourcen import prozesskennung
                if prozesskennung(pid) is not None:
                    return {"zustand": "wartet", **wartestatus(job)}
            except (OSError, ValueError):
                pass
        if (job / "FERTIG").exists():
            self._ende_protokollieren(job, fall, "lauf_fertig")
            return {"zustand": "fertig"}
        if (job / "ABGEBROCHEN").exists():
            self._ende_protokollieren(job, fall, "lauf_abgebrochen")
            meldung = laufabbruchmeldung(job, fall)
            if meldung is not None:
                return {"zustand": "abgebrochen", "log": [], "message": meldung.objekt(),
                        "ausgabe": self._teilausgabe(job, fall)}
            log = job / "palmrun.log"
            if not log.exists():
                log = job / ("pmeteo.log" if (job / "pmeteo.log").exists() else "fall_bauen.log")
            return {"zustand": "abgebrochen", "log": log.read_text(errors="replace").splitlines()[-5:]
                    if log.exists() else [], "ausgabe": self._teilausgabe(job, fall)}
        if (job / "BATCH").exists() and not (job / f"{fall}_fall.json").exists() and not (job / "starten.pid").exists():
            return {"zustand": "geplant", "batch": (job / "BATCH").read_text().strip()}
        p = self._prozesse.get(fall)
        if p is not None and p.poll() is None:
            zustand = "laeuft"
        elif (job / "starten.pid").exists():
            pid = int((job / "starten.pid").read_text())
            zustand = "laeuft" if Path(f"/proc/{pid}").exists() else "abgebrochen"
            if zustand == "abgebrochen":
                self._ende_protokollieren(job, fall, "lauf_abgebrochen")
        elif list((job / "OUTPUT").glob(f"{fall}_xy*.nc")):
            return {"zustand": "ausgabe_vorhanden"}
        else:
            return {"zustand": "gebaut" if (job / f"{fall}_fall.json").exists() else "unbekannt"}
        log = job / "palmrun.log"
        if not log.exists():
            log = job / "pmeteo.log"
        ende = log.read_text(errors="replace").splitlines()[-5:] if log.exists() else []
        aus = {"zustand": zustand, "log": ende, "fortschritt": self._fortschritt(fall) if zustand == "laeuft" else None}
        if zustand == "abgebrochen":
            aus["ausgabe"] = self._teilausgabe(job, fall)
        return aus
