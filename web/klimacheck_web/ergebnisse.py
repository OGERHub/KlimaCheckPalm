"""PALM-Ausgabe eines Falls im Kern (Hof) lesen, für die Kartenanzeige (braucht netCDF4).

Größen und Herkunft, wie in validation/palm/les_tag/vergleich_auswerten.py:

  theta, wind   Datei <fall>_av_xy*.nc (Mittel über averaging_interval), Höhe zu ≈ 1,5 m;
                im av-Datensatz heißen die Variablen theta_xy, u_xy, v_xy.
                theta ist die potentielle Temperatur, Anzeige in °C (Θ − 273,15).
  bio_mrt, bio_utci, bio_perct
                Datei <fall>_xy*.nc, Momentanwerte der BIO-Ausgabe.
  bio_mrt_av, bio_utci_av
                Datei <fall>_av_xy*.nc, aus gemittelten Eingängen berechnet.

Ausgabe in Kartenorientierung (Zeile 0 = Norden), nur Kernzellen; Puffer sind ausgeblendet.
Oberflächenmodus: keine gemittelte Datei und keine BIO-Größen (im PALM-Vorlauf nicht berechnet);
theta und wind kommen dann als Momentanwerte aus der xy-Datei. T_mrt (bio_mrt) kommt dann aus
der 3D-Ausgabe rtm_mrt des Strahlungsmodells (Datei <fall>_3d*.nc): eine MRT-Ebene je Säule,
außerhalb der MRT-Boxen schreibt PALM 0; je Säule wird das Maximum über die Höhe genommen.
UTCI (utci, utci_av) rechnet KlimaCheck selbst (klimacheck_core.komfort), in beiden Modi; die
PALM-BIO-Werte (bio_utci*) bleiben als Vergleich (Windbetrag dort als Summe der Komponentenbeträge,
externe Prüfung E1). LES: Eingänge in 1,5 m aus derselben Datei. Oberflächenmodus:
Luft Θ und q in der untersten xy-Höhe (die im Vorlauf vorgegebene Luft, im Hof praktisch
homogen; mit Gelände liegen die festen xy-Ebenen in höheren Zellen im Boden, dort gilt der
Median der gültigen Zellen), T_mrt aus rtm_mrt, Wind = 10-m-Wind des Meteo-Profils (fest, ohne
Turbulenz; so zeigt ihn auch die Karte „Wind“). LES: Luft und Wind 1,5 m über Grund aus der geländefolgenden Maskenausgabe
(<fall>_masked*.nc, PALM mask_k_over_surface, ab 14.11.2026), sonst aus den xy-Schnitten (ältere
Läufe; über höherem Gelände dort ohne Wert). Lufttemperatur 2 m: PALM ta_2m* (Größe ta2m).
Laufende Fälle (noch keine NetCDF-Ausgabe): Vorschau aus den Binärdateien PLOT2D_XY_* im
temporären Laufordner (vorschau.py), alle bis dahin vollständigen Ausgabezeiten, nur xy-Schnitte
(über höherem Gelände ohne Wert, keine Maske, keine 2-m-Diagnosen außer ta_2m* als xy-Größe).
Im Oberflächenmodus kommen räumliche Unterschiede fast nur aus T_mrt. Der UTCI ist ein
bedingter Modellwert bei vorgegebener Luft und vorgegebenem Wind; die Übereinstimmung mit einer realen
Messsituation ist gesondert nachzuweisen, auch für Differenzen zwischen Szenarien.
"""
from __future__ import annotations

import threading
from contextlib import ExitStack, contextmanager
from pathlib import Path

import numpy as np
from klimacheck_core.meldungen import Meldung

from . import sprachmodul

# netCDF-C und HDF5 sind nicht für gleichzeitige Zugriffe aus mehreren Threads gebaut. FastAPI führt die
# Ergebnis-Anfragen in einem Thread-Pool aus, und „Simulationen vergleichen“ schickt viele davon zugleich;
# am 15.11.2026 brach der Server dabei ohne Traceback ab. Alle Zugriffe auf NetCDF-Dateien laufen deshalb
# nacheinander (RLock: verschachtelte Zugriffe im selben Thread sind erlaubt).
_NC_SPERRE = threading.RLock()


def ausgabezyklen(pfad) -> list[Path]:
    """Alle Zyklen einer PALM-Ausgabedatei (<name>.000.nc, .001.nc …), älteste zuerst.

    Ein LES-Lauf in Teilen (palmteile, Sicherungspunkte) schreibt je Teil einen neuen Zyklus mit den folgenden
    Ausgabezeiten; zusammen ergeben sie die ganze Zeitachse."""
    import glob
    import re
    p = Path(pfad)
    m = re.fullmatch(r"(.+)\.(\d{3})\.nc", p.name)
    if not m:
        return [p]
    teile = sorted(p.parent.glob(f"{glob.escape(m.group(1))}.[0-9][0-9][0-9].nc"))
    return teile or [p]


class _ZeitDimension:
    def __init__(self, quelle, laenge):
        self._quelle, self._laenge = quelle, laenge

    def __len__(self):
        return self._laenge

    def __getattr__(self, name):
        return getattr(self._quelle, name)


class _ZyklusVariable:
    """Lesende Sicht: nur angeforderte Zeitschritte laden, Raumachsen über Koordinaten zuordnen."""

    def __init__(self, zyklen, name):
        self._zyklen, self._name = zyklen, name
        self._vorlage = zyklen._bezug.variables[name]
        self.dimensions = self._vorlage.dimensions
        self.ndim = len(self.dimensions)
        self._zeitachse = self.dimensions.index("time")
        self.shape = tuple(len(zyklen._zeiten) if d == "time" else n
                           for d, n in zip(self.dimensions, self._vorlage.shape))

    def __len__(self):
        return self.shape[0]

    def __getattr__(self, name):
        return getattr(self._vorlage, name)

    def __getitem__(self, index):
        index = index if isinstance(index, tuple) else (index,)
        if any(i is Ellipsis for i in index):
            pos = next(i for i, wert in enumerate(index) if wert is Ellipsis)
            index = index[:pos] + (slice(None),) * (self.ndim - len(index) + 1) + index[pos + 1:]
        index += (slice(None),) * (self.ndim - len(index))
        if len(index) != self.ndim:
            raise IndexError("Zu viele Indizes für die Ausgabevariable")
        zeitwahl = np.arange(len(self._zyklen._zeiten))[index[self._zeitachse]]
        einzeln = np.ndim(zeitwahl) == 0
        aus = []
        for zeit in np.atleast_1d(zeitwahl):
            zyklus, rohzeit = self._zyklen._zeiten[int(zeit)]
            quelle = self._zyklen._dateien[zyklus]
            var = quelle.variables[self._name]
            lesen, fehlend = [], []
            for dim, wahl in zip(self.dimensions, index):
                if dim == "time":
                    lesen.append(rohzeit)
                else:
                    zuordnung = self._zyklen._zuordnung(zyklus, dim)
                    gewaehlte = zuordnung[wahl]
                    lesen.append(np.maximum(gewaehlte, 0))
                    fehlend.append(gewaehlte < 0)
            feld = np.ma.asarray(var[tuple(lesen)])
            # Koordinaten außerhalb eines schon zugeschnittenen Zyklus sind keine Mess-/Modellwerte.
            restachse = 0
            for maske in fehlend:
                if np.ndim(maske) == 0:
                    if maske:
                        feld = np.ma.masked_all(feld.shape, dtype=feld.dtype)
                else:
                    if np.any(maske):
                        form = [1] * feld.ndim
                        form[restachse] = len(maske)
                        feld = np.ma.array(feld, mask=np.ma.getmaskarray(feld) | np.asarray(maske).reshape(form))
                    restachse += 1
            aus.append(feld)
        if einzeln:
            return aus[0]
        achse = sum(np.ndim(np.arange(n)[wahl]) != 0
                    for n, wahl in zip(self.shape[:self._zeitachse], index[:self._zeitachse]))
        if aus:
            return np.ma.stack(aus, axis=achse)
        form = tuple(np.asarray(np.arange(n)[wahl]).size for n, wahl in zip(self.shape, index)
                     if np.ndim(np.arange(n)[wahl]) != 0)
        return np.ma.masked_all(form, dtype=self._vorlage.dtype)


class _Zyklen:
    """Formatunabhängiger PALM-Zyklusleser mit dem Gitter der angeforderten Datei als Bezug."""

    def __init__(self, dateien, bezug):
        from klimacheck_core.zuschnitt import _gueltige_zeitindizes

        self._dateien, self._bezug = dateien, bezug
        self._zeiten = [(zyklus, zeit) for zyklus, nc in enumerate(dateien)
                        for zeit in _gueltige_zeitindizes(nc)]
        self._zuordnungen = {}
        self.dimensions = dict(bezug.dimensions)
        self.dimensions["time"] = _ZeitDimension(bezug.dimensions["time"], len(self._zeiten))
        self.variables = {name: _ZyklusVariable(self, name) if "time" in v.dimensions else v
                          for name, v in bezug.variables.items()}

    def _zuordnung(self, zyklus, dim):
        schluessel = (zyklus, dim)
        if schluessel not in self._zuordnungen:
            nc = self._dateien[zyklus]
            quelle, ziel = nc.variables.get(dim), self._bezug.variables.get(dim)
            if quelle is not None and ziel is not None and quelle.dimensions == ziel.dimensions == (dim,):
                fundstellen = {wert: i for i, wert in enumerate(quelle[:].tolist())}
                indizes = [fundstellen.get(wert, -1) for wert in ziel[:].tolist()]
            elif len(nc.dimensions[dim]) == len(self._bezug.dimensions[dim]):
                indizes = np.arange(len(nc.dimensions[dim]))
            else:
                raise ValueError(f"Ausgabeachse {dim}: unterschiedliche Längen ohne Koordinaten")
            self._zuordnungen[schluessel] = np.asarray(indizes, dtype=int)
        return self._zuordnungen[schluessel]

    def __getattr__(self, name):
        return getattr(self._bezug, name)

    def __getitem__(self, name):
        return self.variables[name]


