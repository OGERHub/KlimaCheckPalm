"""Aktualität von Hilfe und Dokumentation prüfen (Stufe 1, docs/intern/plan-doku-hilfe-code.md; creu 24.12.2026).

Die Prüfungen A1 bis A7 messen den Rückstand; sie ändern nichts. Jeder Befund hat eine Prüfung, eine Fundstelle ohne
Zeilennummer und einen kurzen Text. Bekannte Befunde stehen in der Altlastenliste ``scripts/altlasten.json``. Die
Prüfung schlägt fehl, wenn ein neuer Befund dazukommt, und auch, wenn ein gelisteter Befund nicht mehr besteht (dann
muss er aus der Liste). So kann die Liste nur kürzer werden.

    python3 scripts/pruefe_aktualitaet.py            # prüfen (Rückgabe 1 bei neuen oder erledigten Befunden)
    python3 scripts/pruefe_aktualitaet.py --liste    # Befunde nach Prüfung gezählt, dazu die dynamischen Präfixe (A7)
    python3 scripts/pruefe_aktualitaet.py --schreiben

``--schreiben`` erzeugt die Altlastenliste aus dem heutigen Stand neu. Das nimmt neue Befunde als Altlast auf und
braucht deshalb eine ausdrückliche Freigabe von creu (Projektleiter); ohne Freigabe nur erledigte Einträge von Hand
streichen.

Aufgerufen auch aus ``scripts/pruefe_dokumentation.py`` und aus der Websuite (``web/tests/test_pruefe_aktualitaet.py``).
Läuft ohne Netz und ohne KC_DATEN.

Prüfungen:
  A1  jede Eingabe (input, select, textarea) der Seiten und der Oberflächen-Skripte hat eine Erklärung mit i-Knopf
      (data-erkl, parameterHilfe() mit parameter.json, feldRahmen() im Fallformular); Ausnahmen ohne Bedarf in
      AUSNAHMEN_A1 mit Grund, sie zählen nicht als Altlast.
  A2  Feldtexte aus parameter.json, KATALOG und ZUSATZHILFEN (fallformular.js) haben Titel und Erklärung in de und en;
      keine Erklärung ohne zugehöriges Feld.
  A3  jeder sichtbare Knopf der Hauptseite und ihrer Dialoge steht mit seiner Beschriftung in der Anleitung (de, en);
      selbsterklärende Knöpfe in AUSNAHMEN_A3.
  A4  die gebauten Hilfeseiten entsprechen den Quellen (wie ``web/hilfe_bauen.py --pruefen``).
  A5  gültige Dokumente (GUELTIGE_DOKUMENTE): Zeilenverweise auf eigenen Code, genannte Repository-Pfade, die es nicht
      gibt, Verweise auf Dateien außerhalb von git, genannte Funktionen modul.funktion, die es nicht gibt.
  A6  überholte Aussagen (Tabelle UEBERHOLT) in den gültigen Dokumenten, den Sprachkatalogen und in Docstrings und
      Kommentaren des Codes; Hinweis zum Nachlesen, kein Fehlerurteil.
  A7  Texte des Sprachkatalogs ohne Verwendung, weder wörtlich noch über einen dynamisch gebildeten Schlüssel; die
      dynamischen Präfixe mit ihrer Stelle im Code (``--liste``). Es wird nichts gelöscht.

Die Erkennung arbeitet mit regulären Ausdrücken und einem einfachen HTML-Leser; ihre Grenzen stehen an den Funktionen.
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import re
import subprocess
import sys
import tokenize
from collections import Counter, defaultdict
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALTLASTEN = "scripts/altlasten.json"
STATIC = "web/klimacheck_web/static"
I18N = "web/klimacheck_web/i18n"
SPRACHEN = ("de", "en")

# ------------------------------------------------------------------------------------------------ Grundlagen


@dataclass(frozen=True, order=True)
class Befund:
    pruefung: str
    fundstelle: str
    text: str

    def als_dict(self) -> dict:
        return {"pruefung": self.pruefung, "fundstelle": self.fundstelle, "text": self.text}


class Quellen:
    """Lesezugriff auf ein Repository (oder einen Testbaum). git_dateien: Pfade relativ zu root, die als versioniert
    gelten. Ohne Angabe: ``git ls-files`` und dazu neue, nicht ignorierte Dateien in versionierten Ordnern (das, was ein
    Commit des laufenden Auftrags aufnimmt). Nicht dazu gehören ganz unversionierte Ordner (``docs/handbuch/``),
    ignorierte Dateien und neue Dateien unter den Pfaden von ``docs/veroeffentlichung-ausschluss.txt``
    (``docs/intern/``). Außerhalb eines git-Baums gelten alle Dateien als versioniert."""

    def __init__(self, root: Path = ROOT, git_dateien: set[str] | None = None):
        self.root = Path(root)
        self._texte: dict[str, str] = {}
        if git_dateien is None:
            git_dateien = self._git_dateien()
        self.git = set(git_dateien)
        ordner = set()
        for p in self.git:
            teile = Path(p).parts
            for i in range(1, len(teile)):
                ordner.add("/".join(teile[:i]))
        self.git_ordner = ordner

    def _git_dateien(self) -> set[str]:
        def git(*args) -> list[str]:
            aus = subprocess.run(["git", "-C", str(self.root), *args, "-z"], capture_output=True, check=True)
            return [p for p in aus.stdout.decode("utf-8").split("\0") if p]
        try:
            erfasst = set(git("ls-files"))
            neu = git("ls-files", "--others", "--exclude-standard", "--directory")
        except (OSError, subprocess.CalledProcessError):
            return {str(p.relative_to(self.root)) for p in self.root.rglob("*") if p.is_file()}
        ausschluss = [z.strip() for z in self.text("docs/veroeffentlichung-ausschluss.txt").splitlines()
                      if z.strip() and not z.startswith("#")]
        for p in neu:
            if p.endswith("/"):
                continue                     # ganz unversionierter Ordner
            if any(p == a or (a.endswith("/") and p.startswith(a)) for a in ausschluss):
                continue
            erfasst.add(p)
        return erfasst

    def text(self, rel: str) -> str:
        if rel not in self._texte:
            p = self.root / rel
            self._texte[rel] = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        return self._texte[rel]

    def gibt(self, rel: str) -> bool:
        return (self.root / rel).exists()

    def versioniert(self, rel: str) -> bool:
        rel = rel.rstrip("/")
        return rel in self.git or rel in self.git_ordner

    def ausgeschlossen(self, rel: str) -> bool:
        """Pfad steht in ``docs/veroeffentlichung-ausschluss.txt``. Ob so eine Datei auf dem Rechner liegt, ist Zufall
        (``docs/intern/`` nur auf hal2) und darf das Ergebnis nicht ändern (creu 29.12.2026)."""
        rel = rel.rstrip("/")
        if not hasattr(self, "_ausschluss"):        # einmal je Lauf zerlegen; A5 fragt jeden genannten Pfad
            zeilen = (z.strip() for z in self.text("docs/veroeffentlichung-ausschluss.txt").splitlines())
            liste = [a for a in zeilen if a and not a.startswith("#")]
            self._ausschluss = ({a.rstrip("/") for a in liste}, tuple(a for a in liste if a.endswith("/")))
        genau, ordner = self._ausschluss
        return rel in genau or rel.startswith(ordner)

    def dateien(self, muster: str) -> list[str]:
        """Versionierte Dateien nach glob-Muster (relativ zu root), sortiert."""
        return sorted(p for p in self.git if Path(p).match(muster) or _glob_passt(p, muster))

    def katalog(self, sprache: str) -> dict:
        t = self.text(f"{I18N}/{sprache}.json")
        return json.loads(t) if t else {}


def _glob_passt(pfad: str, muster: str) -> bool:
    if "**" not in muster:
        return False
    rx = re.escape(muster).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
    return re.fullmatch(rx, pfad) is not None


def vergleichen(befunde: list[Befund], altlasten: list[dict]) -> tuple[list[Befund], list[Befund]]:
    """(neu, erledigt): neu = Befund nicht in der Liste, erledigt = Listeneintrag ohne Befund."""
    ist = set(befunde)
    soll = {Befund(a["pruefung"], a["fundstelle"], a["text"]) for a in altlasten}
    return sorted(ist - soll), sorted(soll - ist)


def altlasten_lesen(root: Path = ROOT) -> list[dict]:
    p = Path(root) / ALTLASTEN
    if not p.is_file():
        return []
    return json.loads(p.read_text(encoding="utf-8"))["befunde"]


def altlasten_text(befunde: list[Befund]) -> str:
    kopf = ("Altlastenliste von scripts/pruefe_aktualitaet.py (Stufe 1, creu 24.12.2026). Nur kürzen: erledigte "
            "Einträge streichen. Neu schreiben (--schreiben) nur mit Freigabe von creu.")
    return json.dumps({"hinweis": kopf, "befunde": [b.als_dict() for b in sorted(set(befunde))]},
                      ensure_ascii=False, indent=1) + "\n"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _ausschnitt(text: str, a: int, b: int, rand: int = 40) -> str:
    s = _norm(text[max(0, a - rand):min(len(text), b + rand)])
    return s[:160]


# ------------------------------------------------------------------------------------------------ A1 i-Knöpfe

SEITEN = ("index.html", "admin.html", "unterricht.html", "beobachtungen.html", "werkzeuge.html")
OHNE_EINGABE = {"hidden", "submit", "button", "reset", "image"}   # Knöpfe und Unsichtbares sind keine Eingabe
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

# Ausnahmen ohne Bedarf (Fundstelle wie in der Ausgabe → Grund). Sie zählen nicht als Altlast; eine Ausnahme ohne
# zugehörige Eingabe meldet die Prüfung als Befund.
AUSNAHMEN_A1: dict[str, str] = {
    "web/klimacheck_web/static/index.html: input#hilfeknoepfe": "reine Anzeigeoption (Hilfeknöpfe ein/aus)",
    "web/klimacheck_web/static/index.html: input#vektordatei": "Datei wählen",
    "web/klimacheck_web/static/index.html: input#szimport": "Datei wählen",
    "web/klimacheck_web/static/index.html: input#planhoch": "Datei wählen",
    "web/klimacheck_web/static/index.html: input[name=csvdatei]": "Datei wählen",
    "web/klimacheck_web/static/index.html: input[name=trydatei]": "Datei wählen",
    "web/klimacheck_web/static/index.html: input#szname": "reiner Name (Zeichenregel steht im Platzhalter)",
    "web/klimacheck_web/static/index.html: input#antriebname": "reiner Name",
    "web/klimacheck_web/static/index.html: onclick: input #pjname": "reiner Name",
    "web/klimacheck_web/static/index.html: onclick: input #pjtitel": "reiner Name",
    "web/klimacheck_web/static/index.html: input#laufsuche": "Suche",
    "web/klimacheck_web/static/index.html: input#kartenwerte_an": "reine Anzeigeoption (Werte am Zeiger)",
    "web/klimacheck_web/static/index.html: input#plandeck": "reine Anzeigeoption (Deckkraft)",
    "web/klimacheck_web/static/index.html: input#kopplung": "reine Anzeigeoption (Karten koppeln)",
    "web/klimacheck_web/static/index.html: input#schnittvegetation": "reine Anzeigeoption (Vegetation anzeigen)",
    "web/klimacheck_web/static/index.html: input#ezeit": "reine Anzeigeoption (Uhrzeit der Karte)",
    "web/klimacheck_web/static/index.html: select#laufansicht": "reine Anzeigeoption (Übersicht der Läufe)",
    "web/klimacheck_web/static/index.html: select#logdatei": "reine Anzeigeoption (Wahl der Protokolldatei)",
    "web/klimacheck_web/static/index.html: select#profilart": "reine Anzeigeoption (Grafik oder Tabelle)",
    "web/klimacheck_web/static/index.html: select#mpart": "reine Anzeigeoption (Grafik oder Tabelle)",
    "web/klimacheck_web/static/index.html: select#mpzeige": "reine Anzeigeoption (mit oder ohne Vergleich)",
    "web/klimacheck_web/static/index.html: select#eskala": "reine Anzeigeoption (Farbskala)",
    "web/klimacheck_web/static/admin.html: input#passwort": "Anmeldung",
    "web/klimacheck_web/static/admin.html: input#baumsuche": "Suche",
    "web/klimacheck_web/static/admin.html: input#upload": "Datei wählen",
    "web/klimacheck_web/static/admin.html: input#neu_titel": "reiner Name",
    "web/klimacheck_web/static/admin.html: input#pv_neu_titel": "reiner Name",
    "web/klimacheck_web/static/admin.html: input#titel": "reiner Name",
    "web/klimacheck_web/static/admin.html: input#news_titel": "reiner Name",
    "web/klimacheck_web/static/admin.html: select#pipeline_domain": "reine Anzeigeoption (Filter)",
    "web/klimacheck_web/static/admin.html: select#pipeline_zweck": "reine Anzeigeoption (Filter)",
    "web/klimacheck_web/static/admin.html: select#pipeline_inhalt": "reine Anzeigeoption (Filter)",
    "web/klimacheck_web/static/admin.html: input#pipeline_archiv": "reine Anzeigeoption (Abgeschlossene anzeigen)",
    "web/klimacheck_web/static/admin.html: select#verlauf_nutzer": "reine Anzeigeoption (Filter des Verlaufs)",
    "web/klimacheck_web/static/admin.html: input#verlauf_von": "reine Anzeigeoption (Filter des Verlaufs)",
    "web/klimacheck_web/static/admin.html: input#verlauf_bis": "reine Anzeigeoption (Filter des Verlaufs)",
    "web/klimacheck_web/static/unterricht.html: input#kurs-titel": "reiner Name",
    "web/klimacheck_web/static/beobachtungen.html: input#obs-datei": "Datei wählen",
    "web/klimacheck_web/static/werkzeuge.html: input#filter": "Suche",
    "web/klimacheck_web/static/fallformular.js: onchange: input #assistent-titel": "reiner Name",
    "web/klimacheck_web/static/kartenwerte.js: kopieren: textarea var t": "unsichtbares Hilfsfeld zum Kopieren",
    "web/klimacheck_web/static/sprache.js: auswahl: select var s": "reine Anzeigeoption (Sprache)",
    "web/klimacheck_web/static/kartenfenster.js: grossSichtbar: input var w": "reine Anzeigeoption (Werte am Zeiger)",
    "web/klimacheck_web/static/materialeditor.js: baue: input var filter": "Suche",
    "web/klimacheck_web/static/lernpfade.js: fileChooser: input var input": "Datei wählen",
}


class _Seite(HTMLParser):
    """Liest Eingaben, i-Knöpfe und eingebettete Skripte einer Seite. Merkt sich je Element die offenen Vorfahren."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stapel: list[int] = []
        self.knoten: list[dict] = []
        self.skripte: list[str] = []
        self._skript: list[str] | None = None
        self.labels: dict[int, dict] = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        n = {"nr": len(self.knoten), "tag": tag, "a": a, "vorfahren": list(self.stapel), "text": ""}
        self.knoten.append(n)
        if tag == "script":
            self._skript = []
        if tag not in VOID:
            self.stapel.append(n["nr"])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stapel and self.knoten[self.stapel[-1]]["tag"] == tag:
            self.stapel.pop()

    def handle_endtag(self, tag):
        if tag == "script" and self._skript is not None:
            self.skripte.append("".join(self._skript))
            self._skript = None
        for i in range(len(self.stapel) - 1, -1, -1):
            if self.knoten[self.stapel[i]]["tag"] == tag:
                del self.stapel[i:]
                break

    def handle_data(self, data):
        if self._skript is not None:
            self._skript.append(data)
            return
        for nr in self.stapel[-3:]:
            self.knoten[nr]["text"] += data


