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

``umstellen`` bildet Modell 2 auf Modell 3 ab, ``sicht`` ist die Sicht eines Zugangs in Modell 3 und
``sicht_modell2`` dieselbe Größe aus Modell 2; beide vergleicht ``vergleich``. Der Server liest Modell 3 erst ab
Schritt 3b.
"""
from __future__ import annotations

import copy

from . import zugaenge as za

VERSION = 3
ENTFALLEN_ZUGANG = ("bereich", "beobachter", "nur_zugewiesen")


def _ist_geteilt(p: dict) -> bool:
    return p.get("geteilt_mit") == "alle" or bool(p.get("geteilt_mit"))


def geteilt_fuer(p: dict, z: dict) -> bool:
    g = p.get("geteilt_mit")
    if g == "alle":
        return not z.get("gast", False)
    return isinstance(g, list) and z["id"] in g


def art(p: dict, z: dict) -> str | None:
    if p.get("projektleitung") == z["id"]:
        return "leitung"
    if z["id"] in p.get("mitglieder", []):
        return "mitglied"
    if geteilt_fuer(p, z):
        return "geteilt"
    return None


def sicht(d: dict, z: dict, katalog: list[str], szenarien) -> dict:
    """{sid: {"art", "sichtbar", "bearbeitbar"}} eines Zugangs in Modell 3 (nur Projekte mit sichtbaren Varianten)."""
    aus = {}
    for sid in katalog:
        p = d["projekte"].get(sid)
        if p is None or (a := art(p, z)) is None:
            continue
        alle = szenarien(sid)
        gast = z.get("gast", False)
        if a == "leitung":
            namen = list(alle)
            frei = not _ist_geteilt(p) and not p.get("kopie_von")
            bearb = [] if gast else [n for n in namen if n != "ist" or frei]
        elif a == "mitglied":
            w = p.get("variantenauswahl", {}).get(z["id"])
            namen = [n for n in alle if w is None or n in w["sichtbar"]]
            bearb = [] if gast or w is None else [n for n in namen if n in w["bearbeitbar"]]
        else:
            namen, bearb = [n for n in alle if n == "ist"], []
        if namen:
            aus[sid] = {"art": a, "sichtbar": namen, "bearbeitbar": bearb}
    return aus


def sicht_modell2(d: dict, z: dict, katalog: list[str], szenarien) -> dict:
    """Dieselbe Größe aus Modell 2 (zugaenge.rolle/szenario_sichtbar/szenario_bearbeitbar)."""
    aus = {}
    for sid in za.sichtbare_projekte(d, z, katalog):
        namen = [n for n in szenarien(sid) if za.szenario_sichtbar(d, z, sid, n)]
        if namen:
            aus[sid] = {"art": za.rolle(d, z, sid), "sichtbar": namen,
                        "bearbeitbar": [n for n in namen if za.szenario_bearbeitbar(d, z, sid, n)]}
    return aus


def vergleich(vorher: dict, nachher: dict) -> list[dict]:
    """Unterschiede je Projekt: Varianten mehr/weniger sichtbar und bearbeitbar. Leer heißt: gleiche Sicht."""
    aus = []
    for sid in sorted(set(vorher) | set(nachher)):
        v, n = vorher.get(sid, {}), nachher.get(sid, {})
        d = {}
        for feld in ("sichtbar", "bearbeitbar"):
            a, b = set(v.get(feld, [])), set(n.get(feld, []))
            d[feld + "_mehr"], d[feld + "_weniger"] = sorted(b - a), sorted(a - b)
        if any(d.values()):
            aus.append({"projekt": sid, "vorher": v.get("art"), "nachher": n.get("art"), **d})
    return aus


def umstellen(alt: dict, katalog: list[str], szenarien, projektleitung: dict[str, str] | None = None) -> tuple[dict, dict]:
    """Modell 2 -> Modell 3. ``projektleitung``: {sid: zugang_id} als Entscheidung für Projekte ohne Eigentümer.

    Rückgabe: (neu, herkunft) mit herkunft[sid] = {zugang_id: Grund}.
    """
    alt = za.pruefe(copy.deepcopy(alt))
    leg = alt["legacy"]
    ids = {z["id"] for z in alt["zugaenge"].values()}
    neu = {"version": VERSION, "zugaenge": {}, "projekte": {},
           "szenarioeigentum": alt.get("szenarioeigentum", {}), "laufordnung": alt.get("laufordnung", {})}
    herkunft: dict[str, dict] = {}
    for sid in sorted(set(katalog) | set(alt["projekte"])):
        p = za.projekt(alt, sid)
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
                r = za.rolle(alt, z, sid)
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
                                                if za.rolle(alt, z, sid) == "vorlage")
                for zid in eintrag["geteilt_mit"]:
                    h.setdefault(zid, "Freigabe Bereich -> geteilt")
        eintrag["mitglieder"] = sorted(({leitung} if leitung else set()) | set(auswahl))
        neu["projekte"][sid] = eintrag
    for login, z in alt["zugaenge"].items():
        n = {k: copy.deepcopy(v) for k, v in z.items() if k not in ENTFALLEN_ZUGANG}
        start = n.get("startprojekt")
        if start is not None:
            p = neu["projekte"].get(start)
            if p is None or art(p, n) is None:
                n["startprojekt"] = None
        neu["zugaenge"][login] = n
    return pruefe(neu), herkunft


def pruefe(d: dict) -> dict:
    """Struktur von Modell 3 prüfen (wirft ValueError)."""
    if d.get("version") != VERSION:
        raise ValueError("Zugangsdatei: Modell 3 erwartet")
    if "bereiche" in d or "legacy" in d:
        raise ValueError("Modell 3 kennt keine Bereiche und kein Legacy")
    ids = set()
    for login, z in d["zugaenge"].items():
        if login != z.get("login") or z.get("id") in ids:
            raise ValueError(f"Zugang {login!r}: Schlüssel, Login oder Kennung ungültig")
        if any(k in z for k in ENTFALLEN_ZUGANG):
            raise ValueError(f"Zugang {login}: entfallene Felder {ENTFALLEN_ZUGANG}")
        ids.add(z["id"])
    for sid, p in d["projekte"].items():
        if not za.KENNUNG.match(sid):
            raise ValueError(f"Projekt {sid!r}: Kennung ungültig")
        l, m, g, w = p.get("projektleitung"), p.get("mitglieder"), p.get("geteilt_mit"), p.get("variantenauswahl", {})
        if l is not None and l not in ids:
            raise ValueError(f"Projekt {sid}: Projektleitung ist kein Zugang")
        if not isinstance(m, list) or len(set(m)) != len(m) or not set(m) <= ids or (l is not None and l not in m):
            raise ValueError(f"Projekt {sid}: Mitglieder ungültig")
        if not (g == "alle" or (isinstance(g, list) and set(g) <= ids and not set(g) & set(m))):
            raise ValueError(f"Projekt {sid}: geteilt_mit ist \"alle\" oder eine Liste von Zugängen ohne Mitglieder")
        for zid, a in w.items():
            if zid not in m or set(a) != {"sichtbar", "bearbeitbar"} or not set(a["bearbeitbar"]) <= set(a["sichtbar"]) \
                    or "ist" in a["bearbeitbar"]:
                raise ValueError(f"Projekt {sid}: Variantenauswahl ungültig")
    for z in d["zugaenge"].values():
        s = z.get("startprojekt")
        if s is not None and (s not in d["projekte"] or art(d["projekte"][s], z) is None):
            raise ValueError(f"Zugang {z['login']}: Startprojekt ist kein Mitglieds- oder geteiltes Projekt")
    return d