@contextmanager
def Dataset(pfad, *a, **k):
    """netCDF4.Dataset unter der Sperre _NC_SPERRE; Nutzung wie netCDF4.Dataset in einem with-Block.

    Lesend über alle Zyklen einer PALM-Ausgabe (ausgabezyklen), unabhängig vom NetCDF-Format.
    Ungeschriebene Zeitslots werden wie beim Zuschnitt ausgelassen. Gitter, zeitunabhängige Variablen
    und Attribute stammen aus der angeforderten Datei, passend zu _kern. Andere Zyklen werden über ihre
    gespeicherten Koordinaten zugeordnet; weggeschnittene Zellen bleiben maskiert. Die Dateien bleiben unverändert."""
    from netCDF4 import Dataset as _Dataset
    with _NC_SPERRE:
        teile = ausgabezyklen(pfad) if a in ((), ("r",)) and not k else [pfad]   # nur lesend zusammensetzen
        if len(teile) > 1:
            with ExitStack() as offen:
                dateien = [offen.enter_context(_Dataset(t, "r")) for t in teile]
                yield _Zyklen(dateien, dateien[teile.index(Path(pfad))])
            return
        with _Dataset(pfad, *a, **k) as nc:
            yield nc

GROESSEN = {
    "ta2m": ("av", "ta_2m*_xy", "°C"),   # PALM: Θ mit Druck der Höhe, 2 m über Grund
    "theta": ("av", "theta_xy", "°C"),
    "wind": ("av", None, "m/s"),
    "bio_mrt": ("xy", "bio_mrt*_xy", "°C"),
    "utci": ("xy", None, "°C"),          # KlimaCheck-Weg (komfort.py), LES und Oberfläche
    "utci_av": ("av", None, "°C"),
    "bio_utci": ("xy", "bio_utci*_xy", "°C"),
    "bio_perct": ("xy", "bio_perct*_xy", "°C"),   # PT, nicht PET (Fröhlich und Matzarakis 2020)
    "bio_mrt_av": ("av", "bio_mrt*_xy", "°C"),
    "bio_utci_av": ("av", "bio_utci*_xy", "°C"),
    "tsurf": ("xy", "tsurf*_xy", "°C"),
    # Energiebilanz der Oberfläche (W/m², flux_output_mode 'dynamic' mit LSM/USM: check_parameters.f90 Z. 1292–1306);
    # Vorzeichen wie PALM sie ausgibt; ghf* nur auf LSM-Flächen (check_parameters.f90 Z. 2091)
    "rad_net": ("xy", "rad_net*_xy", "W/m²"),
    "shf": ("xy", "shf*_xy", "W/m²"),
    "qsws": ("xy", "qsws*_xy", "W/m²"),
    "ghf": ("xy", "ghf*_xy", "W/m²"),
    # Direkte Sonne auf Boden und Dächer aus dem PALM-Strahlungsmodell (3D-Ausgabe rtm_rad_inswdir_up,
    # radiation_model_mod.f90 Z. 9155, 19350): je Säule genau eine gültige Oberflächenzelle, sonst Füllwert.
    "sw_dir": ("3d", "rtm_rad_inswdir_up", "W/m²"),
    "direct_sun": ("3d", "rtm_rad_inswdir_up", "%"),
    "sun_hours": ("3d", "rtm_rad_inswdir_up", "h"),
}


MUSTER = {"xy": "{f}_xy*.nc", "av": "{f}_av_xy*.nc", "3d": "{f}_3d*.nc",
          "mask": "{f}_masked*.nc", "mask_av": "{f}_av_masked*.nc"}
MASKE_EBENE = 2          # mask_k_over_surface(1,:) = 1, 2 (fall_bauen.py): 2. Ebene über Gelände = 1,5 m bei dz 1 m


def _datei(job: Path, fall: str, art: str) -> Path | None:
    muster = MUSTER[art].format(f=fall)
    d = sorted((job / "OUTPUT").glob(muster))
    return d[-1] if d else None


def _kern(job: Path, fall: str, d: Path | None) -> np.ndarray:
    """Kernmaske passend zum waagerechten Gitter der gelesenen Datei d (ADR 0006, Schritt 4).

    Zugeschnittene Läufe: Ausschnitt der vollen <fall>_kern.npy laut Manifest <fall>_ausgabe.json
    (zuschnitt.kernmaske_fuer_datei); ungeschnittene Läufe, Dateien ohne Manifesteintrag oder d None:
    volle <fall>_kern.npy. raumbezug() und _vorschau_feld() nutzen weiter die volle Maske."""
    if d is None:
        return np.load(job / f"{fall}_kern.npy")
    from klimacheck_core import zuschnitt
    return zuschnitt.kernmaske_fuer_datei(job, fall, Path(d))


def _inswdir_bezug(job: Path, fall: str, d: Path) -> list[float] | None:
    """Gebietsmaximum von rtm_rad_inswdir_up je Ausgabezeit aus dem Manifest, über alle Zyklen von d.

    Der Zuschnitt schneidet die unverschatteten Puffer- und Dachflächen weg, die bisher den Bezug für
    direct_sun lieferten; er sichert das Maximum der vollen Domain vorher je Zyklusdatei. Fehlt ein
    Eintrag für einen noch ungeschnittenen Zyklus, wird dessen Maximum direkt gelesen. Ohne Manifest
    None: dann gilt wie bisher das Maximum der Datei."""
    from klimacheck_core import zuschnitt
    m = zuschnitt.manifest_laden(job, fall)
    if not m:
        return None
    werte: list[float] = []
    for teil in ausgabezyklen(d):
        w = ((m.get("dateien") or {}).get(f"OUTPUT/{teil.name}") or {}).get("rtm_rad_inswdir_up_max_w_m2")
        if w is None:
            from netCDF4 import Dataset as _Dataset
            with _NC_SPERRE, _Dataset(teil, "r") as nc:
                w = zuschnitt._inswdir_max(nc, zuschnitt._gueltige_zeitindizes(nc))
            if w is None:
                return None
        werte.extend(float(x) for x in w)
    return werte


def _art(job: Path, fall: str, groesse: str) -> str:
    art = GROESSEN[groesse][0]
    if art == "av" and groesse in ("theta", "wind", "ta2m") and _datei(job, fall, "av") is None:
        return "xy"                                      # Oberflächenmodus: nur Momentanwerte
    if groesse == "utci" and _rechenart(job, fall) != "rans" and _datei(job, fall, "3d") is not None:
        d = _datei(job, fall, "xy")
        if d is not None and not _hat(d, "bio_mrt*_xy") and _hat(d, "theta_xy"):
            return "ofl"                                 # Oberflächenmodus: Luft und Wind vorgegeben
    if groesse == "bio_mrt" and _datei(job, fall, "3d") is not None:
        d = _datei(job, fall, "xy")
        if d is None or not _hat(d, "bio_mrt*_xy"):
            return "3d"                                  # Oberflächenmodus: T_mrt aus rtm_mrt
    return art


# Annahme für ältere Oberflächenfälle ohne 10-m-Wind in den Fallangaben: Vorgabewind des Idealtags (2 m/s,
# klimacheck_core.antrieb, Feld wind_10m). Neue Fallrezepte schreiben den Wind in die Fallangaben.
OFL_WIND_ANNAHME_MS = 2.0


def bodendruck(job: Path, fall: str) -> float | None:
    """Bodendruck des Falls in Pa (Fallangaben druck.p_boden_pa, DECISIONS 21.12., S0-2/S0-3).

    Fälle vor S0 haben keinen: dann None, und die Nachberechnung bleibt wie bisher Θ − 0,0098·z (S0-7)."""
    import json
    f = job / f"{fall}_fall.json"
    if f.is_file():
        p = (json.loads(f.read_text(encoding="utf-8")).get("druck") or {}).get("p_boden_pa")
        if isinstance(p, (int, float)) and p > 0:
            return float(p)
    return None


def _ofl_wind(job: Path, fall: str) -> float | None:
    """Oberflächenmodus: fester 10-m-Wind des Meteo-Profils, sonst None.

    Im Vorlauf rechnet PALM keine Strömung (time_integration_spinup.f90: u, v nur in der ersten Schicht über
    den Oberflächen auf u_init, mindestens 0,1 m/s, danach zurückgesetzt). u_xy, v_xy sind dort Startwerte,
    und die feste xy-Ebene liegt über höherem Gelände im Boden (Füllwerte). Gezeigt wird deshalb der Wind,
    mit dem KlimaCheck auch die UTCI des Oberflächenmodus rechnet."""
    import json
    f = job / f"{fall}_fall.json"
    if not f.exists():
        return None
    fj = json.loads(f.read_text(encoding="utf-8"))
    if fj.get("modus") != "oberflaeche":
        return None
    return float((fj.get("antrieb") or {}).get("wind_10m", OFL_WIND_ANNAHME_MS))


def _hat(d: Path, name: str) -> bool:
    with Dataset(d) as nc:
        return name in nc.variables


UTCI_EINGAENGE = {"theta_xy", "q_xy", "u_xy", "v_xy", "bio_mrt*_xy"}
# Geländefolgende 2D-Diagnosen je Säule (diagnostic_output_quantities_mod.f90): ta_2m* in °C (Z. 1536,
# 4702), qv_2m* in kg/kg, wspeed_10m* horizontal in 10 m über der Oberfläche (calc_wind_10m, Z. 4201).
# Ersatz für die festen xy-Ebenen, die über höherem Gelände im Boden liegen.
UTCI_DIAGNOSEN = {"ta_2m*_xy", "qv_2m*_xy", "wspeed_10m*_xy", "bio_mrt*_xy"}
# Höhe von ta_2m und qv_2m über dem Gelände (PALM diagnostic_output_quantities_mod.f90:182, ta_2m „2-m air
# temperature“); für den Druck der relativen Feuchte (komfort.druck_aus_t, DECISIONS 21.12., S0-3, Block A)
DIAGNOSE_HOEHE_M = 2.0


def _name(groesse: str, art: str) -> str | None:
    if groesse == "wind":
        return "u_xy"
    if groesse in ("utci", "utci_av") and art in ("xy", "av"):
        return "bio_mrt*_xy"
    if art == "ofl" or (groesse == "bio_mrt" and art == "3d"):
        return "rtm_mrt"
    return GROESSEN[groesse][1]