def _ist_iknopf(n: dict) -> bool:
    a = n["a"]
    return n["tag"] in ("button", "a", "span") and ("data-erkl" in a or "ibtn" in (a.get("class") or "").split())


def _kennung_html(n: dict, knoten: list[dict]) -> str:
    a = n["a"]
    if a.get("id"):
        return f"{n['tag']}#{a['id']}"
    if a.get("name"):
        return f"{n['tag']}[name={a['name']}]"
    for k in ("data-i18n-title", "data-i18n-placeholder", "data-i18n-aria-label"):
        if a.get(k):
            return f"{n['tag']}[{k}={a[k]}]"
    for v in reversed(n["vorfahren"]):
        if knoten[v]["tag"] == "label":
            sp = [k for k in knoten if k["nr"] > v and v in k["vorfahren"] and k["a"].get("data-i18n")]
            if sp:
                return f"{n['tag']} in label {sp[0]['a']['data-i18n']}"
    anker = next((knoten[v]["a"]["id"] for v in reversed(n["vorfahren"]) if knoten[v]["a"].get("id")), "Seite")
    return f"{n['tag']} in #{anker}"


def _param_hilfe(text: str) -> bool:
    """Die Seite bringt i-Knöpfe aus parameter.json an: parameterHilfe() (Hauptseite) oder static/hilfeknopf.js."""
    return "parameterHilfe" in text or "/hilfeknopf.js" in text


