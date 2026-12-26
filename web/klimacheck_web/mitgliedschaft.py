"""Zugangsmodell 3: Projekte mit Projektleitung, Mitgliedern und Teilen (Nutzerverwaltung Schritt 3, DECISIONS 14.12.2026).

Datenformat (Zugangsdatei, ``version`` 3)::

    "projekte": {"<sid>": {
        "titel": "…",
        "projektleitung": "<zugang_id>" | null,      # null: nur der Admin verwaltet
        "mitglieder": ["<zugang_id>", …],            # die Projektleitung ist immer Mitglied
        "geteilt_mit": "alle" | ["<zugang_id>", …],  # Geteilte sind keine Mitglieder: sie sehen nur das Ist und
                                                     # dürfen es als neues Projekt kopieren
        "variantenauswahl": {"<zugang_id>": {"sichtbar": […], "bearbeitbar": […]}},
                                                     # Übergang bis Schritt 4 (Eigentum und Variantenfreigabe)
        "geteilte_laeufe": […],                      # nur bisheriges Legacy-Projekt: Stammläufe (Übergang)
        "kopie_von": "<sid>" | null, "angelegt": "…" | null,
        "ist_bestaetigt": null}}                     # Schritt 4: {"zeit", "sha256", "von"}

Am Zugang entfallen ``bereich``, ``beobachter`` und ``nur_zugewiesen``; ``gast`` (nur lesen) und ``startprojekt``
(eine Wahl unter Mitglieds- und geteilten Projekten) bleiben. Oben entfallen ``bereiche`` und ``legacy``.
„alle“ bei ``geteilt_mit`` gilt wie die bisherige Freigabe „alle“ nicht für Gäste.

``umstellen`` bildet Modell 2 auf Modell 3 ab, ``sicht`` ist die Sicht eines Zugangs in Modell 3 (Regeln in
``zugaenge.py``) und ``sicht_modell2`` dieselbe Größe aus Modell 2; beide vergleicht ``vergleich``. Die Regeln von
Modell 2 stehen nur noch hier, als Kopie für die Umstellung bestehender Dateien (Betrieb im Wartungsfenster):
``pruefe2``, ``rolle2`` usw. sowie ``nutzervorlage_migrieren`` (Zugangsdatei mit ``profil`` -> ``nutzervorlage``).
"""
from __future__ import annotations

import copy

from . import zugaenge as za

VERSION = za.VERSION
VERSION2 = 2
HAUPT2 = "haupt"
FREIGABEN = ("keine", "bereich", "alle")
ENTFALLEN_ZUGANG = za.ENTFALLEN_ZUGANG


def sicht(d: dict, z: dict, katalog: list[str], szenarien) -> dict:
    """{sid: {"art", "sichtbar", "bearbeitbar"}} eines Zugangs in Modell 3 (nur Projekte mit sichtbaren Varianten)."""
    aus = {}
    for sid in za.sichtbare_projekte(d, z, katalog):
        namen = [n for n in szenarien(sid) if za.szenario_sichtbar(d, z, sid, n)]
        if namen:
            aus[sid] = {"art": za.rolle(d, z, sid), "sichtbar": namen,
                        "bearbeitbar": [n for n in namen if za.szenario_bearbeitbar(d, z, sid, n)]}
    return aus


def sicht_modell2(d: dict, z: dict, katalog: list[str], szenarien) -> dict:
    """Dieselbe Größe aus Modell 2."""
    aus = {}
    for sid in sichtbare2(d, z, katalog):
        namen = [n for n in szenarien(sid) if szenario_sichtbar2(d, z, sid, n)]
        if namen:
            aus[sid] = {"art": rolle2(d, z, sid), "sichtbar": namen,
                        "bearbeitbar": [n for n in namen if szenario_bearbeitbar2(d, z, sid, n)]}
    return aus


