"""Feste Texte einer HTML-Seite für die Sprachwahl markieren (Schicht 1) und Übersetzungen übernehmen.

  python3 scripts/seitentexte.py markieren web/klimacheck_web/static/index.html
      setzt data-i18n / data-i18n-title an Blattelementen und title-Attributen des statischen Teils
      (vor dem ersten <script>) und trägt die deutschen Texte in de.json ein. Ausgelassen werden
      Elemente, deren Text oder Tooltip ein Skript der Seite zur Laufzeit setzt, und <option> ohne value.
  python3 scripts/seitentexte.py skript web/klimacheck_web/static/<datei>.js|index.html
      umschließt deutsche Textliterale in Anzeigekontexten (meldung(…), .textContent=, .title=, .placeholder=,
      new Option(…), knopf(…), el('tag',…), confirm(…), alert(…)) mit (globalThis.kcD??String)('…') und trägt
      sie als ui.js.* in de.json ein; bei index.html nur den Skriptteil. Andere Literale bleiben unberührt.
  python3 scripts/seitentexte.py fehlend > fehlend.json
      ui.page.*- und ui.js.*-Schlüssel ohne englischen Text, als JSON {schluessel: deutscher Text} zum Übersetzen.
  python3 scripts/seitentexte.py fehlend --alle
      alle deutschen Schlüssel ohne englischen Text. Statt --alle ist ein Präfix wie permission. möglich.
  python3 scripts/seitentexte.py uebernehmen uebersetzt.json
      englische Texte {schluessel: text} nach en.json übernehmen (Platzhalter müssen gleich sein).
"""
import html as htmlmod
import json
import re
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
I18N = REPO / "web/klimacheck_web/i18n"
PRAEFIX = "ui.page."
JS_PRAEFIX = "ui.js."
KONTEXT = re.compile(r"(meldung\(|\.(?:textContent|innerText|title|placeholder)\s*=\s*|new Option\(|\bknopf\(|\bconfirm\(|\balert\(|\bel\('[a-z0-9]+',\s*)'([^'\\\n]*[A-Za-zÄÖÜäöüß]{3}[^'\\\n]*)'")
HUELLE = "(globalThis.kcD??String)("
LEAF = re.compile(r'<(a|button|label|span|b|h[1-6]|p|summary|option|legend|small|th|td|div|strong|em|li|i)\b([^>]*)>([^<]*[A-Za-zÄÖÜäöüß]{2}[^<]*)</\1>')
TITLE = re.compile(r'\btitle="([^"]*[A-Za-zÄÖÜäöüß]{2}[^"]*)"')


def katalog(name):
    return json.loads((I18N / f"{name}.json").read_text(encoding="utf-8"))