def _html_eingaben(rel: str, text: str, parameter: set[str]) -> list[tuple[str, bool]]:
    """(Kennung, hat i-Knopf) je Eingabe im Markup einer Seite. Zuordnung eines i-Knopfs: gleiches label; sonst gleiche
    Elternebene, dort die nächste vorausgehende (ersatzweise folgende) Eingabe; data-erkl="?id" mit id der Eingabe;
    parameterHilfe() der Seite für ids aus parameter.json; Radioknöpfe gleichen Namens teilen den Knopf."""
    s = _Seite()
    s.feed(text)
    k = s.knoten
    eingaben = [n for n in k if n["tag"] in ("input", "select", "textarea")
                and (n["a"].get("type") or "").lower() not in OHNE_EINGABE]
    mit = set()
    param_hilfe = _param_hilfe(text)
    for n in eingaben:
        i = n["a"].get("id")
        if param_hilfe and ((i and i in parameter) or n["a"].get("data-hilfe") in parameter):
            mit.add(n["nr"])
    knoepfe = [n for n in k if _ist_iknopf(n)]
    for b in knoepfe:
        ziel = re.sub(r"^[?@=]", "", b["a"].get("data-erkl") or "")
        treffer = [n for n in eingaben if ziel and n["a"].get("id") == ziel]
        if not treffer:
            label = next((v for v in reversed(b["vorfahren"]) if k[v]["tag"] == "label"), None)
            if label is not None:
                treffer = [n for n in eingaben if label in n["vorfahren"]]
                if not treffer and k[label]["a"].get("for"):
                    treffer = [n for n in eingaben if n["a"].get("id") == k[label]["a"]["for"]]
        if not treffer:
            eltern = b["vorfahren"][-1] if b["vorfahren"] else None
            gleich = [n for n in eingaben if (n["vorfahren"][-1] if n["vorfahren"] else None) == eltern
                      or (eltern is not None and eltern in n["vorfahren"][-2:])]
            vor = [n for n in gleich if n["nr"] < b["nr"]]
            treffer = [vor[-1]] if vor else ([min(gleich, key=lambda n: n["nr"])] if gleich else [])
            # Label davor mit for=… im selben Elternelement
            if not treffer:
                for lab in (n for n in k if n["tag"] == "label" and n["vorfahren"] and n["vorfahren"][-1] == eltern
                            and n["a"].get("for")):
                    treffer = [n for n in eingaben if n["a"].get("id") == lab["a"]["for"]]
        mit.update(n["nr"] for n in treffer)
    gruppe = Counter((n["a"].get("type"), n["a"].get("name")) for n in eingaben
                     if n["a"].get("type") in ("radio", "checkbox") and n["a"].get("name"))
    gruppe = {k for k, z in gruppe.items() if k[0] == "radio" or z > 1}   # Radios und Kästchen gleichen Namens
    namen = {(n["a"].get("type"), n["a"].get("name")) for n in eingaben if n["nr"] in mit}
    for n in eingaben:
        k = (n["a"].get("type"), n["a"].get("name"))
        if k in gruppe and k in namen:
            mit.add(n["nr"])
    aus, gesehen = [], Counter()
    for n in eingaben:
        k = (n["a"].get("type"), n["a"].get("name"))
        if k in gruppe:
            kenn = f"input[{k[0]} name={k[1]}]"
            if gesehen[kenn]:
                continue
        else:
            kenn = _kennung_html(n, k)
        gesehen[kenn] += 1
        if gesehen[kenn] > 1:
            kenn = f"{kenn} ({gesehen[kenn]})"
        aus.append((kenn, n["nr"] in mit))
    return aus, s.skripte


FUNKTION_JS = re.compile(r"function\s+([A-Za-z_$][\w$]*)\s*\(|([A-Za-z_$][\w$]*)\s*[:=]\s*(?:async\s*)?"
                         r"(?:function\b|\([^()]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)")
# Erzeugerfunktionen der Oberflächen-Skripte: el(), element(), neu(), node(), F() und document.createElement()
ERZEUGT_JS = re.compile(r"(?:\b(?:el|E|F|element|neu|node)\(|(?:\bdocument)?\.createElement\()(?P<args>[^(),;]{0,40}?)['\"](?P<tag>input|select|textarea)['\"]")
VORLAGE_JS = re.compile(r"<(?P<tag>input|select|textarea)\b(?P<attr>[^>]*)>")


def _funktionen(src: str) -> list[tuple[int, str]]:
    return [(m.start(), m.group(1) or m.group(2)) for m in FUNKTION_JS.finditer(src)]


def _abschnitt(funcs: list[tuple[int, str]], pos: int, ende: int) -> tuple[str, int, int]:
    """Name und Bereich der Funktion, in der pos liegt (flach: bis zum nächsten Funktionsbeginn)."""
    name, a, b = "(oben)", 0, ende
    for i, (p, n) in enumerate(funcs):
        if p <= pos:
            name, a = n, p
            b = funcs[i + 1][0] if i + 1 < len(funcs) else ende
        else:
            break
    return name, a, b


def _js_eingaben(rel: str, src: str, parameter: set[str], param_hilfe: bool) -> list[tuple[str, bool]]:
    """(Kennung, hat i-Knopf) je in JavaScript erzeugter Eingabe: el('input'), document.createElement('select') und
    Vorlagen mit <input …>. Mit i-Knopf: Variable geht in derselben Funktion an feldRahmen(); in derselben Zeile ein
    i-Knopf (class ibtn, data-erkl); id aus parameter.json, wenn die Seite parameterHilfe() aufruft."""
    funcs = _funktionen(src)
    aus, gesehen = [], Counter()
    funde = []
    for m in ERZEUGT_JS.finditer(src):
        funde.append((m.start(), m.group("tag"), ""))
    for m in VORLAGE_JS.finditer(src):
        attr = m.group("attr")
        typ = re.search(r"type=[\"']?(\w+)", attr)
        if typ and typ.group(1).lower() in OHNE_EINGABE:
            continue
        funde.append((m.start(), m.group("tag"), attr))
    for pos, tag, attr in sorted(funde):
        name, a, b = _abschnitt(funcs, pos, len(src))
        zeile_a, zeile_b = src.rfind("\n", 0, pos) + 1, src.find("\n", pos)
        zeile = src[zeile_a:zeile_b if zeile_b >= 0 else len(src)]
        vor = src[max(a, pos - 80):pos]
        var = re.search(r"([A-Za-z_$][\w$]*)\s*=\s*(?:new\s+)?$", vor)
        var = var.group(1) if var else None
        ident = re.search(r"\bid=[\"']([\w\-]+)[\"']", attr)
        ident = ident.group(1) if ident else None
        nebenname = re.search(r"\b(name|data-i18n-title|data-i18n-placeholder|data-k|data-feld)=[\"']([\w\-.]+)[\"']", attr)
        if ident is None and nebenname:
            ident_neben = f"[{nebenname.group(1)}={nebenname.group(2)}]"
        else:
            ident_neben = None
        if var and ident is None:
            m_id = re.search(re.escape(var) + r"\.id\s*=\s*['\"]([\w\-]+)['\"]", src[pos:b])
            ident = m_id.group(1) if m_id else None
        hat = False
        if var and re.search(r"feldRahmen\(\s*" + re.escape(var) + r"\b", src[a:b]):
            hat = True
        if re.search(r"class=[\"'][^\"']*\bibtn\b|className\s*=\s*['\"][^'\"]*\bibtn\b|data-erkl", zeile):
            hat = True
        if ident and param_hilfe and ident in parameter:
            hat = True
        param = re.search(r"\bdata-hilfe=[\"']([\w\-]+)[\"']", attr)     # Vorlagen: data-hilfe (hilfeknopf.js)
        if param and param_hilfe and param.group(1) in parameter:
            hat = True
        beschr = f"#{ident}" if ident else (f"var {var}" if var else (f"Vorlage {ident_neben}" if ident_neben else "Vorlage"))
        kenn = f"{name}: {tag} {beschr}"
        gesehen[kenn] += 1
        if gesehen[kenn] > 1:
            kenn = f"{kenn} ({gesehen[kenn]})"
        aus.append((kenn, hat))
    return aus