def vergleich(vorher: dict, nachher: dict) -> list[dict]:
    """Unterschiede je Projekt: Varianten mehr/weniger sichtbar und bearbeitbar. Leer heißt: gleiche Sicht.

    Dass die Projektleitung das Ist auch in einem geteilten Projekt oder einer Kopie ändert, folgt aus der Regel vom
    26.12.2026 (Projektleitung ist Chef, creu) und gilt nicht als Unterschied der Umstellung."""
    aus = []
    for sid in sorted(set(vorher) | set(nachher)):
        v, n = vorher.get(sid, {}), nachher.get(sid, {})
        d = {}
        for feld in ("sichtbar", "bearbeitbar"):
            a, b = set(v.get(feld, [])), set(n.get(feld, []))
            if feld == "bearbeitbar" and n.get("art") == "leitung":
                b -= {"ist"} - a
            d[feld + "_mehr"], d[feld + "_weniger"] = sorted(b - a), sorted(a - b)
        if any(d.values()):
            aus.append({"projekt": sid, "vorher": v.get("art"), "nachher": n.get("art"), **d})
    return aus


def umstellen(alt: dict, katalog: list[str], szenarien, projektleitung: dict[str, str] | None = None,
              entfernen: set[str] | frozenset = frozenset()) -> tuple[dict, dict]:
    """Modell 2 -> Modell 3. ``projektleitung``: {sid: zugang_id} als Entscheidung für Projekte ohne Eigentümer;
    ``entfernen``: Projekteinträge ohne Katalogprojekt und ohne Daten, die entfallen (Entscheidung 14.12.2026).

    Rückgabe: (neu, herkunft) mit herkunft[sid] = {zugang_id: Grund}.
    """
    alt = pruefe2(copy.deepcopy(alt))
    leg = alt["legacy"]
    ids = {z["id"] for z in alt["zugaenge"].values()}
    neu = {"version": VERSION, "zugaenge": {}, "projekte": {},
           "szenarioeigentum": alt.get("szenarioeigentum", {}), "laufordnung": alt.get("laufordnung", {})}
    herkunft: dict[str, dict] = {}
    if set(entfernen) & set(katalog):
        raise ValueError("Nur Einträge ohne Katalogprojekt können entfallen")
    for sid in sorted((set(katalog) | set(alt["projekte"])) - set(entfernen)):
        p = projekt2(alt, sid)
        h = herkunft.setdefault(sid, {})
        leitung = p.get("eigentuemer")
        if leitung:
            h[leitung] = "Eigentum -> Projektleitung"
        if (projektleitung or {}).get(sid):
            if leitung and leitung != projektleitung[sid]:
                raise ValueError(f"Projekt {sid}: hat schon eine Projektleitung")
            if projektleitung[sid] not in ids:
                raise ValueError(f"Projekt {sid}: Projektleitung ist kein Zugang")
            leitung = projektleitung[sid]
            h[leitung] = "Entscheidung -> Projektleitung"
        auswahl = {zid: copy.deepcopy(g) for zid, g in p.get("szenariofreigaben", {}).items() if zid != leitung}
        for zid in auswahl:
            h[zid] = "Szenariofreigabe -> Mitglied (Variantenauswahl)"
        eintrag = {"titel": p.get("titel") or "", "projektleitung": leitung, "mitglieder": [],
                   "geteilt_mit": [], "variantenauswahl": auswahl,
                   "kopie_von": p.get("kopie_von"), "angelegt": p.get("angelegt"), "ist_bestaetigt": None}
        if sid == leg["projekt"]:
            # Legacy wird ein normales Projekt: ohne Leitung (nur Admin), mit allen geteilt. Wer heute mehr als das
            # Ist sieht (Gäste: Stamm; andere: Stamm und eigene Varianten), wird Mitglied mit dieser Auswahl.
            eintrag["projektleitung"] = None
            eintrag["geteilt_mit"] = "alle"
            eintrag["geteilte_laeufe"] = list(leg["stamm_laeufe"])
            for z in alt["zugaenge"].values():
                eigene = [k.split("/", 1)[1] for k, e in alt.get("szenarioeigentum", {}).items()
                          if k.startswith(sid + "/") and e.get("ersteller_id") == z["id"]]
                r = rolle2(alt, z, sid)
                if r == "legacy_stamm" or (r == "legacy" and (eigene or leg["stamm_szenarien"] != ["ist"])):
                    auswahl[z["id"]] = {"sichtbar": sorted(set(leg["stamm_szenarien"]) | set(eigene)),
                                        "bearbeitbar": sorted(set(eigene) - set(leg["stamm_szenarien"]))
                                        if r == "legacy" else []}
                    h[z["id"]] = "Legacy (Gast: Stamm) -> Mitglied (Variantenauswahl)" if r == "legacy_stamm" \
                        else "Legacy mit eigenen Varianten -> Mitglied (Variantenauswahl)"
        else:
            f = p.get("freigabe", "keine")
            if f == "alle":
                eintrag["geteilt_mit"] = "alle"
            elif f == "bereich":
                eintrag["geteilt_mit"] = sorted(z["id"] for z in alt["zugaenge"].values()
                                                if rolle2(alt, z, sid) == "vorlage")
                for zid in eintrag["geteilt_mit"]:
                    h.setdefault(zid, "Freigabe Bereich -> geteilt")
        eintrag["mitglieder"] = sorted(({leitung} if leitung else set()) | set(auswahl))
        neu["projekte"][sid] = eintrag
    for login, z in alt["zugaenge"].items():
        n = {k: copy.deepcopy(v) for k, v in z.items() if k not in ENTFALLEN_ZUGANG}
        start = n.get("startprojekt")
        if start is not None:
            p = neu["projekte"].get(start)
            if p is None or za.rolle(neu, n, start) is None:
                n["startprojekt"] = None
        neu["zugaenge"][login] = n
    return za.pruefe(neu), herkunft