# --- Vorschau laufender Fälle (PLOT2D_XY, ohne netCDF4) ---------------------------------------------
VORSCHAU = {   # Größe: (av, PALM-Name, Umrechnung K -> °C)
    "tsurf": (0, "tsurf*_xy", True), "bio_mrt": (0, "bio_mrt*_xy", False), "bio_utci": (0, "bio_utci*_xy", False),
    "bio_perct": (0, "bio_perct*_xy", False), "bio_mrt_av": (1, "bio_mrt*_xy", False),
    "bio_utci_av": (1, "bio_utci*_xy", False), "ta2m": (1, "ta_2m*_xy", False), "theta": (1, "theta_xy", True),
    "wind": (1, "u_xy", False), "utci": (0, "bio_mrt*_xy", False), "utci_av": (1, "bio_mrt*_xy", False),
    "rad_net": (0, "rad_net*_xy", False), "shf": (0, "shf*_xy", False), "qsws": (0, "qsws*_xy", False),
    "ghf": (0, "ghf*_xy", False),
}
BILANZ = ("rad_net", "shf", "qsws", "ghf")            # Energiebilanz: nur Erweitert einzeln, sonst im Tagesgang


# B21 (creu 28.12.2026): PALM-BIO rechnet mit fehlerhaften Eingangswerten (biometeorology_mod.f90): a) Wind als Summe
# der Komponentenbeträge |u|+|v|+|w| (Z. 1510-1512, 1524-1526), b) Lufttemperatur aus Θ ohne Druck (Z. 1499, 1517),
# c) Luft und Wind in Zelle topo + bio_cell_level (Z. 1484), Strahlungstemperatur eine Zelle höher (Z. 1415, 1440,
# Ausgabehöhe Z. 1041-1045). Nur kennzeichnen, keine Sperre.
PALM_BIO = ("bio_utci", "bio_perct", "bio_pet")


def palm_bio(groesse: str) -> bool:
    """True für PALM-BIO-Größen (bio_utci, bio_utci_av, bio_perct, bio_pet) und ihre Rohgrößen 'roh|art|name|ebene'."""
    name = groesse.split("|")[2] if groesse.startswith("roh|") and groesse.count("|") >= 2 else groesse
    return name.startswith(PALM_BIO)


def palm_bio_zusatz(sprache: str = "de") -> str:
    return " – " + sprachmodul.text("quantity.variant.palm_bio_flawed", sprache=sprache)


def hoehentext(hoehe_m, sprache: str = "de") -> str:
    """„1,5 m“; bei mehreren Höhen „1 / 3 m“."""
    werte = hoehe_m if isinstance(hoehe_m, (list, tuple)) else [hoehe_m]
    text = " / ".join(f"{h:g}" for h in werte) + " m"
    return text.replace(".", ",") if sprache == "de" else text


def groessentitel(groesse: str, sprache: str = "de", *, titel="title", zusatz=None, hoehe_m=None) -> str:
    """hoehe_m: eine Höhe oder mehrere (Quelle wechselt im Lauf), dann „1 / 3 m“."""
    text = sprachmodul.text(f"quantity.{groesse}.{titel}", sprache=sprache)
    if hoehe_m is not None:                    # B18: tatsächliche Höhe statt „1,5 m“ (gilt nur bei dz 1 m)
        text = text.replace("1,5 m" if sprache == "de" else "1.5 m", hoehentext(hoehe_m, sprache))
    beschriftung = f"{text} ({GROESSEN[groesse][2]})"
    if zusatz is not None:
        beschriftung += " – " + sprachmodul.text(zusatz, sprache=sprache)
    if palm_bio(groesse):                                  # B21
        beschriftung += palm_bio_zusatz(sprache)
    return beschriftung