def pruefe_a1(q: Quellen) -> list[Befund]:
    """Eingaben ohne i-Knopf auf den Seiten SEITEN und in den Skripten unter static/."""
    parameter = set(json.loads(q.text("web/klimacheck_web/parameter.json") or '{"felder":{}}')["felder"])
    befunde = []
    for seite in SEITEN:
        rel = f"{STATIC}/{seite}"
        text = q.text(rel)
        if not text:
            continue
        eingaben, skripte = _html_eingaben(rel, text, parameter)
        ph = _param_hilfe(text)
        for nr, src in enumerate(skripte):
            eingaben += _js_eingaben(rel, src, parameter, ph)
        for kenn, hat in eingaben:
            stelle = f"{rel}: {kenn}"
            if not hat and stelle not in AUSNAHMEN_A1:
                befunde.append(Befund("A1", stelle, "Eingabe ohne i-Knopf"))
    for rel in q.dateien(f"{STATIC}/*.js"):
        for kenn, hat in _js_eingaben(rel, q.text(rel), parameter, False):
            stelle = f"{rel}: {kenn}"
            if not hat and stelle not in AUSNAHMEN_A1:
                befunde.append(Befund("A1", stelle, "Eingabe ohne i-Knopf"))
    alle = {f"{rel}: {kenn}" for rel, e in eingaben_a1(q).items() for kenn, _ in e}
    for stelle in sorted(set(AUSNAHMEN_A1) - alle):
        if q.gibt(stelle.split(": ", 1)[0]):
            befunde.append(Befund("A1", stelle, "Ausnahme ohne Eingabe (aus AUSNAHMEN_A1 streichen)"))
    return befunde


def eingaben_a1(q: Quellen) -> dict[str, list[tuple[str, bool]]]:
    """Alle Eingaben je Datei mit i-Knopf ja/nein (für den Bericht)."""
    parameter = set(json.loads(q.text("web/klimacheck_web/parameter.json") or '{"felder":{}}')["felder"])
    aus = {}
    for seite in SEITEN:
        rel = f"{STATIC}/{seite}"
        text = q.text(rel)
        if text:
            e, skripte = _html_eingaben(rel, text, parameter)
            for src in skripte:
                e += _js_eingaben(rel, src, parameter, _param_hilfe(text))
            aus[rel] = e
    for rel in q.dateien(f"{STATIC}/*.js"):
        aus[rel] = _js_eingaben(rel, q.text(rel), parameter, False)
    return aus


# ------------------------------------------------------------------------------------------------ A2 Feldtexte


def _js_objekt(src: str, name: str) -> dict[str, list[str]]:
    """Schlüssel → Liste der Zeichenketten eines flachen Objekts ``const NAME={k:['a','b'],…}`` in JavaScript."""
    m = re.search(r"const\s+" + name + r"\s*=\s*\{", src)
    if not m:
        return {}
    i, tiefe = m.end(), 1
    while i < len(src) and tiefe:
        tiefe += {"{": 1, "}": -1}.get(src[i], 0)
        i += 1
    rumpf = src[m.end():i - 1]
    aus = {}
    for e in re.finditer(r"([A-Za-z_]\w*)\s*:\s*\[([^\]]*)\]", rumpf):
        aus[e.group(1)] = re.findall(r"'([^']*)'", e.group(2))
    return aus


def _feld_schluessel(src: str) -> set[str]:
    """Feldnamen des Fallformulars: FELDER, WETTER und zusätzlich mit feld(…,'name',…) erzeugte."""
    aus = set(_js_objekt(src, "FELDER")) | set(_js_objekt(src, "WETTER"))
    aus |= set(re.findall(r"\bfeld\([^,()]+,\s*'([a-z_]\w*)'", src))
    return aus


def pruefe_a2(q: Quellen) -> list[Befund]:
    kat = {s: q.katalog(s) for s in SPRACHEN}
    befunde = []

    def fehlt(stelle: str, schluessel: list[str]):
        for s in SPRACHEN:
            for k in schluessel:
                if not str(kat[s].get(k) or "").strip():
                    befunde.append(Befund("A2", stelle, f"{k} fehlt oder leer ({s})"))

    par = json.loads(q.text("web/klimacheck_web/parameter.json") or '{"felder":{}}')["felder"]
    genutzt_field = set()
    for fid, p in sorted(par.items()):
        stelle = f"web/klimacheck_web/parameter.json: {fid}"
        for k in ("titel", "text"):
            if not str(p.get(k) or "").strip():
                befunde.append(Befund("A2", stelle, f"{k} leer (parameter.json)"))
        tk = p.get("text_key")
        if not tk:
            befunde.append(Befund("A2", stelle, "text_key fehlt"))
            continue
        genutzt_field.add(tk)
        fehlt(stelle, [tk + ".title", tk + ".text"])
    ff = q.text(f"{STATIC}/fallformular.js")
    felder = _feld_schluessel(ff)
    katalog, zusatz = _js_objekt(ff, "KATALOG"), _js_objekt(ff, "ZUSATZHILFEN")
    genutzt_zusatz = set()
    for key, werte in sorted(katalog.items()):
        stelle = f"{STATIC}/fallformular.js: KATALOG.{key}"
        if key not in felder:
            befunde.append(Befund("A2", stelle, "Katalogeintrag ohne Feld im Formular"))
        genutzt_field.add(werte[0])
        fehlt(stelle, [werte[0] + ".title", werte[0] + ".text"])
    for key, werte in sorted(zusatz.items()):
        stelle = f"{STATIC}/fallformular.js: ZUSATZHILFEN.{key}"
        if key not in felder:
            befunde.append(Befund("A2", stelle, "Zusatzhilfe ohne Feld im Formular"))
        genutzt_zusatz.add(werte[0])
        fehlt(stelle, ["ui.field_title.simulation." + werte[0], "ui.case_form.help." + werte[0]])
    # keine Erklärung ohne Feld: field.<…>.{title,short,text} und ui.case_form.help.<…>
    for k in sorted(kat["de"]):
        m = re.fullmatch(r"(field\.[\w.]+)\.(title|short|text)", k)
        if m and m.group(1) not in genutzt_field:
            befunde.append(Befund("A2", f"{I18N}/de.json: {m.group(1)}.{m.group(2)}", "Erklärung ohne Feld"))
        m = re.fullmatch(r"ui\.case_form\.help\.(\w+)", k)
        if m and m.group(1) not in genutzt_zusatz:
            befunde.append(Befund("A2", f"{I18N}/de.json: {k}", "Erklärung ohne Feld"))
    return befunde


# ------------------------------------------------------------------------------------------------ A3 Knöpfe in der Anleitung