# ---------------------------------------------------------------- Zugangsmodell 2 (nur für die Umstellung)

def pruefe(d: dict) -> dict:
    """Struktur von Modell 3 (wirft ValueError, wie ``pruefe2``)."""
    return za._struktur(d)


def leer2() -> dict:
    """Leere Datei in Modell 2 (Tests und Umstellung)."""
    return {"version": VERSION2, "bereiche": {HAUPT2: {"name": "Allgemein", "obergruppe": None}},
            "zugaenge": {}, "projekte": {}, "legacy": {"projekt": "legacy_hof", "stamm_szenarien": ["ist"], "stamm_laeufe": []},
            "szenarioeigentum": {}, "laufordnung": {}}


def zugang2(login: str, nutzervorlage: str, *, bereich: str = HAUPT2, beobachter: bool = False, **weitere) -> dict:
    """Zugang in Modell 2 (Tests und Umstellung); Passwort ohne Belang."""
    z = za.zugang_neu(login, "Startpasswort!9", nutzervorlage)
    z.pop("gast")
    return {**z, "bereich": bereich, "beobachter": beobachter, **weitere}


def pruefe_bestand(d: dict) -> dict:
    """Zugangsdatei in Modell 2 oder 3 prüfen (Skripte, die vor oder nach der Umstellung laufen)."""
    if isinstance(d, dict) and d.get("version") == VERSION2:
        try:
            return pruefe2(d)
        except (ValueError, AttributeError, KeyError, TypeError) as e:
            raise za.nutzerdateifehler(str(e)) from e
    return za.pruefe(d)