def luft_hoehe_m(job: Path, fall: str, art: str, t: float | None = None) -> float | None:
    """Höhe von Θ und Wind in Karte, Tagesgang, Bericht und Export (B18, creu 28.12.2026/29.12.2026): Höhe der
    Quelle, die feld() zur Zeit t (s) tatsächlich nimmt. Gilt die Maske nach maske_zeitindex (dieselbe Regel wie
    feld), die Zellmitte der Ebene MASKE_EBENE über Grund, (MASKE_EBENE - 1/2) · dz, sonst zu der xy-Ausgabe nächst
    1,5 m. Ohne t die letzte Ausgabezeit (Vorgabe der Karte, zeit=-1). None ohne Angabe."""
    import json
    d = _datei(job, fall, art)
    if d is None:
        return None
    if t is None:
        with Dataset(d) as nc:
            zt = np.asarray(nc["time"][:], dtype=float)
        t = float(zt[-1]) if zt.size else None
    if art in ("xy", "av") and t is not None and maske_zeitindex(job, fall, art == "av", t) is not None:
        try:
            dz = float(json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8")).get("gitter", {}).get("dz", 1.0))
        except (OSError, ValueError):
            return None
        return (MASKE_EBENE - 0.5) * dz
    with Dataset(d) as nc:
        if "zu_xy" not in nc.variables:
            return None
        zu = np.asarray(nc["zu_xy"][:], dtype=float)
    return float(zu[int(np.argmin(np.abs(zu - 1.5)))]) if zu.size else None


def vorschau_ordner(fall: str) -> Path | None:
    """Temporärer Laufordner <KC_PALM_ARBEIT>/tmp/<fall>.<pid> mit PLOT2D_XY-Dateien, sonst None."""
    import sys
    kern_pfad = Path(__file__).resolve().parents[2] / "core"
    if str(kern_pfad) not in sys.path:
        sys.path.insert(0, str(kern_pfad))
    from klimacheck_core import ablage
    kand = sorted((ablage.laeufe() / "tmp").glob(f"{fall}.*"), key=lambda q: q.stat().st_mtime)
    kand = [k for k in kand if (k / "PLOT2D_XY_000000").exists()]
    return kand[-1] if kand else None


def _vorschau(job: Path, fall: str) -> dict | None:
    if _datei(job, fall, "xy") is not None or _datei(job, fall, "3d") is not None:
        return None                                      # NetCDF-Ausgabe vorhanden: Lauf ist fertig
    tmp = vorschau_ordner(fall)
    p3d = job / "INPUT" / f"{fall}_p3d"
    if tmp is None or not p3d.exists():
        return None
    from . import vorschau
    try:
        return vorschau.lesen(tmp, p3d.read_text(encoding="utf-8", errors="replace"))
    except (FileNotFoundError, IndexError):
        # PALM kann die Dateien gerade erst anlegen oder schon zusammenführen.
        return None
    except (OSError, ValueError) as e:
        if any(_datei(job, fall, art) is not None for art in ("av", "mask", "mask_av")):
            return None
        if isinstance(e, Meldung):
            raise
        raise vorschau.vorschaufehler(tmp, str(e)) from e


def _vorschau_meta(fall: str, v: dict, sprache: str) -> dict:
    aus = {"fall": fall, "groessen": {}, "zeiten": {"vorschau": v["zeiten"][0], "vorschau_av": v["zeiten"][1]},
           "art": {}, "experte": [], "vorschau": True}
    probe = {a: (v["felder"](a, -1) if v["zeiten"][a] else {}) for a in (0, 1)}
    for g, (a, name, _) in VORSCHAU.items():
        namen = {n for n, _ in probe[a]}
        noetig = {name} | ({"theta_xy", "q_xy", "u_xy", "v_xy"} if g in ("utci", "utci_av") else set()) | \
            ({"v_xy"} if g == "wind" else set())
        if g in ("utci", "utci_av") and UTCI_DIAGNOSEN <= namen:
            noetig = UTCI_DIAGNOSEN
        if v["zeiten"][a] and noetig <= namen:
            aus["groessen"][g] = groessentitel(g, sprache, zusatz="quantity_preview.xy")
            aus["art"][g] = "vorschau_av" if a else "vorschau"
    if "ta2m" in aus["groessen"]:
        aus["experte"].append("theta")
    aus["experte"] += [g for g in BILANZ if g in aus["groessen"]]
    return aus


def _vorschau_feld(job: Path, fall: str, v: dict, groesse: str, zeit: int) -> tuple[np.ndarray, float]:
    import json
    if groesse not in VORSCHAU:
        raise Meldung("msg.results.quantity_not_in_preview", f"Größe {groesse!r} gibt es in der Vorschau nicht", quantity=groesse)
    a, name, kelvin = VORSCHAU[groesse]
    t = float(v["zeiten"][a][zeit])
    f = v["felder"](a, zeit)
    dz = float(json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8")).get("gitter", {}).get("dz", 1.0))
    zu = {s: (s - 0.5) * dz for s in v["schnitte"]}            # Skalare auf zu(k), w auf zw(k) = k dz
    s15 = min(zu, key=lambda s: abs(zu[s] - 1.5)) if zu else None
    kern = np.load(job / f"{fall}_kern.npy")
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())

    def kernfeld(x):
        return x[: kern.shape[0], : kern.shape[1]][kern].reshape(ny, nx)[::-1]

    if groesse in ("utci", "utci_av") and all((n, None) in f for n in UTCI_DIAGNOSEN):
        k = _komfort()                                     # geländefolgend: ta 2 m, Wind 10 m (wie _utci_les)
        ta = kernfeld(f[("ta_2m*_xy", None)])
        return k.utci(ta, kernfeld(f[("bio_mrt*_xy", None)]), kernfeld(f[("wspeed_10m*_xy", None)]),
                      k.rh_aus_q(kernfeld(f[("qv_2m*_xy", None)]), ta,
                                 k.druck_aus_t(ta, DIAGNOSE_HOEHE_M, bodendruck(job, fall)))), t
    if groesse in ("wind", "utci", "utci_av"):
        u, vv = f[("u_xy", s15)], f[("v_xy", s15)]
        uc, vc = 0.5 * (u + np.roll(u, -1, axis=1)), 0.5 * (vv + np.roll(vv, -1, axis=0))
        hoehe = zu[s15]
        unten = [s for s in v["schnitte"] if s * dz <= hoehe]
        oben = [s for s in v["schnitte"] if s * dz >= hoehe]
        if ("w_xy", s15) in f and unten and oben:
            su, so = max(unten), min(oben)
            g = 0.0 if su == so else (hoehe - su * dz) / ((so - su) * dz)
            wc = (1 - g) * f[("w_xy", su)] + g * f[("w_xy", so)]
        else:
            wc = np.zeros_like(uc)
        ws = np.sqrt(uc ** 2 + vc ** 2 + wc ** 2)
        if groesse == "wind":
            return kernfeld(ws), t
        k = _komfort()
        ta, pz = k.lufttemperatur(kernfeld(f[("theta_xy", s15)]), hoehe, bodendruck(job, fall))   # S0-3
        return k.utci(ta, kernfeld(f[(name, None)]), k.wind_auf_10m(kernfeld(ws), hoehe),
                      k.rh_aus_q(kernfeld(f[("q_xy", s15)]), ta, pz)), t
    feldwert = f[(name, None if "*" in name else s15)]
    return kernfeld(feldwert - 273.15 if kelvin else feldwert), t


def entsprechung(m: dict, groesse: str) -> str | None:
    """Größe eines Vergleichsfalls (meta m), die zu `groesse` passt: dieselbe, sonst ohne Mittelung (der
    Oberflächenmodus hat keine Zeitmittel, etwa utci_av -> utci); None, wenn es keine gibt."""
    if groesse in m["groessen"]:
        return groesse
    if groesse.endswith("_av") and groesse[:-3] in m["groessen"]:
        return groesse[:-3]
    return None


def _titel(job: Path, fall: str, g: str, art: str, ofl, sprache: str, t: float | None = None,
           hoehe_m=None) -> str:
    """Titel einer Größe wie in meta(); Θ und Wind mit der Höhe der zur Zeit t verwendeten Quelle (B18)."""
    standardart = GROESSEN[g][0]
    titel = "title"
    zusatz = {"3d": "radiation_model_spinup", "ofl": "surface_mode_prescribed_air"}.get(
        art, "instantaneous" if art != standardart else None)
    if art == "3d" and not ofl:
        zusatz = "instantaneous"
    if g == "sun_hours":
        zusatz = "run_sum_wmo"
    if g in ("utci", "utci_av") and art in ("xy", "av"):
        zusatz = "recomputed_from_les"
    if g == "wind" and art == "xy" and _ofl_wind(job, fall) is not None:
        titel, zusatz = "title_prescribed", "prescribed_10m_wind"
    if g == "theta" and art == "xy" and ofl:               # Oberflächenmodus: nur unterste Höhe ist Luftvorgabe
        titel, zusatz = "title_lowest_level", "prescribed_air"
    if g == "wind" and art == "av" and zusatz is None:      # B17: Zeitmittel = Betrag des mittleren Vektors
        zusatz = "wind_mean_vector"
    # B18: tatsächliche Höhe; der Oberflächenmodus behält seine eigenen Titel
    hoehe = (hoehe_m or luft_hoehe_m(job, fall, art, t)) if g in ("theta", "wind") and titel == "title" else None
    return groessentitel(g, sprache, titel=titel, zusatz=f"quantity.variant.{zusatz}" if zusatz else None,
                         hoehe_m=hoehe)


def feldtitel(job: Path, fall: str, groesse: str, t: float, *, sprache: str = "de") -> str | None:
    """Titel von Θ und Wind zur gewählten Zeit t (s) mit der Höhe der dann verwendeten Quelle (B18); sonst None,
    dann gilt der Titel aus meta()."""
    if groesse not in ("theta", "wind") or _vorschau(job, fall) is not None:
        return None
    art = _art(job, fall, groesse)
    if art not in ("xy", "av"):
        return None
    return _titel(job, fall, groesse, art, _oberflaeche(job, fall), sprache, t)


def feldhoehe_m(job: Path, fall: str, groesse: str, t: float) -> float | None:
    """Höhe (m), die der Titel von Θ und Wind zur Zeit t nennt; None für andere Größen und für die eigenen Titel des
    Oberflächenmodus."""
    if groesse not in ("theta", "wind") or _vorschau(job, fall) is not None:
        return None
    art = _art(job, fall, groesse)
    if art not in ("xy", "av"):
        return None
    if art == "xy" and (_ofl_wind(job, fall) is not None if groesse == "wind" else _oberflaeche(job, fall)):
        return None
    return luft_hoehe_m(job, fall, art, t)


def lauftitel(job: Path, fall: str, groesse: str, zeiten, *, sprache: str = "de") -> str | None:
    """Ein Titel für mehrere Zeiten (Bericht, QGIS-Export): alle vorkommenden Höhen, „Θ 1 / 3 m“ (creu 29.12.2026);
    None wie bei feldtitel, dann gilt der Titel aus meta()."""
    zeiten = list(zeiten)
    if not zeiten or feldtitel(job, fall, groesse, zeiten[0]) is None:
        return None
    hoehen = sorted({h for t in zeiten if (h := feldhoehe_m(job, fall, groesse, t)) is not None})
    return _titel(job, fall, groesse, _art(job, fall, groesse), _oberflaeche(job, fall), sprache, zeiten[0], hoehen or None)


def meta(job: Path, fall: str, *, sprache: str = "de") -> dict:
    v = _vorschau(job, fall)
    if v is not None:
        return _vorschau_meta(fall, v, sprache)
    aus = {"fall": fall, "groessen": {}, "zeiten": {}, "art": {}}
    vorhanden = {}
    for art in ("xy", "av", "3d", "mask", "mask_av"):
        d = _datei(job, fall, art)
        if d is None:
            continue
        with Dataset(d) as nc:
            aus["zeiten"][art] = [float(t) for t in nc["time"][:]]
            vorhanden[art] = set(nc.variables)
    ofl = _oberflaeche(job, fall)
    for g, (standardart, _, _) in GROESSEN.items():
        if g == "ta2m" and ofl:
            continue                                     # Anfangsprofil, siehe OFL_ANFANGSWERT
        art = _art(job, fall, g)
        name = _name(g, art)
        da = vorhanden.get("3d" if art == "ofl" else art, set())
        if g in ("utci", "utci_av") and art in ("xy", "av") and not (UTCI_EINGAENGE <= da or UTCI_DIAGNOSEN <= da):
            continue                                     # ältere Läufe ohne q bzw. ohne gemittelte Eingänge
        if name in da:
            aus["groessen"][g] = _titel(job, fall, g, art, ofl, sprache)
            aus["art"][g] = art
    if "ofl" in aus["art"].values():
        aus["zeiten"]["ofl"] = aus["zeiten"].get("3d", [])
    aus["tiefe"] = "t_soil" in vorhanden.get("3d", set())      # Bodentemperatur nach Tiefe (ab 0.9.7)
    aus["palm_schatten"] = "rtm_rad_inswdir_up" in vorhanden.get("3d", set())
    # Erweitert: alle ausgegebenen Felder roh (PALM-Name, Einheit, Datei, Ebene); normal nur die Größen oben,
    # Θ nur noch erweitert, wenn es die Lufttemperatur 2 m gibt
    aus["experte"] = (["theta"] if "ta2m" in aus["groessen"] else []) + [g for g in BILANZ if g in aus["groessen"]]
    for art in ROH_ARTEN:
        for name, text in _rohliste(job, fall, art, sprache):
            aus["groessen"][name] = text
            aus["art"][name] = art
            aus["experte"].append(name)
    return aus


# Bezeichnung der Rohausgabe nach Datei: Momentanwert zum Ausgabezeitpunkt oder Mittel über das Ausgabeintervall
# (averaging_interval = 1800 s in fall_bauen.py); xy = waagerechte Ebene auf fester Höhe, mask = geländefolgend
ROH_ARTEN = ("xy", "av", "mask", "mask_av")
ROH_MITTEL = ("av", "mask_av")


# Im Oberflächenmodus nicht fortgeschriebene 2-m/10-m-Diagnosen (PALM 25.10.1): Der Vorlauf rechnet keine
# Strömung und setzt Θ nur in der ersten Gitterschicht über den Oberflächen (time_integration_spinup.f90,
# Z. 280–310). calc_2m_temperature, calc_2m_mixing_ratio und calc_wind_10m (diagnostic_output_quantities_mod.f90)
# interpolieren bei z_mo < 2 m bzw. < 10 m zwischen höheren Gitterebenen, die im Vorlauf auf dem Anfangsprofil
# bleiben. Geprüft an kc_opendata_steinmuehle_dc_alle_ofl_3: theta_2m* überall 29,00 °C (= pt_surface 302,15 K)
# zu jeder Zeit, die vorgegebene Luft in 0,5 m dagegen 26,6–35,7 °C.
OFL_ANFANGSWERT = ("theta_2m*", "ta_2m*", "qv_2m*", "wspeed_10m*")


def _rechenart(job: Path, fall: str) -> str | None:
    import json
    f = job / f"{fall}_fall.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("modus")
    except (OSError, ValueError):
        return None


def _oberflaeche(job: Path, fall: str) -> bool:
    return _rechenart(job, fall) == "oberflaeche"


def _rohliste(job: Path, fall: str, art: str, sprache: str) -> list[tuple[str, str]]:
    """Alle Felder (Zeit, Ebene, y, x) einer Ausgabedatei als Expertengrößen 'roh|art|name|ebene'."""
    d = _datei(job, fall, art)
    if d is None:
        return []
    aus = []
    ofl = _oberflaeche(job, fall)
    zeitart = sprachmodul.text("quantity_raw.mean_output_interval" if art in ROH_MITTEL else "quantity.variant.instantaneous",
                              sprache=sprache)
    with Dataset(d) as nc:
        for name, v in nc.variables.items():
            if len(v.dimensions) != 4 or v.dimensions[0] != "time":
                continue
            ez = v.dimensions[1]
            hoehen = np.asarray(nc[ez][:], dtype=float) if ez in nc.variables else np.arange(v.shape[1])
            einheit = getattr(v, "units", "")
            for k, h in enumerate(hoehen):
                if "*" in name:
                    lage = sprachmodul.text("quantity_raw.surface", sprache=sprache)  # PALM-Größen mit * sind 2D je Säule
                elif art.startswith("mask"):
                    lage = sprachmodul.text("quantity_raw.terrain_following", {"level": int(h)}, sprache)
                else:
                    lage = sprachmodul.text("quantity_raw.level", {"height": f"{h:g}"}, sprache)
                label = f"{name} ({einheit}), {lage} – {zeitart}"
                if palm_bio(name):                         # B21: auch Rohgrößen von PALM-BIO
                    label += palm_bio_zusatz(sprache)
                if ofl and name.replace("_xy", "").replace("_av", "") in OFL_ANFANGSWERT:
                    label += " – " + sprachmodul.text("quantity_raw.initial_profile", sprache=sprache)
                aus.append((f"roh|{art}|{name}|{k}", label))
                if "*" in name:
                    break
    return aus


def _roh(job: Path, fall: str, groesse: str, zeit: int) -> tuple[np.ndarray, float]:
    """Expertengröße roh, ohne Umrechnung, nur Kern; u/v auf ihrem versetzten Gitter wie ausgegeben."""
    _, art, name, k = groesse.split("|")
    if art not in ROH_ARTEN:
        raise Meldung("msg.common.value_not_allowed", f"Ausgabeart {art!r} unbekannt", field="output_kind", value=art, allowed=list(MUSTER))
    d = _datei(job, fall, art)
    if d is None:
        raise Meldung("msg.results.no_output_kind", f"Keine {art}-Ausgabe für {fall}", case_id=fall, output_kind=art)
    kern = _kern(job, fall, d)
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    with Dataset(d) as nc:
        if name not in nc.variables:
            raise Meldung("msg.results.output_variable_missing", f"{name} fehlt in {d.name}", variable=name, output_kind=art)
        t = float(nc["time"][zeit])
        a = np.ma.filled(nc[name][zeit], np.nan).astype(float)[int(k)]
    a[np.abs(a) > 1e5] = np.nan
    a = a[: kern.shape[0], : kern.shape[1]][kern].reshape(ny, nx)
    return a[::-1].copy(), t


def homogen(a: np.ndarray, fall: str = "") -> np.ndarray:
    """Vorgegebene Luft des Oberflächenmodus auf alle Zellen setzen.

    Die xy-Schnitte liegen auf festen Gitterebenen über dem tiefsten Punkt des Gebiets. Mit Gelände
    (Steinmühle: 0–5 m) liegen sie in höheren Zellen im Boden, PALM schreibt dort Füllwerte. Im
    Vorlauf ist die Luft eine räumlich einheitliche Vorgabe (spinup_pt_mean, -amplitude), deshalb
    gilt der Median der gültigen Zellen überall.
    """
    ok = np.isfinite(a)
    if not ok.any():
        raise Meldung("msg.results.no_valid_lowest_air", f"{fall}: keine gültige Luftvorgabe in der untersten Ausgabehöhe", case_id=fall)
    return np.where(ok, a, float(np.median(a[ok])))


def _utci_oberflaeche(job: Path, fall: str, zeit: int) -> tuple[np.ndarray, float]:
    """UTCI im Oberflächenmodus aus vorgegebener Luft, rtm_mrt und dem 10-m-Wind des Profils."""
    import json
    k = _komfort()
    rh_aus_q, utci = k.rh_aus_q, k.utci
    tmrt, t = feld(job, fall, "bio_mrt", zeit)
    d = _datei(job, fall, "xy")
    kern = _kern(job, fall, d)
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    with Dataset(d) as nc:
        zt = np.asarray(nc["time"][:], dtype=float)
        i = int(np.argmin(np.abs(zt - t)))
        if abs(zt[i] - t) > 60.0:
            raise Meldung("msg.results.no_xy_at_mrt_time", f"{fall}: keine xy-Ausgabe zur T_mrt-Zeit {t:.0f} s", case_id=fall, time_s=float(t))
        zu = float(nc["zu_xy"][0]) if "zu_xy" in nc.variables else 0.5

        def schicht(name):
            a = np.ma.filled(nc[name][i], np.nan).astype(float)[0]   # unterste Höhe: vorgegebene Luft
            a = a[: kern.shape[0], : kern.shape[1]][kern].reshape(ny, nx)[::-1]
            a[(np.abs(a) > 1e5) | (a < 0)] = np.nan
            return a
        th, q = homogen(schicht("theta_xy"), fall), homogen(schicht("q_xy"), fall)
    ta, pz = k.lufttemperatur(th, zu, bodendruck(job, fall))   # S0-3: Θ·Exner(p(z)) mit dem Bodendruck des Falls
    fj = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
    wind = float((fj.get("antrieb") or {}).get("wind_10m", OFL_WIND_ANNAHME_MS))
    return utci(ta, tmrt, wind, rh_aus_q(q, ta, pz)), t


def _komfort():
    import sys
    kern_pfad = Path(__file__).resolve().parents[2] / "core"
    if str(kern_pfad) not in sys.path:
        sys.path.insert(0, str(kern_pfad))
    from klimacheck_core import komfort
    return komfort


# Größter Abstand zwischen Ausgabezeit und Zeit der Maskendatei, damit die Maske gilt (feld und Laufbericht)
MASKE_ZEITABSTAND_S = 60.0


def maske_zeitindex(job: Path, fall: str, av: bool, t: float) -> tuple[Path, int] | None:
    """Maskendatei und Zeitindex, die ``_maske`` zur Ausgabezeit t (s) nimmt; None ohne Datei oder bei mehr als
    MASKE_ZEITABSTAND_S Abstand. Eine Regel für Karte und Laufbericht (report_data.derived_plan, creu 28.12.2026)."""
    d = _datei(job, fall, "mask_av" if av else "mask")
    if d is None:
        return None
    with Dataset(d) as nc:
        zt = np.asarray(nc["time"][:], dtype=float)
    if not zt.size:
        return None
    i = int(np.argmin(np.abs(zt - t)))
    return (d, i) if abs(zt[i] - t) <= MASKE_ZEITABSTAND_S else None


def _maske(job: Path, fall: str, av: bool, t: float) -> dict | None:
    """Luft aus der geländefolgenden LES-Maske in der Höhe (Ebene − ½) · dz, PALM-Orientierung.

    PALM 25.10.1: Ebene kk = topo_top_ind(j,i,6) + k - 1 je Säule, erste Ebene über natürlichem
    Gelände, Gebäudezellen ohne Wert (data_output_mask.f90, Z. 309-326; topography_mod.f90, Z. 1854).
    Skalare auf zu(kk) = Gelände + (k - 1/2) dz, w auf zw(kk) = Gelände + k dz; u, v versetzt wie in
    den xy-Schnitten. Fehlt die Datei (ältere Läufe), None.
    """
    import json
    gefunden = maske_zeitindex(job, fall, av, t)
    if gefunden is None:
        return None
    d, i = gefunden
    dz = float(json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8")).get("gitter", {}).get("dz", 1.0))
    with Dataset(d) as nc:
        k = MASKE_EBENE - 1                                   # Index in ku_above_surf (1, 2)

        def roh(name, ebene):
            a = np.ma.filled(nc[name][i], np.nan).astype(float)[ebene]
            a[np.abs(a) > 1e5] = np.nan
            return a

        u, v = roh("u", k), roh("v", k)
        uc = 0.5 * (u + np.roll(u, -1, axis=1))
        vc = 0.5 * (v + np.roll(v, -1, axis=0))
        wc = 0.5 * (roh("w", k - 1) + roh("w", k)) if "w" in nc.variables else np.zeros_like(uc)
        return {"th": roh("theta", k), "q": roh("q", k), "ws": np.sqrt(uc ** 2 + vc ** 2 + wc ** 2),
                "u": u, "v": v, "hoehe": (MASKE_EBENE - 0.5) * dz,
                "kern": _kern(job, fall, d)}                 # Ausschnitt der Maskendatei (Zuschnitt)


def _utci_les(job: Path, fall: str, art: str, zeit: int) -> tuple[np.ndarray, float]:
    """UTCI aus LES-Ausgabe (Momentan- oder Mittelwerte).

    Luft und Wind aus der geländefolgenden Maske, ersatzweise aus 2-m-/10-m-Diagnosen
    oder aus der festen xy-Ebene nahe 1,5 m. Bei Komponenten wird der euklidische
    Betrag verwendet und aus der Ausgabehöhe auf 10 m umgerechnet. In der
    festen Ebene wird w bei vorhandener vertikaler Ausgabe interpoliert.
    T_mrt stammt aus BIO. Temperatur und Feuchte verwenden den Druckbezug
    des Falls. Bei Altfällen ohne Bodendruck gilt die frühere Rückrechnung.
    """
    k = _komfort()
    d = _datei(job, fall, art)
    kern = _kern(job, fall, d)
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    with Dataset(d) as nc:
        t = float(nc["time"][zeit])

        def roh(name, ebene=None):
            a = np.ma.filled(nc[name][zeit], np.nan).astype(float)
            a = a[ebene] if a.ndim == 3 and ebene is not None else (a[0] if a.ndim == 3 else a)
            a[np.abs(a) > 1e5] = np.nan
            return a

        felder = {"mrt": roh("bio_mrt*_xy")}
        m = _maske(job, fall, art == "av", t)
        if m is None and UTCI_DIAGNOSEN <= set(nc.variables):
            felder.update(ta2=roh("ta_2m*_xy"), q2=roh("qv_2m*_xy"), ws10=roh("wspeed_10m*_xy"))
        elif m is None:
            zu = np.asarray(nc["zu_xy"][:], dtype=float)
            k15 = int(np.argmin(np.abs(zu - 1.5)))
            hoehe = float(zu[k15])
            u, v = roh("u_xy", k15), roh("v_xy", k15)
            uc = 0.5 * (u + np.roll(u, -1, axis=1))        # u(i) liegt an der linken Zellseite
            vc = 0.5 * (v + np.roll(v, -1, axis=0))        # v(j) an der südlichen
            if "w_xy" in nc.variables and "zw_xy" in nc.variables:
                zw = np.asarray(nc["zw_xy"][:], dtype=float)
                unten = int(np.clip(np.searchsorted(zw, hoehe) - 1, 0, len(zw) - 1))
                oben = min(unten + 1, len(zw) - 1)
                g = 0.0 if oben == unten else (hoehe - zw[unten]) / (zw[oben] - zw[unten])
                wc = (1 - g) * roh("w_xy", unten) + g * roh("w_xy", oben)
            else:
                wc = np.zeros_like(uc)
            felder.update(th=roh("theta_xy", k15), q=roh("q_xy", k15), ws=np.sqrt(uc ** 2 + vc ** 2 + wc ** 2))
    kerne = dict.fromkeys(felder, kern)
    if m is not None:
        felder.update(th=m["th"], q=m["q"], ws=m["ws"]); hoehe = m["hoehe"]
        kerne.update(th=m["kern"], q=m["kern"], ws=m["kern"])
    aus = {}
    for n, a in felder.items():
        kn = kerne[n]
        a = a[: kn.shape[0], : kn.shape[1]]
        aus[n] = a[kn].reshape(ny, nx)[::-1]
    if "ta2" in aus:                                      # 2. geländefolgende Diagnosen 2 m / 10 m
        p2 = k.druck_aus_t(aus["ta2"], DIAGNOSE_HOEHE_M, bodendruck(job, fall))   # S0-3, Block A
        return k.utci(aus["ta2"], aus["mrt"], aus["ws10"], k.rh_aus_q(aus["q2"], aus["ta2"], p2)), t
    ta, pz = k.lufttemperatur(aus["th"], hoehe, bodendruck(job, fall))   # 3. feste xy-Ebene (über höherem Gelände leer)
    return k.utci(ta, aus["mrt"], k.wind_auf_10m(aus["ws"], hoehe), k.rh_aus_q(aus["q"], ta, pz)), t


def raumbezug(job: Path, fall: str, *, mit_form=False) -> dict:
    """Kernursprung aus gespeichertem Static-Header und Maske; keine Rasterfelder laden."""
    try:
        import json
        import re
        f = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        k = np.load(job / f"{fall}_kern.npy", mmap_mode="r", allow_pickle=False)
        if k.ndim != 2 or not k.any():
            raise ValueError("Kernmaske fehlt")
        ys, xs = np.nonzero(k)
        dx = float(f["dx_m"])
        with Dataset(job / "INPUT" / f"{fall}_static") as nc:
            crs = nc.variables.get("crs")
            code = re.fullmatch(r"(?:EPSG:)?(\d+)", str(getattr(crs, "epsg_code", "")))
            if not code:
                raise ValueError("EPSG-Code fehlt im gespeicherten Static")
            epsg = int(code.group(1));winkel = float(getattr(nc, "rotation_angle", f.get("drehung_grad", 0)))
            if hasattr(nc, "origin_x") and hasattr(nc, "origin_y"):
                ost, nord = float(nc.origin_x), float(nc.origin_y)
            else:
                from pyproj import Transformer
                ost, nord = Transformer.from_crs(4326, epsg, always_xy=True).transform(float(nc.origin_lon), float(nc.origin_lat))
        if not np.isfinite([dx, ost, nord, winkel]).all() or dx <= 0:
            raise ValueError("Raumbezug enthält ungültige Zahlen")
        t = np.radians(winkel);u, v = xs.min()*dx, ys.min()*dx
        bezug = {"epsg": epsg, "x0": float(ost+u*np.cos(t)+v*np.sin(t)),
                 "y0": float(nord-u*np.sin(t)+v*np.cos(t)), "drehung_grad": winkel, "dx_m": dx,
                 "quelle": "Gespeicherter INPUT-Static und Kernmaske"}
        if mit_form:
            bezug['form'] = (int(k.any(axis=1).sum()), int(k.any(axis=0).sum()))
        return bezug
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as e:
        return {"hinweis": "Projizierter Raumbezug dieses Falls nicht verfügbar: "+str(e)}


def orte_im_lauf(job: Path, fall: str, orte: list[dict]) -> list[dict]:
    """Messpunkte und Flächen in Weltkoordinaten (EPSG des Laufs) in Zeile und Spalte des Kerngitters dieses Laufs
    (Zeile 0 = Norden), mit dem gespeicherten Raumbezug (raumbezug mit Form, creu 28.12.2026).

    Punkt x, y: die Zelle, in der er liegt (Zellkanten mit 1e-9 wie index.html weltZuZelle). Fläche mit „kante“:
    x0, y0, x1, y1 sind gegenüberliegende Außenkanten; dazu gehören alle Zellen, deren Mitte in der Fläche liegt
    (Nachbesserung N4); enthält sie keine Zellmitte, die Zelle mit der Flächenmitte. Fläche ohne „kante“ (Stand
    Teil 1): Mitten der Eckzellen. Liegt eine Ecke außerhalb des Kerns: {"name", "ausserhalb": True, ...}, nicht
    verschoben. Einträge mit Zeile und Spalte (i, j oder i0 … j1) bleiben unverändert (alte Aufrufe)."""
    from klimacheck_core.meldungen import Meldung
    if not any("x" in o or "x0" in o for o in orte):
        return [dict(o) for o in orte]
    r = raumbezug(job, fall, mit_form=True)
    if "epsg" not in r:
        raise Meldung("msg.results.georeference_unavailable", r.get("hinweis", "Raumbezug fehlt"),
                      nur_protokoll={"diagnostic_detail": r.get("hinweis")})
    ny, nx = r["form"]
    t, dx = np.radians(r["drehung_grad"]), r["dx_m"]

    e = 1e-9                                          # Rundung an Zellkanten wie index.html

    def einheiten(x, y):                              # Modellkoordinaten in Zellen (u nach Osten, v nach Norden)
        ex, ey = float(x) - r["x0"], float(y) - r["y0"]
        return (ex * np.cos(t) - ey * np.sin(t)) / dx, (ex * np.sin(t) + ey * np.cos(t)) / dx

    def zelle(x, y):
        u, v = einheiten(x, y)
        j, unten = int(np.floor(u + e)), int(np.floor(v + e))
        i = ny - 1 - unten
        return (i, j) if 0 <= i < ny and 0 <= j < nx else None

    def flaeche(o):
        (ua, va), (ub, vb) = einheiten(o["x0"], o["y0"]), einheiten(o["x1"], o["y1"])
        if any(not (-e <= u <= nx + e and -e <= v <= ny + e) for u, v in ((ua, va), (ub, vb))):
            return None
        (u0, u1), (v0, v1) = sorted((ua, ub)), sorted((va, vb))
        j0, j1 = int(np.ceil(u0 - 0.5 - e)), int(np.floor(u1 - 0.5 + e))
        k0, k1 = int(np.ceil(v0 - 0.5 - e)), int(np.floor(v1 - 0.5 + e))
        if j0 > j1:
            j0 = j1 = min(nx - 1, int(np.floor((u0 + u1) / 2 + e)))
        if k0 > k1:
            k0 = k1 = min(ny - 1, int(np.floor((v0 + v1) / 2 + e)))
        return {"i0": ny - 1 - k1, "j0": j0, "i1": ny - 1 - k0, "j1": j1}

    aus = []
    for o in orte:
        if "x0" in o and o.get("kante"):
            z = flaeche(o)
            aus.append({**o, "ausserhalb": True} if z is None else {**o, **z})
        elif "x0" in o:
            a, b = zelle(o["x0"], o["y0"]), zelle(o["x1"], o["y1"])
            aus.append({**o, "ausserhalb": True} if a is None or b is None
                       else {**o, "i0": a[0], "j0": a[1], "i1": b[0], "j1": b[1]})
        elif "x" in o:
            a = zelle(o["x"], o["y"])
            aus.append({**o, "ausserhalb": True} if a is None else {**o, "i": a[0], "j": a[1]})
        else:
            aus.append(dict(o))
    return aus


def kartentransformation(raumbezug: dict, zeilen: int) -> tuple[float, ...]:
    """Affine Koeffizienten für Kartenpixel. Zeile 0 liegt an der nördlichen Kante."""
    winkel = np.radians(raumbezug["drehung_grad"])
    dx = raumbezug["dx_m"]
    c, s = dx * np.cos(winkel), dx * np.sin(winkel)
    return (c, -s, raumbezug["x0"] + zeilen * s,
            -s, -c, raumbezug["y0"] + zeilen * c)


# Größter Abstand der Ortszeiten zweier Ausgaben, die verglichen werden (Karte, Tagesgang, QGIS-Export,
# Vergleichsbericht); einzige Stelle (creu 28.12.2026)
VERGLEICHSTOLERANZ_S = 936


def lauftag(fj: dict) -> str | None:
    """Kalendertag eines Laufs (ISO-Datum): Ortsdatum der Modellzeit 0 aus ``origin_utc`` und
    ``ortszeit.utc_versatz`` in fall.json (creu 28.12.2026). Fehlt eine der Angaben oder ist sie unlesbar: None."""
    from datetime import datetime, timedelta, timezone
    o, z = fj.get("origin_utc"), fj.get("ortszeit")
    v = z.get("utc_versatz") if isinstance(z, dict) else None
    if not isinstance(o, str) or isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v):
        return None
    try:
        t = datetime.fromisoformat(o.strip())
    except ValueError:
        return None
    if t.tzinfo is not None:
        t = t.astimezone(timezone.utc).replace(tzinfo=None)
    return (t + timedelta(hours=float(v))).date().isoformat()


def windregel(job: Path, fall: str) -> dict:
    """Angewandte Wind- und Pufferregel eines Laufs aus fall.json (DECISIONS W2/W3); ohne fall.json oder ohne Angabe
    (Altfälle, auch ohne Rezept) feste Richtung, Puffer stufig."""
    import json
    from klimacheck_core.fallrezept import windregel_aus_fall
    from klimacheck_core.pufferangabe import angabe, oberflaeche_mit_windpuffer, randkorrektur_fehlt
    try:
        fj = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        fj = {}
    fj = fj if isinstance(fj, dict) else {}
    # Puffer des Laufs (Karte, Stufe, schmalste Seite) für die Warnung beim Vergleich (Teil 3 B)
    # dazu Rechenart und winddamp für die Warnung bei verschiedenem winddamp zweier LES (Teil 4a A2); ohne Angabe None
    return {**windregel_aus_fall(fj), "puffer_angabe": angabe(fj), "modus": fj.get("modus"),
            "winddamp": fj.get("winddamp") if isinstance(fj.get("winddamp"), bool) else None,
            # Oberflächenrechnung mit altem Windpuffer statt schmalem Rand (Teil 4a-B, creu 25.12.2026)
            "windpuffer_oberflaeche": oberflaeche_mit_windpuffer(fj) if fj.get("modus") == "oberflaeche" else None,
            # LES ohne die Korrekturen der PALM-Randfehler (Westrand v, Südrand q_p; creu 25.12.2026)
            "randkorrektur_fehlt": randkorrektur_fehlt(fj) if fj.get("modus") == "les" else None,
            # gerechneter Tag für den Hinweis bei verschiedenen Tagen (creu 28.12.2026); ohne Angabe None
            "tag": lauftag(fj)}


def pruefe_vergleichsgitter(raum_a: dict, form_a: tuple | None, raum_b: dict, form_b: tuple | None, *,
                            regel_a: dict | None = None, regel_b: dict | None = None) -> list[dict]:
    """Gespeicherten Raumbezug und, sobald Felder vorliegen, deren Rasterform prüfen (Fehler: Meldung).

    Zurück die Hinweise ohne Sperre: verschiedene Wind- oder Pufferregel oder Pufferart (richtung_regel, puffer_regel,
    pufferart, ohne Angabe „wind“, creu 25.12.2026; wie
    angewandt, windregel; DECISIONS W2/W3, creu 23.12.2026). Gleiche Regeln oder ohne Angabe: keine Hinweise."""
    from klimacheck_core.meldungen import Meldung

    if "epsg" not in raum_a or "epsg" not in raum_b:
        raise Meldung("msg.results.georeference_unavailable", "Raumbezug für den Vergleich fehlt",
                      nur_protokoll={"diagnostic_detail": {"a": raum_a.get("hinweis"), "b": raum_b.get("hinweis")}})
    if form_a != form_b:
        raise Meldung("msg.results.cores_differ", f"Kern {form_a} und {form_b} verschieden: Fälle nicht vergleichbar",
                      shape=list(form_a), other_shape=list(form_b))
    # Ohne Feldform lässt sich bereits die affine Transformation ab der Südwestecke prüfen.
    zeilen = form_a[0] if form_a is not None else 0
    if raum_a["epsg"] != raum_b["epsg"] or not np.allclose(
            kartentransformation(raum_a, zeilen), kartentransformation(raum_b, zeilen),
            rtol=0, atol=1e-7):
        raise Meldung("msg.results.comparison_grid_mismatch",
                      "Die Raster liegen auf unterschiedlichen Gittern. Ein zellweiser Vergleich ist nicht möglich.")
    hinweise = []
    if regel_a is not None and regel_b is not None and any(
            (regel_a.get(k) or d) != (regel_b.get(k) or d)
            for k, d in (("richtung_regel", None), ("puffer_regel", None), ("pufferart", "wind"))):
        hinweise.append({"code": "wind_rule_differs", "a": dict(regel_a), "b": dict(regel_b)})
    elif regel_a is not None and regel_b is not None:
        # gleiche Regel, aber anderer Puffer: andere Stufe oder schmalste Seite (Teil 3 B, creu 25.12.2026)
        from klimacheck_core.pufferangabe import verschieden
        pa, pb = regel_a.get("puffer_angabe"), regel_b.get("puffer_angabe")
        if verschieden(pa, pb):
            hinweise.append({"code": "buffer_differs", "a": dict(pa), "b": dict(pb)})
    # zwei LES mit verschiedenem winddamp (Startwind dämpfen; Teil 4a A2, creu 25.12.2026); ohne Angabe kein Hinweis
    if (regel_a is not None and regel_b is not None and regel_a.get("modus") == regel_b.get("modus") == "les"
            and isinstance(regel_a.get("winddamp"), bool) and isinstance(regel_b.get("winddamp"), bool)
            and regel_a["winddamp"] != regel_b["winddamp"]):
        hinweise.append({"code": "winddamp_differs", "a": regel_a["winddamp"], "b": regel_b["winddamp"]})
    # zwei LES, eine ohne die Korrekturen der PALM-Randfehler (creu 25.12.2026)
    if (regel_a is not None and regel_b is not None and isinstance(regel_a.get("randkorrektur_fehlt"), bool)
            and isinstance(regel_b.get("randkorrektur_fehlt"), bool) and regel_a["randkorrektur_fehlt"] != regel_b["randkorrektur_fehlt"]):
        hinweise.append({"code": "boundary_correction_differs", "a": regel_a["randkorrektur_fehlt"], "b": regel_b["randkorrektur_fehlt"]})
    # zwei Oberflächenrechnungen, eine mit altem Windpuffer, eine mit schmalem Rand (Teil 4a-B, creu 25.12.2026):
    # der Ist-Lauf muss neu gerechnet werden; ohne Angabe kein Hinweis
    if (regel_a is not None and regel_b is not None
            and isinstance(regel_a.get("windpuffer_oberflaeche"), bool)
            and isinstance(regel_b.get("windpuffer_oberflaeche"), bool)
            and regel_a["windpuffer_oberflaeche"] != regel_b["windpuffer_oberflaeche"]):
        hinweise.append({"code": "edge_rule_differs", "a": regel_a["windpuffer_oberflaeche"],
                         "b": regel_b["windpuffer_oberflaeche"]})
    # verschiedene gerechnete Tage (creu 28.12.2026): nur Hinweis, etwa heute gegen TRY 2045; ohne Angabe keiner
    tag_a, tag_b = ((r or {}).get("tag") for r in (regel_a, regel_b))
    if isinstance(tag_a, str) and isinstance(tag_b, str) and tag_a != tag_b:
        hinweise.append({"code": "day_differs", "a": tag_a, "b": tag_b})
    return hinweise


def hinweistext(h: dict, sprache: str = "de", praefix: str = "ui.comparison") -> str:
    """Hinweis aus pruefe_vergleichsgitter ausgeschrieben (Karte, Tagesgang, Vergleichsbericht)."""
    from . import sprachmodul
    from .laufmappe import windregel_text
    if h["code"] == "winddamp_differs":
        wort = lambda v: sprachmodul.text("ui.comparison.winddamp_" + ("on" if v else "off"), {}, sprache)
        return sprachmodul.text(f"{praefix}.winddamp_differs", {"a": wort(h["a"]), "b": wort(h["b"])}, sprache)
    if h["code"] == "edge_rule_differs":
        return sprachmodul.text(f"{praefix}.edge_rule_differs", {}, sprache)
    if h["code"] == "day_differs":
        return sprachmodul.text(f"{praefix}.day_differs", {"a": h["a"], "b": h["b"]}, sprache)
    if h["code"] == "boundary_correction_differs":
        return sprachmodul.text(f"{praefix}.boundary_correction_differs", {}, sprache)
    if h["code"] == "buffer_differs":
        return sprachmodul.text(f"{praefix}.buffer_differs", {"a": puffertext(h["a"], sprache),
                                                              "b": puffertext(h["b"], sprache)}, sprache)
    return sprachmodul.text(f"{praefix}.{h['code']}",
                            {"a": windregel_text({"windregel": h["a"]}, sprache, html_text=False),
                             "b": windregel_text({"windregel": h["b"]}, sprache, html_text=False)}, sprache)


def puffertext(p: dict, sprache: str = "de") -> str:
    """Puffer eines Laufs ausgeschrieben: Karte, Stufe, schmalste Seite in m und Haushöhen (Teil 3 B)."""
    from . import sprachmodul
    t = lambda k, **w: sprachmodul.text(k, w, sprache)
    zahl = (lambda v: f"{v:g}".replace(".", ",")) if sprache == "de" else (lambda v: f"{v:g}")
    s = p["schmalste_seite"]
    return t("ui.buffer_info.summary", card=t(f"ui.buffer_info.card.{p['karte']}"),
             stage="–" if p.get("stufe") is None else zahl(p["stufe"]), side=t(f"ui.buffer_info.side.{s['seite']}"),
             m=zahl(round(s["m"], 1)), h="–" if s["haushoehen"] is None else zahl(round(s["haushoehen"], 2)))


def mrt_spalten(a: np.ndarray) -> np.ndarray:
    """T_mrt je Säule in Kelvin, leere Strahlungsgitterzellen als NaN."""
    spalten = np.where(a > 100.0, a, -1.0).max(axis=0)
    spalten[spalten < 0] = np.nan
    return spalten


SONNENSTUNDEN_DNI_SCHWELLE = 120.0   # WMO: DNI > 120 W/m² (literatur.bib: wmo_wmdr_sunshine, wmo_no8_2024)
SONNENSTUNDEN_MIN_HOEHE_GRAD = 3.0   # unter 3° keine Sonne: WMO-No. 8 (2024) Annex 8.B S. 349, h < 3° → SD = 0 (DECISIONS 05.12.)
_SONNEN_CACHE: dict[tuple[str, int], dict] = {}


def inswdir_spalten(a: np.ndarray) -> np.ndarray:
    """Direkte Sonnenstrahlung (W/m²) auf Boden und Dächer je Säule aus rtm_rad_inswdir_up."""
    spalten = np.where(np.isfinite(a) & (a >= 0.0) & (a < 1e5), a, -1.0).max(axis=0)
    spalten[spalten < 0.0] = np.nan
    return spalten


def _ursprung_und_lage(job: Path, fall: str, nc) -> tuple:
    """(origin_utc als naive UTC-datetime, breite, laenge) aus NetCDF, <fall>_fall.json oder Static Driver."""
    import json
    import re
    from datetime import datetime
    fj_pfad = job / f"{fall}_fall.json"
    fj = json.loads(fj_pfad.read_text(encoding="utf-8")) if fj_pfad.is_file() else {}
    roh_zeit = str(getattr(nc, "origin_time", "") or fj.get("origin_utc", "")).strip()
    m = re.match(r"(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})", roh_zeit)
    if not m:
        raise Meldung("msg.results.missing_origin_time", f"{fall}: Referenzzeit (origin_time) fehlt für Sonnenstand",
                      case_id=fall)
    origin = datetime.fromisoformat(m.group(1).replace(" ", "T"))
    lat, lon = fj.get("origin_lat"), fj.get("origin_lon")
    if lat is None or lon is None:
        st = job / "INPUT" / f"{fall}_static"
        if st.is_file():
            with Dataset(st) as snc:
                lat = getattr(snc, "origin_lat", lat)
                lon = getattr(snc, "origin_lon", lon)
    if lat is None or lon is None:                       # keine stille Ersatzlage: falsche Sonnenhöhe
        raise Meldung("msg.results.missing_origin_location",
                      f"{fall}: geografische Lage (origin_lat, origin_lon) fehlt für den Sonnenstand", case_id=fall)
    return origin, float(lat), float(lon)


def _schrittweiten_s(job: Path, fall: str, zeiten: np.ndarray) -> np.ndarray:
    """Belegte Dauer je Ausgabe in Sekunden, begrenzt auf den Ausgabetakt."""
    import re
    if not len(zeiten):
        return np.array([], dtype=float)
    abstaende = np.diff(zeiten)
    positiv = abstaende[abstaende > 0]
    takt = float(np.median(positiv)) if positiv.size else 1800.0
    p3d = job / "INPUT" / f"{fall}_p3d"
    if p3d.is_file():
        m = re.search(r"(?im)^[ \t]*dt_data_output\s*=\s*(\d+(?:\.\d*)?)",
                      p3d.read_text(encoding="utf-8", errors="replace"))
        if m and float(m.group(1)) > 0:
            takt = float(m.group(1))
    # Fehlende Ausgaben belegen keinen Sonnenschein. Doppelte Zeiten zählen einmal.
    return np.concatenate(([takt], np.clip(abstaende, 0.0, takt)))


def sonnenstunden_daten(job: Path, fall: str) -> dict:
    """Sonnenstunden (h) im Kern aus rtm_rad_inswdir_up: Tagessumme (letzte max. 24 h) und kumulative Kurve.

    Nach WMO-No. 8 (2024): DNI über 120 W/m² zählt als Sonnenschein. Unter 3° gilt die Rechengrenze aus Anhang 8.B.
    Sonnenhöhe nach derselben PALM-Formel wie core.antrieb.sonnenhoehe (radiation_model_mod.f90, calc_zenith).
    """
    import math
    import sys
    from datetime import timedelta
    d = _datei(job, fall, "3d")
    if d is None or not _hat(d, "rtm_rad_inswdir_up"):
        raise Meldung("msg.results.output_variable_missing", "rtm_rad_inswdir_up fehlt in 3d-Ausgabe",
                      variable="rtm_rad_inswdir_up", output_kind="3d")
    schluessel = (str(d.resolve()), d.stat().st_mtime_ns)
    with _NC_SPERRE:
        if schluessel in _SONNEN_CACHE:
            return _SONNEN_CACHE[schluessel]
    kern_pfad = Path(__file__).resolve().parents[2] / "core"
    if str(kern_pfad) not in sys.path:
        sys.path.insert(0, str(kern_pfad))
    from klimacheck_core.antrieb import sonnenhoehe

    kern = _kern(job, fall, d)
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    with Dataset(d) as nc:
        zeiten = np.asarray(nc["time"][:], dtype=float)
        origin, lat, lon = _ursprung_und_lage(job, fall, nc)
        dauer_s = _schrittweiten_s(job, fall, zeiten)
        # Bei Vorläufen über 24 h zählt für die Tagessumme höchstens das letzte 24-Stunden-Fenster.
        fenster_start = float(zeiten[-1]) - 86400.0 if len(zeiten) else 0.0
        summe = np.zeros((ny, nx), dtype=float)
        kurve = np.zeros((len(zeiten), ny, nx), dtype=float)
        gueltig = np.zeros((ny, nx), dtype=bool)
        laufend = np.zeros((ny, nx), dtype=float)
        var = nc["rtm_rad_inswdir_up"]
        for k, ts in enumerate(zeiten):
            col = inswdir_spalten(np.ma.filled(var[k], np.nan).astype(float))
            a = col[: kern.shape[0], : kern.shape[1]][kern].reshape(ny, nx)[::-1]
            ist_ok = np.isfinite(a)
            gueltig |= ist_ok
            utc = origin + timedelta(seconds=float(ts))
            sek = utc.hour * 3600.0 + utc.minute * 60.0 + utc.second + utc.microsecond / 1e6
            sh = sonnenhoehe(lat, lon, utc.timetuple().tm_yday, sek)
            if sh >= SONNENSTUNDEN_MIN_HOEHE_GRAD:
                dni = np.where(ist_ok, a / math.sin(math.radians(sh)), 0.0)
                sonnig = dni > SONNENSTUNDEN_DNI_SCHWELLE
                laufend = laufend + sonnig * (dauer_s[k] / 3600.0)
                anteil_s = min(dauer_s[k], max(0.0, float(ts) - fenster_start))
                summe = summe + sonnig * (anteil_s / 3600.0)
            kurve[k] = np.where(gueltig, laufend, np.nan)
    summe = np.where(gueltig, summe, np.nan)
    erg = {"summe": summe, "kurve": kurve, "zeiten": [float(x) for x in zeiten]}
    with _NC_SPERRE:
        if len(_SONNEN_CACHE) >= 16:
            _SONNEN_CACHE.pop(next(iter(_SONNEN_CACHE)))
        _SONNEN_CACHE[schluessel] = erg
    return erg


def feld(job: Path, fall: str, groesse: str, zeit: int = -1, *, ausgabeart: str | None = None) -> tuple[np.ndarray, float]:
    """Kernfeld (Kartenorientierung) und Zeit in s seit Simulationsbeginn."""
    v = _vorschau(job, fall)
    if v is not None:
        return _vorschau_feld(job, fall, v, groesse, zeit)
    if groesse.startswith("roh|"):
        return _roh(job, fall, groesse, zeit)
    if groesse not in GROESSEN:
        raise Meldung("msg.results.quantity_unknown", f"Größe {groesse!r} unbekannt", quantity=groesse)
    _, var, _ = GROESSEN[groesse]
    art = ausgabeart or _art(job, fall, groesse)
    if art == "ofl":
        return _utci_oberflaeche(job, fall, zeit)
    if groesse in ("utci", "utci_av"):
        return _utci_les(job, fall, art, zeit)
    if groesse == "sun_hours":
        d_sonne = sonnenstunden_daten(job, fall)
        zeiten_s = d_sonne["zeiten"]
        return d_sonne["summe"].copy(), float(zeiten_s[zeit])
    d = _datei(job, fall, art)
    if d is None:
        raise Meldung("msg.results.no_output_kind", f"Keine {art}-Ausgabe für {fall}", case_id=fall, output_kind=art)
    kern = _kern(job, fall, d)                              # PALM-Orientierung, Zeile 0 = Süden
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    with Dataset(d) as nc:
        t = float(nc["time"][zeit])
        k15 = int(np.argmin(abs(nc["zu_xy"][:] - 1.5))) if "zu_xy" in nc.variables else 0

        def schnitt(name):
            a = np.ma.filled(nc[name][zeit], np.nan).astype(float)
            if a.ndim == 3:
                if name == "theta_xy" and art == "xy" and _oberflaeche(job, fall):       # Oberflächenmodus: vorgegebene Luft unten
                    a = a[0]
                else:
                    a = a[k15] if name in ("theta_xy", "u_xy", "v_xy") else a[0]
            a = a[: kern.shape[0], : kern.shape[1]]          # u/v ggf. eine Zeile/Spalte mehr
            return a[kern].reshape(ny, nx)

        m = _maske(job, fall, art == "av", t) if groesse in ("theta", "wind") and art in ("xy", "av") else None
        if m is not None:                                 # LES: geländefolgend 1,5 m über Grund
            a = m["ws"] if groesse == "wind" else m["th"] - 273.15
            km = m["kern"]                                  # Ausschnitt der Maskendatei
            f = a[: km.shape[0], : km.shape[1]][km].reshape(ny, nx)
        elif groesse == "wind" and _ofl_wind(job, fall) is not None:
            f = np.full((ny, nx), _ofl_wind(job, fall))  # Oberflächenmodus: vorgegeben, einheitlich
        elif groesse == "wind":
            f = np.hypot(schnitt("u_xy"), schnitt("v_xy"))
        elif art == "3d" and groesse in ("sw_dir", "direct_sun"):
            col = inswdir_spalten(np.ma.filled(nc["rtm_rad_inswdir_up"][zeit], np.nan).astype(float))
            if groesse == "direct_sun":
                # Bezugswert aus PALM selbst: unverschattete waagerechte Fläche im Gesamtgebiet (Dach/Puffer).
                # Zugeschnittene Läufe: Maximum der vollen Domain aus dem Manifest, sonst Maximum der Datei.
                bezug = _inswdir_bezug(job, fall, d)
                if bezug is not None and len(bezug) == np.asarray(nc["time"][:]).size:
                    mx = float(bezug[zeit])
                else:
                    mx = float(np.nanmax(col)) if np.isfinite(col).any() else 0.0
                col = np.clip(col / mx * 100.0, 0.0, 100.0) if mx > 1e-6 else np.where(np.isfinite(col), 0.0, np.nan)
            f = col[: kern.shape[0], : kern.shape[1]][kern].reshape(ny, nx)
        elif art == "3d":                                 # rtm_mrt (K), 0 außerhalb der MRT-Boxen
            a = np.ma.filled(nc["rtm_mrt"][zeit], np.nan).astype(float)
            a = mrt_spalten(a)
            a = a[: kern.shape[0], : kern.shape[1]]
            f = a[kern].reshape(ny, nx) - 273.15
        else:
            f = schnitt(var)
            if groesse in ("theta", "tsurf"):
                f = f - 273.15
            if groesse == "theta" and art == "xy":
                f = homogen(f, fall)                      # Oberflächenmodus: einheitliche Luftvorgabe
    f[np.abs(f) > 1e5] = np.nan                               # Füllwerte (z. B. in Gebäuden)
    return f[::-1].copy(), t


def tiefe(job: Path, fall: str, ort: dict) -> dict:
    """Bodentemperatur (°C) nach Tiefe an einem Messpunkt oder als Mittel einer Fläche, alle Ausgabezeiten.

    PALM 3D-Ausgabe 't_soil' (land_surface_model_mod.f90, lsm_data_output_3d): Schichtmitten zs als
    zs_3d = -zs (netcdf_interface_mod.f90 Z. 1558), nur auf Flächen des Landoberflächenmodells
    (Boden, Rasen, Pflaster, Sportbeläge); Gebäude und Dächer haben keinen Wert.
    """
    ort = orte_im_lauf(job, fall, [ort])[0]                  # Weltkoordinaten je Lauf (creu 28.12.2026)
    if ort.get("ausserhalb"):
        from klimacheck_core.meldungen import Meldung
        raise Meldung("msg.results.location_outside_run", f"{ort.get('name', '')} liegt außerhalb von {fall}",
                      name=ort.get("name", ""), case_id=fall)
    d = _datei(job, fall, "3d")
    if d is None or not _hat(d, "t_soil"):
        raise Meldung("msg.results.no_soil_temperature", f"{fall}: keine Bodentemperatur in der Ausgabe (Fall vor Version 0.9.7 gebaut)", case_id=fall, min_version="0.9.7")
    kern = _kern(job, fall, d)
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    with Dataset(d) as nc:
        z = [round(abs(float(v)), 3) for v in nc["zs_3d"][:]]
        zeiten = [float(t) for t in nc["time"][:]]
        werte = []
        for k in range(len(zeiten)):
            a = np.ma.filled(nc["t_soil"][k], np.nan).astype(float)          # (zs, y, x)
            a = a[:, : kern.shape[0], : kern.shape[1]][:, kern].reshape(len(z), ny, nx)[:, ::-1]
            a[(np.abs(a) > 1e5) | (a < 150.0)] = np.nan                         # Füllwerte
            if "i0" in ort:
                i0, i1 = sorted((int(ort["i0"]), int(ort["i1"]))); j0, j1 = sorted((int(ort["j0"]), int(ort["j1"])))
                s = a[:, max(i0, 0): i1 + 1, max(j0, 0): j1 + 1].reshape(len(z), -1)
            else:
                i, j = int(ort["i"]), int(ort["j"])
                s = a[:, i:i + 1, j:j + 1].reshape(len(z), -1) if 0 <= i < ny and 0 <= j < nx else np.full((len(z), 1), np.nan)
            with np.errstate(all="ignore"):
                v = np.nanmean(s, axis=1) - 273.15
            werte.append([round(float(x), 2) if np.isfinite(x) else None for x in v])
    return {"tiefe_m": z, "zeiten": zeiten, "werte": werte}