ANLEITUNG = {"de": "docs/web/de/anleitung.md", "en": "docs/web/en/anleitung.md"}
# selbsterklärende Knöpfe (Beschriftung de oder en → Grund)
AUSNAHMEN_A3: dict[str, str] = {
    "×": "Schließzeichen", "✕": "Schließzeichen", "+": "Zoomzeichen", "−": "Zoomzeichen", "-": "Zoomzeichen",
    "Schließen": "selbsterklärend", "Close": "selbsterklärend", "Abbrechen": "selbsterklärend", "Cancel": "selbsterklärend",
    "Speichern": "selbsterklärend", "Save": "selbsterklärend", "OK": "selbsterklärend", "i": "i-Knopf",
}


def _knoepfe_hauptseite(q: Quellen) -> list[tuple[str, str | None, str]]:
    """(Kennung, Katalogschlüssel, Markuptext) je Knopf im Markup der Hauptseite (Dialoge eingeschlossen) und je
    Knopf des Fallformulars mit Katalogschlüssel (knopf(U('…')), F('button','…'))."""
    s = _Seite()
    s.feed(q.text(f"{STATIC}/index.html"))
    aus, gesehen = [], Counter()
    for n in s.knoten:
        if n["tag"] != "button" or _ist_iknopf(n):
            continue
        a = n["a"]
        key = a.get("data-i18n")
        if not key:   # Beschriftung in einem inneren Element (erstes mit data-i18n)
            innen = [k for k in s.knoten if k["nr"] > n["nr"] and n["nr"] in k["vorfahren"] and k["a"].get("data-i18n")]
            key = innen[0]["a"]["data-i18n"] if innen else None
        kenn = f"button#{a['id']}" if a.get("id") else f"button[{key or _norm(n['text'])[:40]}]"
        gesehen[kenn] += 1
        if gesehen[kenn] > 1:
            kenn += f" ({gesehen[kenn]})"
        aus.append((f"{STATIC}/index.html: {kenn}", key, _norm(n["text"])))
    ff = q.text(f"{STATIC}/fallformular.js")
    for m in re.finditer(r"knopf\(\s*U\(\s*'([\w.]+)'\s*,\s*'([^']*)'|F\(\s*'button'\s*,\s*'([\w.]+)'\s*,\s*'([^']*)'", ff):
        key = m.group(1) or ("ui.case_form." + m.group(3))
        aus.append((f"{STATIC}/fallformular.js: button {key}", key, m.group(2) or m.group(4)))
    deutsch = _js_objekt_text(ff, "AKTIONEN")
    for name, key in _js_objekt_text(ff, "AKTIONSTEXTE").items():   # Aktionsknöpfe der Lernpfade (aktionText)
        aus.append((f"{STATIC}/fallformular.js: button {key}", key, deutsch.get(name, "")))
    return aus


def _js_objekt_text(src: str, name: str) -> dict[str, str]:
    """Schlüssel → Zeichenkette eines flachen Objekts ``const NAME={k:'text',…}``."""
    m = re.search(r"\b" + name + r"\s*=\s*\{([^{}]*)\}", src)
    return dict(re.findall(r"([A-Za-z_]\w*)\s*:\s*'([^']*)'", m.group(1))) if m else {}


def _beschriftung(t: str) -> str:
    t = _norm(re.sub(r"<[^>]+>", "", t))
    return t.strip(" :…").strip()


def pruefe_a3(q: Quellen) -> list[Befund]:
    kat = {s: q.katalog(s) for s in SPRACHEN}
    texte = {s: _norm(q.text(p)) for s, p in ANLEITUNG.items()}
    befunde = []
    for kenn, key, roh in _knoepfe_hauptseite(q):
        if _beschriftung(roh) in AUSNAHMEN_A3 or (roh and not re.search(r"\w", roh)):
            continue
        for s in SPRACHEN:
            b = _beschriftung(kat[s].get(key, "") if key else (roh if s == "de" else ""))
            if not b:
                if s == "en" and not key:
                    befunde.append(Befund("A3", kenn, "Knopf ohne Katalogschlüssel (en)"))
                continue
            if b in AUSNAHMEN_A3 or not re.search(r"\w", b):
                continue
            if b not in texte[s]:
                befunde.append(Befund("A3", kenn, f"„{b}“ fehlt in {ANLEITUNG[s]}"))
    return befunde


# ------------------------------------------------------------------------------------------------ A4 Hilfeseiten


def _hilfe_ausgaben() -> dict:
    for pfad in (ROOT, ROOT / "core", ROOT / "web"):
        if str(pfad) not in sys.path:
            sys.path.insert(0, str(pfad))
    from web import hilfe_bauen
    return hilfe_bauen.erzeuge_ausgaben()


def pruefe_a4(q: Quellen, erzeugen=_hilfe_ausgaben) -> list[Befund]:
    """Gebaute Hilfeseiten gleich den Quellen (wie web/hilfe_bauen.py --pruefen)."""
    befunde = []
    for ziel, inhalt in sorted(erzeugen().items()):
        p = Path(ziel)
        rel = str(p.relative_to(q.root)) if p.is_absolute() and q.root in p.parents else str(ziel)
        if not p.is_file() or p.read_bytes() != inhalt:
            befunde.append(Befund("A4", rel, "Hilfeausgabe fehlt oder ist veraltet (web/hilfe_bauen.py)"))
    return befunde


# ------------------------------------------------------------------------------------------------ A5 gültige Dokumente

# Auswahl der gültigen Dokumente (Stufe 4 ergänzt sie)
GUELTIGE_DOKUMENTE = (
    "README.md", "ARCHITECTURE.md", "AGENTS.md", "SCIENCE.md",
    "web/README.md", "core/README.md", "site/README.md", "install/README.md", "validation/README.md",
    "docs/web/**/*.md", "spec/*.md", "docs/werkzeuge.md", "docs/ablage.md", "docs/laufverwaltung*.md",
    "docs/verteilter-betrieb.md", "docs/installations-netz.md", "docs/opendata-abruf.md", "docs/materialdatenbank.md",
    "docs/palm/methode-les-tagesgang.md", "docs/palm/antrieb-wege.md", "docs/palm/eigene-physik.md",
    "docs/palm/begruenung.md", "docs/palm/schattenkontext.md", "docs/palm/burntest.md",
)
EIGENER_CODE = r"py|js|html|sh|css|toml|patch"   # Code; Daten (json, yaml, csv) und PALM-Quelltext zählen nicht
ZEILENVERWEIS = re.compile(
    r"(?P<datei>(?:[\w.\-]+/)*[\w.\-]+\.(?:" + EIGENER_CODE + r"|f90|F90|f))`?"
    r"(?P<sep>:|,?\s*Z\.\s*|,?\s+Zeilen?\s+|\s+line\s+|\s+lines\s+)(?P<z>\d+(?:\s*[–-]\s*\d+)?(?:\s*(?:,|und|and)\s*\d+(?:\s*[–-]\s*\d+)?)*)")
FORTSETZUNG = re.compile(r"`:(\d+(?:\s*[–-]\s*\d+)?)`")
OBERORDNER = ("core", "web", "site", "scripts", "docs", "validation", "install", "spec", "legacy", "tests")
PALM_DOKU = re.compile(r"^docs/content/|^(?:\.{1,2}/)*(?:packages|trunk|SOURCE|UTIL)/")   # Pfade im PALM-Repository
PFAD_BACKTICK = re.compile(r"`((?:\.{1,2}/)*(?:" + "|".join(OBERORDNER) + r")/[^`\s]*)`")
LINK = re.compile(r"\]\(([^)\s]+)\)")
UNVERSIONIERT = re.compile(r"unversioniert|nicht versioniert|nicht committen|unversioned|not versioned|not committed", re.I)
ENTFALLEN = re.compile(r"entf[aä]ll|entfallen|entfernt|gelöscht|archiviert|verschoben|ehemal|früher|vormals|removed|"
                       r"deleted|discontinued|formerly|no longer", re.I)