def pruefe2(d: dict) -> dict:
    """Struktur von Zugangsmodell 2 (nur für die Umstellung; wirft ValueError)."""
    if d.get("version") != VERSION2:
        raise ValueError("Account file must use access model 2")
    bereiche = d.get("bereiche", {})
    for b, e in bereiche.items():
        if not za.KENNUNG.match(b) or not isinstance(e.get("name"), str):
            raise ValueError(f"Area {b!r}: ID and name required")
        if e.get("obergruppe") is not None and e["obergruppe"] not in bereiche:
            raise ValueError(f"Area {b}: parent area {e['obergruppe']} is missing")
    ids, logins = set(), set()
    for key, z in d["zugaenge"].items():
        if key != z.get("login") or not za.LOGIN.match(key):
            raise ValueError(f"Account {key!r}: key must be the login name")
        for feld in ("id", "passwort", "nutzervorlage", "abweichungen", "bereich", "sitzungsrevision"):
            if feld not in z:
                raise ValueError(f"Account {key}: missing field {feld}")
        if "profil" in z or "palm_experte" in z:
            raise ValueError(f"Account {key}: previous format (profil/palm_experte) is not read")
        za.abweichungen_pruefen(z["abweichungen"])
        if z["bereich"] not in bereiche:
            raise ValueError(f"Account {key}: area {z['bereich']} is unknown")
        if z["id"] in ids:
            raise ValueError(f"Account {key}: duplicate ID")
        ids.add(z["id"]); logins.add(key)
        if type(z.get("beobachter", False)) is not bool or type(z.get("aktiv", True)) is not bool:
            raise ValueError(f"Account {key}: flags must be boolean")
        if any(type(z.get(feld, False)) is not bool for feld in ("nur_zugewiesen", "gast")):
            raise ValueError(f"Account {key}: project scope and guest setting must be boolean")
        if z.get("startprojekt") is not None:
            za.projektkennung(z["startprojekt"])
        h = z.get("hinweise")
        if h is not None and not (isinstance(h, dict) and set(h) == {"fassung", "bestaetigt_utc"}
                                  and all(isinstance(v, str) and 0 < len(v) <= 40 for v in h.values())):
            raise ValueError(f"Account {key}: invalid privacy acknowledgement")
    for sid, p in d["projekte"].items():
        if not za.KENNUNG.match(sid):
            raise ValueError(f"Project {sid!r}: invalid ID")
        if p.get("eigentuemer") is not None and p["eigentuemer"] not in ids:
            raise ValueError(f"Project {sid}: owner is not an account")
        if p.get("freigabe", "keine") not in FREIGABEN:
            raise ValueError(f"Project {sid}: unknown sharing setting {p.get('freigabe')!r}")
        if p.get("bereich", HAUPT2) not in bereiche:
            raise ValueError(f"Project {sid}: area {p.get('bereich')} is unknown")
        freigaben = p.get("szenariofreigaben", {})
        if freigaben and sid == d["legacy"]["projekt"]:
            raise ValueError("Legacy project: explicit scenario sharing is unavailable")
        for uid, g in freigaben.items():
            if uid not in ids or set(g) != {"sichtbar", "bearbeitbar"}:
                raise ValueError(f"Project {sid}: invalid account grant")
            if not all(isinstance(g[k], list) and all(isinstance(n, str) and za.SZENARIO.fullmatch(n) for n in g[k]) for k in g):
                raise ValueError(f"Project {sid}: invalid scenario list")
            if not g["sichtbar"] or "ist" in g["bearbeitbar"] or not set(g["bearbeitbar"]) <= set(g["sichtbar"]):
                raise ValueError(f"Project {sid}: incompatible scenario scopes")
    lg = d["legacy"]
    if not isinstance(lg.get("stamm_szenarien"), list) or not isinstance(lg.get("stamm_laeufe"), list):
        raise ValueError("Legacy baseline: expected lists")
    return d


def projekt2(d: dict, sid: str) -> dict:
    return d["projekte"].get(sid) or {"eigentuemer": None, "bereich": HAUPT2, "freigabe": "keine"}


# ---------------------------------------------------------------- Rollen und Sichtbarkeit

def nur_zugewiesen2(z: dict) -> bool:
    return z.get("gast", False) or z.get("nur_zugewiesen", False)


def rolle2(d: dict, z: dict, sid: str) -> str | None:
    """Beziehung eines Zugangs zu einem Projekt."""
    p = projekt2(d, sid)
    zugewiesen = z["id"] in p.get("szenariofreigaben", {})
    if nur_zugewiesen2(z):
        if z.get("gast") and sid == d["legacy"]["projekt"]:
            return "legacy_stamm"
        return "zugewiesen" if zugewiesen else None
    if sid == d["legacy"]["projekt"]:
        return "legacy"
    if p.get("eigentuemer") == z["id"]:
        return "eigentum"
    if zugewiesen:
        return "zugewiesen"
    f = p.get("freigabe", "keine")
    if f == "alle" or (f == "bereich" and p.get("bereich", HAUPT2) == z.get("bereich", HAUPT2)):
        return "vorlage"
    if z.get("beobachter"):
        return "beobachter"
    return None


def sichtbare2(d: dict, z: dict, alle: list[str]) -> list[str]:
    reihenfolge = {"legacy": 0, "legacy_stamm": 0, "eigentum": 1, "zugewiesen": 2, "vorlage": 3, "beobachter": 4}
    treffer = [(reihenfolge[r], sid) for sid in alle if (r := rolle2(d, z, sid))]
    return [sid for _, sid in sorted(treffer)]