def schreiben(name, daten):
    (I18N / f"{name}.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def slug(text):
    t = unicodedata.normalize("NFKD", text.replace("ß", "ss")).encode("ascii", "ignore").decode().lower()
    return "_".join(re.findall(r"[a-z0-9]+", t)[:5]) or "text"


def laufzeit_ids(skripte):
    muster = r"(?:\$\(|getElementById\()'([A-Za-z0-9_-]+)'\)\??\.(textContent|innerHTML|innerText|title|replaceChildren|append|prepend)\b"
    ids = {"text": set(), "title": set()}
    for name, feld in re.findall(muster, skripte):
        ids["title" if feld == "title" else "text"].add(name)
    return ids


def markieren(pfad):
    quelle = Path(pfad).read_text(encoding="utf-8")
    teil = quelle.index("<script")
    statisch, rest = quelle[:teil], quelle[teil:]
    skripte = rest + "".join(p.read_text(encoding="utf-8") for p in Path(pfad).parent.glob("*.js"))
    dynamisch = laufzeit_ids(skripte)
    de = katalog("de")
    schluessel_fuer = {}

    def key(text, attr):
        ident = re.search(r'\bid="([A-Za-z0-9_-]+)"', attr)
        basis = PRAEFIX + (ident[1].lower().replace("-", "_") if ident else "t_" + slug(text))
        k = basis
        n = 2
        while k in de and de[k] != text:
            k = f"{basis}_{n}"; n += 1
        de[k] = text
        return k

    def blatt(m):
        tag, attr, inhalt = m[1], m[2], m[3]
        text = htmlmod.unescape(inhalt)
        ident = re.search(r'\bid="([A-Za-z0-9_-]+)"', attr)
        if "data-i18n=" in attr or (ident and ident[1] in dynamisch["text"]) or (tag == "option" and "value=" not in attr) \
                or text != text.strip() and not text.strip() or "{" in text:
            return m[0]
        if text.strip() != text:
            return m[0]
        return f'<{tag}{attr} data-i18n="{key(text, attr)}">{inhalt}</{tag}>'

    statisch = LEAF.sub(blatt, statisch)

    def tooltip(m):
        start = statisch.rfind("<", 0, m.start())
        ende = statisch.find(">", m.end())
        element = statisch[start:ende]
        ident = re.search(r'\bid="([A-Za-z0-9_-]+)"', element)
        text = htmlmod.unescape(m[1])
        if "data-i18n-title=" in element or (ident and ident[1] in dynamisch["title"]) or "{" in text:
            return m[0]
        k = key(text, f'id="{ident[1]}_title"' if ident else "")
        return f'{m[0]} data-i18n-title="{k}"'

    statisch = TITLE.sub(tooltip, statisch)
    Path(pfad).write_text(statisch + rest, encoding="utf-8")
    schreiben("de", de)
    print(sum(k.startswith(PRAEFIX) for k in de), "ui.page-Schlüssel in de.json")


def skript(pfad):
    quelle = Path(pfad).read_text(encoding="utf-8")
    teil = quelle.index("<script") if pfad.endswith(".html") else 0
    kopf, code = quelle[:teil], quelle[teil:]
    de = katalog("de")
    vorhanden = {v: k for k, v in de.items() if k.startswith(JS_PRAEFIX)}

    def ersetzen(m):
        text = m[2]
        k = vorhanden.get(text)
        if k is None:
            basis = JS_PRAEFIX + slug(text)
            k, n = basis, 2
            while k in de:
                k = f"{basis}_{n}"; n += 1
            de[k] = vorhanden[text] = text
        return f"{m[1]}{HUELLE}'{text}')"

    neu, anzahl = KONTEXT.subn(ersetzen, code)
    Path(pfad).write_text(kopf + neu, encoding="utf-8")
    schreiben("de", de)
    print(anzahl, "Literale umschlossen in", pfad)


def fehlend(praefixe=(PRAEFIX, JS_PRAEFIX)):
    de, en = katalog("de"), katalog("en")
    print(json.dumps({k: v for k, v in sorted(de.items()) if k.startswith(praefixe) and k not in en},
                     ensure_ascii=False, indent=1))


def uebernehmen(datei):
    sys.path.insert(0, str(REPO / "web"))
    from klimacheck_web.sprachmodul import platzhalter
    de, en = katalog("de"), katalog("en")
    neu = json.loads(Path(datei).read_text(encoding="utf-8"))
    for k, v in neu.items():
        if k not in de:
            raise SystemExit(f"unbekannter Schlüssel: {k}")
        if platzhalter(v) != platzhalter(de[k]):
            raise SystemExit(f"Platzhalter weichen ab: {k}")
        en[k] = v
    schreiben("en", en)
    print(len(neu), "übernommen")


if __name__ == "__main__":
    befehl = sys.argv[1:2]
    if befehl == ["markieren"] and len(sys.argv) == 3:
        markieren(sys.argv[2])
    elif befehl == ["skript"] and len(sys.argv) == 3:
        skript(sys.argv[2])
    elif befehl == ["fehlend"]:
        if len(sys.argv) == 2:
            fehlend()
        elif len(sys.argv) == 3:
            fehlend(("" if sys.argv[2] == "--alle" else sys.argv[2],))
        else:
            raise SystemExit(__doc__)
    elif befehl == ["uebernehmen"] and len(sys.argv) == 3:
        uebernehmen(sys.argv[2])
    else:
        raise SystemExit(__doc__)