PLATZHALTER = re.compile(r"[<>*…{}$]|\.\.\.|XXX")
MODULFUNKTION = re.compile(r"`((?:klimacheck_core\.|klimacheck_web\.)?([A-Za-z_]\w*)\.([A-Za-z_]\w*))(?:\(\))?`")
ENDUNGEN = {"py", "json", "md", "csv", "yaml", "yml", "html", "js", "nc", "txt", "tif", "sha256", "zip", "dat", "pdf",
            "svg", "png", "gpkg", "jsonl", "log", "sh", "toml", "f90", "css", "geojson", "qml", "cfg", "ini", "xml",
            "docx", "bib", "lock", "out", "err", "tar", "gz", "npy", "tiff"}


def dokumente(q: Quellen) -> list[str]:
    aus = set()
    for m in GUELTIGE_DOKUMENTE:
        aus.update(q.dateien(m) if any(c in m for c in "*?") else ([m] if m in q.git else []))
    return sorted(aus)


def _module(q: Quellen) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Modulname → definierte Namen (Funktionen, Klassen, Methoden, Konstanten); Klassenname → Methoden."""
    module, klassen = defaultdict(set), defaultdict(set)
    for rel in sorted(q.git):
        if not rel.endswith(".py") or "/tests/" in rel or rel.startswith(("legacy/", "docs/")):
            continue
        t = q.text(rel)
        stamm = Path(rel).stem
        namen = module[stamm]
        klasse = None
        for z in t.splitlines():
            m = re.match(r"(\s*)(?:async\s+)?def\s+(\w+)|(\s*)class\s+(\w+)|(\w+)\s*(?::[^=\n]*)?=(?!=)|(\s+)([A-Z_][A-Z0-9_]*)\s*(?::[^=\n]*)?=(?!=)", z)
            if not m:
                continue
            if m.group(4):
                klasse = m.group(4) if not m.group(3) else klasse
                namen.add(m.group(4))
            elif m.group(2):
                namen.add(m.group(2))
                if m.group(1) and klasse:
                    klassen[klasse].add(m.group(2))
                elif not m.group(1):
                    klasse = None
            elif m.group(5):
                namen.add(m.group(5))
            elif m.group(7):
                namen.add(m.group(7))
                if klasse:
                    klassen[klasse].add(m.group(7))
    return module, klassen


def _datenschluessel(q: Quellen) -> set[str]:
    """Namen, die im Code als Zeichenkette vorkommen ('wind_10m', "protokoll"): Datenfelder statt Funktionen."""
    aus = set()
    for rel in sorted(q.git):
        if rel in (ALTLASTEN, "scripts/pruefe_aktualitaet.py"):
            continue
        if rel.endswith((".py", ".js", ".json")) and not rel.startswith(("legacy/", "docs/")) and "/tests/" not in rel:
            aus.update(re.findall(r"""["']([A-Za-z_]\w*)["']""", q.text(rel)))
    return aus


def pruefe_a5(q: Quellen) -> list[Befund]:
    """Zeilenverweise, fehlende Pfade, Pfade außerhalb von git und unbekannte modul.funktion in den gültigen Dokumenten.
    Grenzen: Ein Name, der im Code als Zeichenkette vorkommt, gilt als Datenfeld (fall.json, Profile) und wird nicht als
    Funktion geprüft; Zeilen, die eine Datei als entfallen, entfernt oder verschoben bezeichnen, sind ausgenommen."""
    befunde = []
    module, klassen = _module(q)
    daten = _datenschluessel(q)
    for doc in dokumente(q):
        text = q.text(doc)
        zeilen = text.splitlines()
        for nr, zeile in enumerate(zeilen):
            umfeld = " ".join(zeilen[max(0, nr - 2):nr + 1])   # Satz kann in der Zeile davor beginnen
            letzte = None
            for m in ZEILENVERWEIS.finditer(zeile):
                letzte = m.group("datei")
                if re.search(r"\.(f90|F90|f)$", letzte) or letzte.startswith("legacy/"):
                    continue          # PALM-Quelltext und eingefrorener Altbestand behalten Zeilen
                sep = m.group("sep").strip()
                sep = ":" if sep in ("", ":") else " " + re.sub(r"^,\s*", "", sep) + " "
                befunde.append(Befund("A5", f"{doc}: {letzte}{sep}{_norm(m.group('z'))}",
                                      "Zeilenverweis auf eigenen Code statt Funktionsname"))
            for m in FORTSETZUNG.finditer(zeile):
                vorher = [v.group("datei") for v in ZEILENVERWEIS.finditer(zeile[:m.start()])]
                datei = vorher[-1] if vorher else letzte
                if datei and not re.search(r"\.(f90|F90|f)$", datei) and not re.search(r"\.f90", zeile[:m.start()].rsplit("`", 3)[0][-80:]):
                    befunde.append(Befund("A5", f"{doc}: {datei} :{_norm(m.group(1))}",
                                          "Zeilenverweis auf eigenen Code statt Funktionsname"))
            pfade = [(m.group(1), "root") for m in PFAD_BACKTICK.finditer(zeile)]
            pfade += [(m.group(1), "doc") for m in LINK.finditer(zeile)]
            for roh, basis in pfade:
                if re.match(r"[a-z][a-z0-9+.-]*:", roh) or roh.startswith("#"):
                    continue
                p = re.split(r"[#?]", roh)[0]
                p = re.sub(r"(:\d+.*|[.,;)]+)$", "", p)
                if not p or PLATZHALTER.search(p) or PALM_DOKU.search(p):
                    continue
                if basis == "doc":
                    try:
                        rel = str(((q.root / doc).parent / p).resolve().relative_to(q.root.resolve()))
                    except ValueError:
                        continue
                else:
                    rel = re.sub(r"^(?:\.{1,2}/)+", "", p).rstrip("/")
                if q.ausgeschlossen(rel):
                    continue              # bewusst nicht veröffentlicht (Ausschlussliste): kein Befund, ob die
                                          # Datei hier liegt oder nicht (öffentliche Kopie, creu 29.12.2026)
                if not q.gibt(rel):
                    if basis == "doc" or ENTFALLEN.search(umfeld) or UNVERSIONIERT.search(umfeld):
                        continue          # Link ins Leere meldet pruefe_dokumentation.py; entfallene und als
                                          # unversioniert bezeichnete Dateien (liegen nur auf einem Rechner) bleiben
                    befunde.append(Befund("A5", f"{doc}: {rel}", "genannter Pfad fehlt im Repository"))
                elif not q.versioniert(rel) and not UNVERSIONIERT.search(umfeld):
                    befunde.append(Befund("A5", f"{doc}: {rel}", "Verweis auf Datei außerhalb von git"))
            for m in MODULFUNKTION.finditer(zeile):
                ganz, mod, name = m.group(1), m.group(2), m.group(3)
                if name.lower() in ENDUNGEN or mod.lower() in ENDUNGEN or name in daten or ENTFALLEN.search(umfeld):
                    continue
                if ganz.startswith(("klimacheck_core.", "klimacheck_web.")):
                    teile = ganz.split(".")
                    if len(teile) == 2:
                        if teile[1] not in module:
                            befunde.append(Befund("A5", f"{doc}: {ganz}", "genanntes Modul gibt es nicht"))
                        continue
                    mod, name = teile[1], teile[2]
                if mod in module:
                    if name not in module[mod]:
                        befunde.append(Befund("A5", f"{doc}: {mod}.{name}", "genannte Funktion gibt es nicht"))
                elif mod in klassen and name not in klassen[mod]:
                    befunde.append(Befund("A5", f"{doc}: {mod}.{name}", "genannte Methode gibt es nicht"))
    return sorted(set(befunde))


# ------------------------------------------------------------------------------------------------ A6 überholte Aussagen

# Überholte Aussagen (A6): (Name, Muster, nur wenn in derselben Zeile ebenfalls, erlaubt wenn in derselben Zeile,
# erlaubte Stellen als glob). Die Erlaubnis gilt für Aussagen über Verlauf und Ablehnung alter Eingaben, Sommerbeispiele
# mit Datum, die Herkunft eines Verfahrens (Simple Forcing) und die dafür vorgesehenen ENVI-met-Dokumente und
# Archivwerkzeuge (Auslagerung in Stufe 5).
SOMMERDATUM = r"\b\d{1,2}\.0?[4-9]\.(?:\d{2,4})?|\b\d{1,2}\.10\."
UEBERHOLT = (
    ("feste Richtung bei LES",
     r"\bLES\b[^.;\n]{0,80}\bfeste[nr]?\s+(?:Wind)?[Rr]ichtung|\bLES\b[^.;\n]{0,80}\bfixed (?:wind )?direction|"
     r"feste[nr]?\s+(?:Wind)?[Rr]ichtung\s+für\s+PALM|[Ff]ür PALM,?\s+(?:wird\s+)?(?:eine|die)\s+feste|"
     r"fixed (?:wind )?direction for PALM|For PALM, a fixed",
     None, r"vorgegeben|ohne (?:jede |gemessene )?Richtung|Reihe ohne|given|without (?:a |any )?direction|Windstille|calm",
     ()),
    ("fest MESZ oder UTC+2", r"\bMESZ\b|\bUTC\s?\+\s?2\b|\bCEST\b", None,
     r"Sommer|summer|Juli|July|Juni|June|August|Liebig|MEZ\b.*MESZ|MESZ.*\bMEZ\b|CET\b.*CEST|CEST.*\bCET\b|"
     + SOMMERDATUM,
     ("core/klimacheck_core/ortszeit.py",)),
    ("Pufferstufe", r"Pufferstufe|[Bb]uffer level|--stufe\b", None,
     r"entf[aä]ll|entfallen|entfernt|alte[nrs]?\b|älter|bis 23\.12|nicht mehr|removed|no longer|\bold\b|older|früher|"
     r"ohne Pufferstufe|abgelehnt|Ablehnung|rejected|Meldung|Kopie|Lesepfad|Vorlage",
     ()),
    ("ENVI-met außerhalb der vorgesehenen Dokumente", r"ENVI-?met", None,
     r"Ausbau|ausgebaut|[Aa]rchiv|Simple Forcing|Vorläufer|\[@|nicht mehr|keine ENVI-met|ENVI-met-frei|ohne ENVI-met|"
     r"Rückst|Wächter|früher|removed|legacy|Legacy",
     ("*envimet*", "docs/envimet-*.md", "**/*envimet*", "**/*envimet*/**", "scripts/materialdatenbank_extrahieren.py",
      "scripts/paket_herkunft_pruefen.py", "scripts/pakete_palm_bodenaufbauten.py")),
    ("Version 0.1 als aktueller Stand",
     r"(?:aktuell|derzeit|heute|jetzig|current)\w*\W+(?:[\w.-]+\W+){0,4}v?0\.1(?:\.\d+)?\b|\b(?:Version|Stand|version)\s+v?0\.1(?:\.\d+)?\b",
     None, r"0\.2|[Kk]atalog|catalog|katalog_v0_1|öffentlich|public|Abgleich|DOI|zenodo", ()),
    ("„nacheinander“ zur Warteschlange", r"nacheinander|one after (?:the )?another|sequentially|in sequence",
     r"Warteschlang|Läuf|\bLauf\b|Batch|queue|\bruns?\b|Abarbeit", None, ("validation/palm/burntest/*",)),
)
CODE_ORDNER = ("core/klimacheck_core/", "web/klimacheck_web/", "web/", "site/gemeinsam/scripts/", "scripts/",
               "validation/palm/", "install/")


def _code_dateien(q: Quellen) -> list[str]:
    aus = []
    for rel in sorted(q.git):
        if not rel.startswith(CODE_ORDNER) or "/tests/" in rel or "/test_" in rel or Path(rel).name.startswith("test_"):
            continue
        if rel.endswith((".py", ".js")) or (rel.endswith(".html") and "/static/" in rel and "hilfe" not in rel):
            aus.append(rel)
    return aus


def _py_kommentare(text: str) -> list[str]:
    """Kommentare und Docstrings einer Python-Datei."""
    aus = []
    try:
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            if t.type == tokenize.COMMENT:
                aus.append(t.string)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    try:
        baum = ast.parse(text)
        for n in ast.walk(baum):
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                d = ast.get_docstring(n, clean=False)
                if d:
                    aus.append(d)
    except SyntaxError:
        pass
    return aus


def _js_kommentare(text: str) -> list[str]:
    """//- und /* */-Kommentare (Näherung: // nicht nach einem Doppelpunkt, also keine URLs)."""
    aus = re.findall(r"/\*.*?\*/", text, re.S)
    aus += re.findall(r"(?<![:\"'\\/])//[^\n]*", re.sub(r"/\*.*?\*/", "", text, flags=re.S))
    return aus


def _erlaubt(rel: str, stellen: tuple) -> bool:
    return any(Path(rel).match(s) or _glob_passt(rel, s) for s in stellen)


def _treffer_a6(rel: str, text: str, befunde: list, praefix: str = ""):
    for name, muster, auch, erlaubt, stellen in UEBERHOLT:
        if _erlaubt(rel, stellen):
            continue
        for m in re.finditer(muster, text):
            za, zb = text.rfind("\n", 0, m.start()) + 1, text.find("\n", m.end())
            zeile = text[za:zb if zb >= 0 else len(text)]
            if auch and not re.search(auch, zeile):
                continue
            if erlaubt and re.search(erlaubt, zeile):
                continue
            befunde.append(Befund("A6", f"{rel}: {praefix}{_ausschnitt(text, m.start(), m.end())}", name))


def pruefe_a6(q: Quellen) -> list[Befund]:
    befunde = []
    for doc in dokumente(q):
        _treffer_a6(doc, q.text(doc), befunde)
    for s in SPRACHEN:
        rel = f"{I18N}/{s}.json"
        for k, v in sorted(q.katalog(s).items()):
            if "envimet" in k.lower():
                continue
            vorher = len(befunde)
            _treffer_a6(rel, str(v), befunde)
            for i in range(vorher, len(befunde)):
                b = befunde[i]
                befunde[i] = Befund("A6", f"{rel}: {k}", b.pruefung and b.text)
    for rel in _code_dateien(q):
        t = q.text(rel)
        teile = _py_kommentare(t) if rel.endswith(".py") else _js_kommentare(t)
        for teil in teile:
            _treffer_a6(rel, teil, befunde)
    return sorted(set(befunde))


# ------------------------------------------------------------------------------------------------ A7 Sprachkatalog

SCHLUESSEL = re.compile(r"[A-Za-z_][\w\-]*(?:\.[\w\-:]+)+")
PRAEFIX_MUSTER = (
    re.compile(r"""['"`]([a-z][\w\-]*(?:\.[\w\-]+)*[._])['"`]\s*\+"""),           # 'a.b.'+x
    re.compile(r"""\bf['"]([a-z][\w\-]*(?:\.[\w\-]+)*[._])\{"""),                 # f"a.b.{x}"
    re.compile(r"""`([a-z][\w\-]*(?:\.[\w\-]+)*[._])\$\{"""),                     # `a.b.${x}`
    re.compile(r"""['"]([a-z][\w\-]*(?:\.[\w\-]+)*[._])%s['"]"""),                # "a.b.%s"
    re.compile(r"""['"]([a-z][\w\-]*(?:\.[\w\-]+)*[._])['"]\s*\.\s*format"""),
    re.compile(r"""['"]([a-z][\w\-]*(?:\.[\w\-]+)+\.)['"]"""),                  # ("section", "ui.recipe_section.", "")
)
# Namensräume, die scripts/seitentexte.py füllt: verwendet wörtlich (data-i18n) oder über den deutschen Text (kcD);
# dass der Präfix im Code steht, bildet keinen Schlüssel.
NICHT_GEBILDET = {"ui.js.", "ui.page."}
SUFFIX_MUSTER = re.compile(r"""\+\s*['"`](\.[\w\-]+(?:\.[\w\-]+)*)['"`]|\}(\.[\w\-]+)['"`]""")


def _code_korpus(q: Quellen) -> list[str]:
    aus = []
    for rel in sorted(q.git):
        if rel.startswith(("legacy/", "docs/")) or "/tests/" in rel or Path(rel).name.startswith("test_"):
            continue
        if rel in (f"{I18N}/de.json", f"{I18N}/en.json", ALTLASTEN):
            continue
        if rel.endswith((".py", ".js", ".html", ".json", ".yaml", ".yml", ".svg", ".sh")) and rel.startswith(
                ("web/", "core/", "site/", "scripts/", "validation/", "install/")):
            if re.search(r"/static/hilfe(_admin)?(\.[a-z]{2})?\.html$", rel):   # gebaute Hilfeseiten, nicht hilfeknopf.js
                continue
            aus.append(rel)
    return aus


def _stelle_py(text: str, pos: int) -> str:
    defs = [(m.start(), m.group(1)) for m in re.finditer(r"^\s*(?:async\s+)?def\s+(\w+)", text, re.M)]
    vor = [n for p, n in defs if p <= pos]
    return vor[-1] if vor else "(Modul)"


def dynamische_praefixe(q: Quellen) -> dict[str, set[str]]:
    """Präfix → Stellen (Datei: Funktion), an denen ein Katalogschlüssel aus dem Präfix und einem Laufzeitwert entsteht."""
    aus = defaultdict(set)
    for rel in _code_korpus(q):
        t = q.text(rel)
        funcs = None if rel.endswith(".py") else _funktionen(t)
        for rx in PRAEFIX_MUSTER:
            for m in rx.finditer(t):
                stelle = _stelle_py(t, m.start()) if funcs is None else _abschnitt(funcs, m.start(), len(t))[0]
                aus[m.group(1)].add(f"{rel}: {stelle}")
    return aus


VORLAGE_MUSTER = (
    re.compile(r"""\bf(["'])([a-z][\w.\-]*\{[^{}"']+\}[\w.\-{}\[\]"']*?)\1"""),       # f"quantity.{wert}.title"
    re.compile(r"""`([a-z][\w.\-]*\$\{[^}`]+\}[\w.\-${}]*)`"""),                    # `ui.x.${k}.title`
)


def dynamische_vorlagen(q: Quellen) -> dict[str, set[str]]:
    """Vorlage (Laufzeitteile als *) → Stellen; Schlüssel aus Text, Laufzeitwert und weiterem Text."""
    aus = defaultdict(set)
    for rel in _code_korpus(q):
        t = q.text(rel)
        funcs = None if rel.endswith(".py") else _funktionen(t)
        for rx in VORLAGE_MUSTER:
            for m in rx.finditer(t):
                roh = m.group(m.lastindex)
                vorlage = re.sub(r"\$?\{[^{}]*\}", "*", roh)
                if "*" not in vorlage or vorlage.startswith("*") or "." not in vorlage:
                    continue
                stelle = _stelle_py(t, m.start()) if funcs is None else _abschnitt(funcs, m.start(), len(t))[0]
                aus[vorlage].add(f"{rel}: {stelle}")
    return aus


def pruefe_a7(q: Quellen) -> list[Befund]:
    kat = q.katalog("de")
    worte, suffixe = set(), set()
    for rel in _code_korpus(q):
        t = q.text(rel)
        worte.update(SCHLUESSEL.findall(t))
        for m in SUFFIX_MUSTER.finditer(t):
            suffixe.add(m.group(1) or m.group(2))
    alle = [p for p in dynamische_praefixe(q) if len(p) > 2 and p not in NICHT_GEBILDET]
    praefixe = [p for p in alle if "." in p.rstrip("._")]            # mehrstufig: alles darunter gilt als gebildet
    oben = [p for p in alle if p.endswith(".") and p not in praefixe]  # Namensraum (t=lambda k: T("bericht."+k))

    vorlagen = [re.compile(r"[\w\-]+".join(re.escape(t) for t in v.split("*"))) for v in dynamische_vorlagen(q)]

    def gebildet(k: str) -> bool:
        if any(k.startswith(p) for p in praefixe) or any(v.fullmatch(k) for v in vorlagen):
            return True
        for p in oben:
            if k.startswith(p):
                rest = k[len(p):]
                if rest in worte or any(rest.startswith(p2) for p2 in alle if p2 != p):
                    return True
        return False
    # Laufzeittexte: kcD('deutscher Text') findet den Schlüssel ui.js.* über den deutschen Wortlaut (sprache.js d(),
    # server.py liefert die Zuordnung); verwendet ist er, wenn der Wortlaut als Zeichenkette im Code steht.
    literale = set()
    for rel in _code_korpus(q):
        if rel.endswith((".js", ".html")):
            literale.update(m.group(2) for m in re.finditer(r"""(['"`])((?:\\.|(?!\1).)*?)\1""", q.text(rel)))
    befunde = []
    for k in sorted(kat):
        if k in worte:
            continue
        if k.startswith("ui.js.") and kat[k] in literale:
            continue
        if gebildet(k):
            continue
        if any(k.endswith(s) and k[:-len(s)] in worte for s in suffixe):
            continue
        befunde.append(Befund("A7", f"{I18N}/de.json: {k}", "Katalogtext ohne Verwendung"))
    return befunde


# ------------------------------------------------------------------------------------------------ Gesamt

PRUEFUNGEN = {"A1": pruefe_a1, "A2": pruefe_a2, "A3": pruefe_a3, "A4": pruefe_a4, "A5": pruefe_a5, "A6": pruefe_a6,
              "A7": pruefe_a7}


def befunde(q: Quellen | None = None) -> list[Befund]:
    q = q or Quellen()
    aus = []
    for f in PRUEFUNGEN.values():
        aus += f(q)
    return sorted(set(aus))


def pruefen(root: Path = ROOT, q: Quellen | None = None) -> list[str]:
    """Meldungen für neue und erledigte Befunde (leer = in Ordnung)."""
    q = q or Quellen(root)
    neu, erledigt = vergleichen(befunde(q), altlasten_lesen(root))
    return ([f"neuer Befund {b.pruefung}: {b.fundstelle}: {b.text}" for b in neu]
            + [f"erledigter Befund {b.pruefung} aus {ALTLASTEN} streichen: {b.fundstelle}: {b.text}" for b in erledigt])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Aktualität von Hilfe und Dokumentation prüfen (Altlastenliste "
                                             f"{ALTLASTEN}; --schreiben nur mit Freigabe von creu)")
    ap.add_argument("--liste", action="store_true", help="Befunde nach Prüfung gezählt, dazu dynamische Präfixe (A7)")
    ap.add_argument("--schreiben", action="store_true", help="Altlastenliste neu erzeugen (Freigabe von creu nötig)")
    a = ap.parse_args(argv)
    q = Quellen()
    alle = befunde(q)
    if a.schreiben:
        (ROOT / ALTLASTEN).write_text(altlasten_text(alle), encoding="utf-8")
        print(f"{ALTLASTEN}: {len(alle)} Befunde geschrieben.")
        return 0
    if a.liste:
        zahl = Counter(b.pruefung for b in alle)
        for p in PRUEFUNGEN:
            print(f"{p}: {zahl.get(p, 0)}")
        for b in alle:
            print(f"{b.pruefung}\t{b.fundstelle}\t{b.text}")
        print("\nDynamische Präfixe und Vorlagen (A7):")
        dyn = defaultdict(set)
        for quelle in (dynamische_praefixe(q), dynamische_vorlagen(q)):
            for p, stellen in quelle.items():
                dyn[p] |= stellen
        for p, stellen in sorted(dyn.items()):
            print(f"  {p}\t" + "; ".join(sorted(stellen)))
        return 0
    neu, erledigt = vergleichen(alle, altlasten_lesen())
    for b in neu:
        print(f"neuer Befund {b.pruefung}: {b.fundstelle}: {b.text}")
    for b in erledigt:
        print(f"erledigter Befund {b.pruefung} aus {ALTLASTEN} streichen: {b.fundstelle}: {b.text}")
    if neu or erledigt:
        return 1
    print(f"Aktualität: {len(alle)} bekannte Befunde, kein neuer, keiner erledigt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