def _ersteller(d, feld, key):
    e = d.get(feld, {}).get(key)
    return e.get("ersteller_id") if e else None


def szenario_sichtbar2(d: dict, z: dict, sid: str, name: str) -> bool:
    r = rolle2(d, z, sid)
    if r == "zugewiesen":
        return name in projekt2(d, sid)["szenariofreigaben"][z["id"]]["sichtbar"]
    if r in ("eigentum", "beobachter"):
        return True
    if r == "legacy_stamm":
        return name in d["legacy"]["stamm_szenarien"]
    if r == "legacy":
        return name in d["legacy"]["stamm_szenarien"] or _ersteller(d, "szenarioeigentum", f"{sid}/{name}") == z["id"]
    if r == "vorlage":
        return name == "ist"
    return False


def szenario_bearbeitbar2(d: dict, z: dict, sid: str, name: str) -> bool:
    if z.get("beobachter") or z.get("gast"):
        return False
    r = rolle2(d, z, sid)
    if r == "zugewiesen":
        return name in projekt2(d, sid)["szenariofreigaben"][z["id"]]["bearbeitbar"]
    if r == "eigentum":
        if name != "ist":
            return True
        p = projekt2(d, sid)
        return p.get("freigabe", "keine") == "keine" and not p.get("kopie_von")
    if r == "legacy":
        return name not in d["legacy"]["stamm_szenarien"] and _ersteller(d, "szenarioeigentum", f"{sid}/{name}") == z["id"]
    return False


def szenario_anlegen_erlaubt2(d: dict, z: dict, sid: str) -> bool:
    """Neue Szenarien: im eigenen Projekt und in Legacy (dort privat)."""
    return rolle2(d, z, sid) in ("eigentum", "legacy")


def lauf_sichtbar2(d: dict, z: dict, fall: str, sid: str | None, szenario: str | None, fertig: bool) -> bool:
    if sid is None:
        return not nur_zugewiesen2(z) and (bool(z.get("beobachter")) or _ersteller(d, "laufordnung", fall) == z["id"])
    r = rolle2(d, z, sid)
    if r == "zugewiesen":
        return fertig and szenario_sichtbar2(d, z, sid, szenario)
    if r == "legacy_stamm":
        return fertig and fall in d["legacy"]["stamm_laeufe"] and szenario_sichtbar2(d, z, sid, szenario)
    if nur_zugewiesen2(z):
        return False
    if r in ("eigentum", "beobachter"):
        return True
    if _ersteller(d, "laufordnung", fall) == z["id"]:
        return True
    if r == "legacy":
        return fall in d["legacy"]["stamm_laeufe"]
    if r == "vorlage":
        return szenario == "ist" and fertig
    return False


def lauf_schreibbar2(d: dict, z: dict, fall: str, sid: str | None) -> bool:
    """Löschen, Archivieren, Neustart: Ersteller oder Eigentümer des Projekts; Stamm nie."""
    if nur_zugewiesen2(z) or (sid is not None and rolle2(d, z, sid) == "zugewiesen") or fall in d["legacy"]["stamm_laeufe"]:
        return False
    return _ersteller(d, "laufordnung", fall) == z["id"] or (sid is not None and rolle2(d, z, sid) == "eigentum")


def nutzervorlage_migrieren(alt: dict) -> tuple[dict, dict]:
    """Zugangsdatei mit ``profil``/``palm_experte`` -> ``nutzervorlage``/``abweichungen``; Eingabe bleibt unverändert."""
    if any("nutzervorlage" in z for z in alt.get("zugaenge", {}).values()):
        raise ValueError("already in the new format")
    neu = copy.deepcopy(alt)
    experten = 0
    for z in neu["zugaenge"].values():
        z["nutzervorlage"] = z.pop("profil")
        experte = z.pop("palm_experte", False)
        z["abweichungen"] = {"rechte": {"palm_bearbeiten": True}} if experte is True else {}
        experten += experte is True
    return pruefe2(neu), {"zugaenge": len(neu["zugaenge"]), "palm_bearbeiten": experten}


