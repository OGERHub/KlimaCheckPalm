"""Burntest-Matrix: welche kurzen PALM-Läufe, mit welchen Einstellungen, wozu.

Drei Stufen, nacheinander auf 8 Kernen. Jede Stufe beantwortet eine Frage:

A  Robustheit   Stürzt die Vorgabe-Konfiguration (Puffer 5) bei anderen Windrichtungen,
                Startzeiten, Szenarien oder ohne Transpiration ab? 10 min LES je Lauf;
                der bisherige Absturz kam im ersten LES-Zeitschritt.
B  Rauschen     Wie stark unterscheiden sich zwei Läufe, die sich nur in der Zufallsfolge
                der Anfangsstörungen unterscheiden (PALM ensemble_member_nr)? Wie groß ist
                das Signal der Szenarien dagegen? 60 min LES (12–13 Uhr), Auswertung im
                letzten 30-min-Mittel.
C  Sensitivität Bleibt der Szenariounterschied (Begrünung − Ist) erhalten, wenn Windrichtung,
                Transpiration oder Puffer anders gewählt werden? Paare Ist/Begrünung, 60 min.

Die Basis ist die Vorgabe der Web-Oberfläche: Puffer-Faktor 5, Wind 180°, heißer Tag,
Transpiration an, kein Umgebungsring. Der Umgebungsring (--kontext) ist auf dem
Legacy-Paket wirkungslos, weil das Paket nicht über den Hof hinausreicht; er wird mit
einem Paket mit dynamik_ausdehnung (Steinmühle) geprüft.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace

GROSS = [-1.0e9, -1.0e9, 1.0e9, 1.0e9]          # Rechteck über das ganze Paket
# Modell der Matrix: die Szenarien unten setzen Koordinaten dieses Standortpakets. Die Kennung steht
# im Fallnamen (kb_<modell>_<id>); bis 13.11.2026 hießen die Fälle kb_<id> (Name im Ergebnis-JSON).
MODELL = "legacy_hof"

SZENARIEN = {
    "ist": [],
    # Testszenario des Projektleiters (Legacy-Hof, 11.11.2026): eine Birke
    "baum": [{"typ": "palm_baum", "gattung": "Betula", "x": 356749.4, "y": 5645166.1}],
    # deutliche Maßnahme an allen Gebäuden: halbe Fassade begrünt, Dach extensiv begrünt
    "gruen": [{"typ": "fassadengruen", "anteil": 0.5, "geschoss": "beide", "rechteck": GROSS},
              {"typ": "dachgruen", "anteil": 1.0, "art": "extensiv", "rechteck": GROSS}],
    # Stufe D (Projektleiter 12.11.2026): drei Birken, 10 m, im Hof, auf der Wiese, am Parkplatzrand
    "birken3": [{"typ": "palm_baum", "gattung": "Betula", "hoehe": 10.0, "x": 356723.2, "y": 5645208.8},
                {"typ": "palm_baum", "gattung": "Betula", "hoehe": 10.0, "x": 356746.2, "y": 5645165.8},
                {"typ": "palm_baum", "gattung": "Betula", "hoehe": 10.0, "x": 356757.2, "y": 5645195.8}],
    # Stufe D: Defaultbäume der Westwiese weg, dort Tartan-Sportfeld 35 x 23 m; Sandplatz 17 x 21 m
    "tartan_sand": [{"typ": "vegetation_zellen", "art": "keine", "rechteck": [356679.7, 5645141.3, 356714.7, 5645164.3]},
                    {"typ": "belag", "material": "tartan", "rechteck": [356679.7, 5645141.3, 356714.7, 5645164.3]},
                    {"typ": "belag", "material": "sand", "rechteck": [356739.7, 5645151.3, 356756.7, 5645172.3]}],
}


@dataclass(frozen=True)
class Lauf:
    id: str
    stufe: str
    zweck: str
    szenario: str = "ist"
    puffer: float = 5.0
    richtung: float = 180.0
    von: int = 12
    bis: int = 13
    minuten: float | None = 60.0
    transpiration: bool = True
    ensemble: int = 0
    modus: str = "les"
    vergleich: dict = field(default_factory=dict)   # Bezugsläufe für die Auswertung

    @property
    def fall(self) -> str:
        return f"kb_{MODELL}_{self.id}"

    def argumente(self, paket: str, jobs: str, antrieb: str, szenario: str, hmax: float | None) -> list[str]:
        """Argumente für validation/palm/les_tag/fall_bauen.py."""
        a = ["--paket", paket, "--jobs", jobs, "--fall", self.fall, "--puffer", f"{self.puffer:g}",
             "--von", str(self.von), "--bis", str(self.bis), "--antrieb", antrieb, "--szenario", szenario,
             "--modus", self.modus]
        if self.minuten and self.modus == "les":
            a += ["--minuten", f"{self.minuten:g}"]
        if self.ensemble:
            a += ["--ensemble", str(self.ensemble)]
        if not self.transpiration:
            a.append("--ohne-transpiration")
        if hmax is not None:
            a += ["--hmax", f"{hmax:g}"]
        return a

    def antrieb(self) -> dict:
        return {"richtung": self.richtung}

    def als_dict(self) -> dict:
        d = asdict(self)
        d["fall"] = self.fall
        return d


def _a() -> list[Lauf]:
    k = dict(stufe="A", minuten=10.0)
    r = [Lauf(f"a_r{w:03d}", zweck=f"Wind aus {w}°", richtung=float(w), **k) for w in (90, 135, 180, 225, 270)]
    return r + [
        Lauf("a_gruen", zweck="Szenario Begrünung", szenario="gruen", **k),
        Lauf("a_baum", zweck="Szenario Birke", szenario="baum", **k),
        Lauf("a_ohnetr", zweck="ohne Transpiration", transpiration=False, **k),
        Lauf("a_ens1", zweck="andere Zufallsfolge", ensemble=1, **k),
        Lauf("a_start09", zweck="Beginn 9 Uhr", von=9, bis=10, **k),
        Lauf("a_start16", zweck="Beginn 16 Uhr", von=16, bis=17, **k),
        Lauf("a_ofl", stufe="A", zweck="Oberflächenmodus 9–18 Uhr", modus="oberflaeche", von=9, bis=18,
             minuten=None),
    ]


def _b() -> list[Lauf]:
    ens = ("b_ist_e0", "b_ist_e1", "b_ist_e2")
    return ([Lauf(i, "B", f"Ist, Zufallsfolge {n}", ensemble=n, vergleich={"rauschen": list(ens)})
             for n, i in enumerate(ens)] +
            [Lauf("b_baum", "B", "Birke gegen Ist", szenario="baum", vergleich={"signal": "b_ist_e0"}),
             Lauf("b_gruen", "B", "Begrünung gegen Ist", szenario="gruen", vergleich={"signal": "b_ist_e0"})])


def _c() -> list[Lauf]:
    varianten = (("r135", dict(richtung=135.0), "Wind 135°"), ("r225", dict(richtung=225.0), "Wind 225°"),
                 ("ohnetr", dict(transpiration=False), "ohne Transpiration"), ("p6", dict(puffer=6.0), "Puffer 6"))
    out = []
    for kurz, aend, text in varianten:
        ist = Lauf(f"c_{kurz}_ist", "C", f"{text}, Ist", **aend,
                   vergleich={"basis": "b_ist_e0"})
        gr = Lauf(f"c_{kurz}_gruen", "C", f"{text}, Begrünung", szenario="gruen", **aend,
                  vergleich={"basis": "b_gruen", "signal": ist.id, "signal_basis": ["b_gruen", "b_ist_e0"]})
        out += [ist, gr]
    return out


# Stufe D  Modusvergleich für die Didaktik: Reicht der Oberflächenmodus (Minuten) statt LES (Stunden)?
#   Ist, drei Birken, Tartan/Sand; Wind aus S, SW, W, O; 05–16 Uhr Ortszeit (ab vor Sonnenaufgang),
#   je einmal LES und einmal Oberflächenmodus. Auswertung bis 16 Uhr: Differenzkarten Maßnahme − Ist
#   in beiden Modi (Muster, Größe, Rangfolge, UTCI-Klassen). Puffer 2 wie die LES der Web-Oberfläche
#   (kc_legacyho_les_scen_0_1: 143 x 215 Zellen, 70,6 s Wandzeit je LES-Minute). Dazu zwei Ist-Läufe
#   bei 180° mit anderer Zufallsfolge für das Rauschen der LES.
D_PUFFER = 2.0
D_RICHTUNGEN = (180, 225, 270, 90)
D_SZENARIEN = ("ist", "birken3", "tartan_sand")


def _d() -> list[Lauf]:
    out = []
    for w in D_RICHTUNGEN:
        for modus, kurz in (("les", "les"), ("oberflaeche", "ofl")):
            ist = f"d_r{w:03d}_ist_{kurz}"
            for sz in D_SZENARIEN:
                vg = {} if sz == "ist" else {"signal": ist}
                if kurz == "ofl":
                    vg["modus"] = f"d_r{w:03d}_{sz}_les"
                out.append(Lauf(f"d_r{w:03d}_{sz}_{kurz}", "D", f"Wind {w}°, {sz}, {modus}", szenario=sz,
                                richtung=float(w), puffer=D_PUFFER, von=5, bis=16, minuten=None, modus=modus,
                                vergleich=vg))
    # Rauschen der LES in genau dieser Einstellung: Ist bei 180° mit zwei weiteren Zufallsfolgen
    ens = ["d_r180_ist_les", "d_r180_ist_les_e1", "d_r180_ist_les_e2"]
    for n in (1, 2):
        out.append(Lauf(f"d_r180_ist_les_e{n}", "D", f"Wind 180°, ist, les, Zufallsfolge {n}", richtung=180.0,
                        puffer=D_PUFFER, von=5, bis=16, minuten=None, ensemble=n, vergleich={"rauschen": ens}))
    return out


def _dk() -> list[Lauf]:
    """Verkürzte D-Probe (Projektleiter 13.11.2026): LES 11–14 Uhr statt 5–16 Uhr, eine Stunde
    Einschwingen, Auswertung 12–14 Uhr; die Oberflächenläufe d_r180_*_ofl decken das Fenster ab."""
    ist = "dk_r180_ist_les"
    return [Lauf(f"dk_r180_{sz}_les", "D", f"Probe kurz: Wind 180°, {sz}, LES 11–14 Uhr", szenario=sz,
                 richtung=180.0, puffer=D_PUFFER, von=11, bis=14, minuten=None,
                 vergleich={} if sz == "ist" else {"signal": ist})
            for sz in ("ist", "birken3")]


def matrix() -> list[Lauf]:
    return _a() + _b() + _c() + _d() + _dk()


def auswahl(stufen: str = "ABC", nur: list[str] | None = None) -> list[Lauf]:
    m = [l for l in matrix() if l.stufe in stufen.upper()]
    if nur:
        fehlt = set(nur) - {l.id for l in matrix()}
        if fehlt:
            raise ValueError(f"unbekannte Läufe {sorted(fehlt)}")
        m = [l for l in m if l.id in nur]
    return m


# Laufzeit: Wandzeit-Minuten je simulierter LES-Minute und Faktor für Vorlauf + Start.
# Gemessen kc_legacyho_ist_les_5 (328 x 176 Zellen, Puffer 5, 8 Kerne): 36 min Wandzeit
# für 17 min LES; 24-h-Vorlauf 6 min; pmeteo unter 1 min.
WAND_JE_LES_MIN = 2.1
# Je Puffer gemessen (Wandzeit-Minuten je LES-Minute, 8 Kerne, Legacy-Hof). Puffer 2:
# kb_d_r180_ist_les (136 x 192 x 56), 459 LES-Minuten in rund 741 min Wandzeit (12.-13.11.2026,
# vom Projektleiter abgebrochen) = 1,6. Puffer 5: 2,1 aus kc_legacyho_ist_les_5 (s. o.); die
# 10-min-LES der Stufe A liegen wegen des LES-Anlaufs höher (Median 3,5) und taugen nicht für
# lange Fenster. Ein Wert aus burntest.gemessen() für denselben Puffer geht vor.
WAND_JE_LES_MIN_PUFFER = {2.0: 1.6, 5.0: 2.1}
FEST_MIN = 8.0


def rate(l: Lauf, wand_je_les_min=None) -> float:
    """Wandzeit je LES-Minute für diesen Lauf: Zahl, Tabelle je Puffer oder Vorgabe je Puffer."""
    if isinstance(wand_je_les_min, (int, float)):
        return float(wand_je_les_min)
    tab = {**WAND_JE_LES_MIN_PUFFER, **(wand_je_les_min or {})}
    return tab.get(float(l.puffer), WAND_JE_LES_MIN)


def schaetzung_min(l: Lauf, wand_je_les_min=None) -> float:
    les = (l.minuten or (l.bis - l.von) * 60.0) if l.modus == "les" else 0.0
    return FEST_MIN + rate(l, wand_je_les_min) * les


def plan_text(laeufe: list[Lauf], wand_je_les_min=None) -> str:
    zeilen, summe = [], 0.0
    for l in laeufe:
        t = schaetzung_min(l, wand_je_les_min); summe += t
        zeilen.append(f"{l.stufe}  {l.id:<16} {l.szenario:<6} Puffer {l.puffer:g}  {l.richtung:>5.0f}°  "
                      f"{l.von:02d}–{l.bis:02d} h  LES {l.minuten or 0:>3.0f} min  "
                      f"{'' if l.transpiration else 'ohne Transp.  '}{'e' + str(l.ensemble) + '  ' if l.ensemble else ''}"
                      f"{l.modus if l.modus != 'les' else ''}  ≈ {t:.0f} min  ({l.zweck})")
    raten = sorted({(l.puffer, rate(l, wand_je_les_min)) for l in laeufe if l.modus == "les"})
    zeilen.append(f"Summe ≈ {summe / 60:.1f} h Wandzeit (Schätzung je LES-Minute: "
                  + ", ".join(f"Puffer {p:g} {r:.2f} min" for p, r in raten) + ")")
    return "\n".join(zeilen)


if __name__ == "__main__":
    print(plan_text(matrix()))
