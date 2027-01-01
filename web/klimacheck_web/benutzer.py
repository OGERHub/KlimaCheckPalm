"""Zugangsdatei (KC_BENUTZER) im Zugangsmodell 3: Lesen, atomares Schreiben, Eigentum und Datenschutzhinweise.

Die Administration vergibt Zugänge mit Login und Passwort und ordnet sie ihren Projekten zu
(docs/web/de/zugaenge.md). ``web/starten.sh`` prüft die Datei mit ``startpruefung``.
Eine fehlende, alte oder ungültige Datei führt zum Startabbruch.
Zur Laufzeit sperrt eine fehlende oder ungültige Datei die regulären Zugänge.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from datetime import datetime, timezone

from klimacheck_core.meldungen import Meldung

from . import profile, sprachmodul
from . import zugaenge as za
from .zugang import ANMELDEKOPF

KeinZugang = za.KeinZugang


def datei_pfad() -> Path:
    """Zugangsdatei: KC_BENUTZER, sonst ~/.config/klimacheck/benutzer_profile.json (wie der Installer)."""
    wert = os.environ.get("KC_BENUTZER") or str(Path.home() / ".config/klimacheck/benutzer_profile.json")
    return Path(wert).expanduser()


DATENSCHUTZ = Path(__file__).with_name("static") / "datenschutz.html"


def datenschutz_datei(sprache: str) -> Path:
    """Liefere die Hinweise der Instanz, mit Rückfall auf ihre deutsche Fassung."""
    ordner = os.environ.get("KC_DATENSCHUTZ")
    deutsch = Path(ordner).expanduser() / DATENSCHUTZ.name if ordner else DATENSCHUTZ
    if sprache != sprachmodul.RUECKFALL and sprache in sprachmodul.sprachen():
        uebersetzung = deutsch.with_name(f"datenschutz.{sprache}.html")
        if uebersetzung.is_file():
            return uebersetzung
    return deutsch


def hinweise_fassung() -> str:
    """Alle ausgelieferten Sprachfassungen bestimmen die Kenntnisnahme."""
    pruefsumme = hashlib.sha256()
    for pfad in dict.fromkeys(datenschutz_datei(sprache) for sprache in sprachmodul.sprachen()):
        try:
            pruefsumme.update(hashlib.sha256(pfad.read_bytes()).digest())
        except OSError:
            return "fehlt"
    return pruefsumme.hexdigest()[:16]


def hinweise_eintrag_gueltig(h) -> bool:
    return (isinstance(h, dict) and set(h) == {"fassung", "bestaetigt_utc"}
            and all(isinstance(h[k], str) and 0 < len(h[k]) <= 40 for k in h))


def hinweise_bestaetigt(eintrag: dict) -> bool:
    """Kenntnisnahme der aktuellen Fassung schon gespeichert (einmal je Fassung, nicht bei jeder Anmeldung)."""
    return (eintrag.get("hinweise") or {}).get("fassung") == hinweise_fassung()


def aktuelles_modell(d) -> bool:
    """Nutzerdatei im aktuellen Zugangsmodell (3, docs/web/de/zugaenge.md)?"""
    return isinstance(d, dict) and d.get("version") == za.VERSION


def befund(datei: Path) -> str | None:
    """Prüfung der Zugangsdatei, ohne Inhalte preiszugeben (Fehlertexte der Struktur nennen Logins):
    None oder fehlt|modell1|modell2|ungueltig_json|ungueltig."""
    if not datei.is_file():
        return "fehlt"
    try:
        d = json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return "ungueltig_json"
    if isinstance(d, dict) and "version" not in d and "benutzer" in d:
        return "modell1"
    if isinstance(d, dict) and d.get("version") == 2:
        return "modell2"
    try:
        za.pruefe(d if isinstance(d, dict) else {})
    except Meldung:
        return "ungueltig"
    return None


def startpruefung(argv=None) -> int:
    """Für web/starten.sh: 0, wenn die Zugangsdatei im Zugangsmodell 3 vorliegt; sonst Meldung DE und EN, 2."""
    datei = datei_pfad()
    art = befund(datei)
    if art is None:
        return 0
    for sprache in ("de", "en"):
        print(sprachmodul.text(f"cli.access_file.{art}", {"datei": str(datei)}, sprache), file=sys.stderr)
    return 2


class Benutzer:
    def __init__(self, datei: Path):
        self.datei = datei

    def _lesen(self):
        """Nur das aktuelle Zugangsmodell; eine fehlende Datei ist ein Fehler, kein leerer Bestand (nichts still)."""
        if not self.datei.exists():
            raise za.nutzerdateifehler("Account file missing", "Die Zugangsdatei fehlt")
        try:
            d = json.loads(self.datei.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise za.nutzerdateifehler(str(e)) from e
        if not isinstance(d, dict):
            raise za.nutzerdateifehler("Expected a JSON object")
        return za.pruefe(d)

    def verwalten(self, aktion, q, profile_nach_id, erwartet=None, lernpfade=None):
        """Admin-Aktion im Zugangsmodell; atomar, mit Revisionsprüfung."""
        with profile._sperre:
            d = self._lesen()
            if erwartet is not None and profile.revision(d) != erwartet:
                raise profile.Konfliktmeldung("msg.access.changed_reload", "Zugänge wurden inzwischen geändert; bitte neu laden")
            aus = za.verwalten(d, aktion, q, dict(profile_nach_id), lernpfade=lernpfade)
            self._schreiben(aus["daten"])
            return aus

    def projekt_registrieren(self, akteur, sid, vorlage, titel):
        """Neues eigenes Projekt (Modell 2): Eigentum steht, bevor das Projekt im Katalog erscheint."""
        with profile._sperre:
            d = self._lesen()
            z = za.nach_id(d, akteur["id"])
            if z is None or not za.projekt_anlegen_erlaubt(d, z, vorlage):
                raise KeinZugang("msg.access.template_not_permitted", "Diese Vorlage ist für den Zugang nicht freigegeben")
            za.projekt_eintragen(d, z, sid, vorlage, titel)
            self._schreiben(za.pruefe(d))

    def leerprojekt_registrieren(self, akteur, sid, titel, ablegen):
        """Privates Wurzelprojekt im Register eintragen und das vorbereitete Paket freigeben."""
        with profile._sperre:
            d = self._lesen()
            z = za.nach_id(d, akteur["id"])
            if z is None or not z.get("aktiv", True) or z.get("gast"):
                raise KeinZugang("msg.access.user_access_required", "Aktiver Zugang mit Modellierungsrecht erforderlich")
            za.projekt_eintragen(d, z, sid, None, titel)
            self._schreiben(za.pruefe(d))
            try:
                ablegen()
            except Exception:
                del d["projekte"][sid]
                self._schreiben(d)
                raise

    def projektkopie_registrieren(self, akteur, sid, titel, szenarien, ablegen):
        """Kopie privat dem einladenden Zugang zuordnen; keine fremden Konten übernehmen."""
        import copy
        with profile._sperre:
            d = self._lesen()
            vorher = copy.deepcopy(d)
            z = None if akteur.get("admin") else za.nach_id(d, akteur["id"])
            if not akteur.get("admin") and (z is None or not z.get("aktiv", True) or z.get("gast")):
                raise KeinZugang("msg.access.user_access_required", "Aktiver Zugang mit Modellierungsrecht erforderlich")
            za.projekt_eintragen(d, z, sid, None, titel)
            for name, angaben in szenarien.items():
                d.setdefault("szenarioeigentum", {})[sid + "/" + name] = {
                    **eigentum(akteur), **{k: angaben[k] for k in ("typ", "tags", "archiviert") if k in angaben}}
            self._schreiben(za.pruefe(d))
            try:
                ablegen()
            except BaseException:
                self._schreiben(vorher)
                raise

    def lesen(self):
        with profile._sperre:
            return self._lesen()

    def hinweise_bestaetigen(self, *, zugang_id):
        """Kenntnisnahme der aktuellen Datenschutzhinweise mit Datum am Zugang speichern."""
        eintrag = {"fassung": hinweise_fassung(),
                   "bestaetigt_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        with profile._sperre:
            d = self._lesen()
            z = za.nach_id(d, zugang_id)
            if z is None:
                raise KeinZugang("msg.access.access_not_found", "Zugang nicht gefunden")
            z["hinweise"] = eintrag
            self._schreiben(za.pruefe(d))
        return eintrag

    def szenario_registrieren(self, akteur, projekt, szenario, kopie_von=None, *, typ, tags):
        """Ersteller und private Kopienfreigabe atomar im selben Register speichern."""
        with profile._sperre:
            d = self._lesen()
            if not akteur.get("admin"):
                z = za.nach_id(d, akteur["id"])
                if z is None or not za.szenario_anlegen_erlaubt(d, z, projekt):
                    raise KeinZugang("msg.access.scenario_create_own_project_only",
                                     "Neue Varianten nur in einem Projekt, das man leitet oder in dem man Mitglied ist")
            key = projekt + "/" + szenario
            if key in d.get("szenarioeigentum", {}):
                raise Meldung("msg.access.scenario_creator_exists", "Für dieses Szenario ist bereits ein Ersteller erfasst")
            typ, tags = szenariokennung(typ, tags)
            d.setdefault("szenarioeigentum", {})[key] = {**eigentum(akteur, kopie_von), "typ": typ, "tags": tags}
            self._schreiben(za.pruefe(d))
            return d

    def szenario_freigeben(self, akteur, projekt, szenario, freigegeben):
        """Variante für das Projekt freigeben oder zurücknehmen (Schritt 4, creu 26.12.2026): Ersteller oder
        Projektleitung; andere Mitglieder können sie dann ansehen und kopieren, nie ändern."""
        if type(freigegeben) is not bool:
            raise Meldung("msg.common.boolean_required", "freigegeben: wahr oder falsch", field="ui.scenario.share")
        with profile._sperre:
            d = self._lesen()
            if not akteur.get("admin"):
                z = za.nach_id(d, akteur["id"])
                if z is None or not za.szenario_freigabe_aenderbar(d, z, projekt, szenario):
                    raise profile.Verbotenmeldung("msg.access.scenario_share_own_only",
                                                  "Freigeben kann nur, wer die Variante angelegt hat, oder die Projektleitung")
            elif szenario == "ist":
                raise Meldung("msg.access.scenario_share_baseline", "Das Ist sehen alle Mitglieder ohnehin")
            key = projekt + "/" + szenario
            e = d.setdefault("szenarioeigentum", {}).get(key)
            if e is None:                                   # Altbestand ohne Ersteller (wie archivieren)
                e = d["szenarioeigentum"][key] = eigentum({"id": "altbestand", "kennung": "legacy_unknown"})
            e["freigegeben"] = freigegeben
            self._schreiben(za.pruefe(d))
            return d

    def lauf_registrieren(self, akteur, fall):
        with profile._sperre:
            d = self._lesen()
            if fall not in d.get("laufordnung", {}):
                d.setdefault("laufordnung", {})[fall] = {**eigentum(akteur), "freigegeben": False}
                self._schreiben(za.pruefe(d))

    def archivieren(self, akteur, feld, key, archiviert, sid=None):
        """Archivieren: Ersteller, Projektleitung (Varianten und Läufe ihres Projekts; ``sid`` bei Läufen) und Admin."""
        if feld not in ("szenarioeigentum", "laufordnung") or type(archiviert) is not bool:
            raise Meldung("msg.access.archive_action_invalid", "Ungültige Archivaktion")
        with profile._sperre:
            d = self._lesen()
            e = d.get(feld, {}).get(key)
            leitet = False
            if not akteur["admin"]:
                z = za.nach_id(d, akteur["id"])
                sid = key.split("/", 1)[0] if feld == "szenarioeigentum" else sid
                leitet = bool(z and sid and za.rolle(d, z, sid) == "leitung")
                if (feld == "laufordnung" and not leitet
                        and any(key in p.get("geteilte_laeufe", []) for p in d["projekte"].values())):
                    raise profile.Verbotenmeldung("msg.access.legacy_runs_not_archivable", "Geteilte Läufe bleiben in der Übersicht")
            if not akteur["admin"] and not leitet and (not e or e["ersteller_id"] != akteur["id"]):
                raise profile.Verbotenmeldung("msg.access.archive_own_only", "Nur eigene Arbeiten können archiviert werden")
            if e is None:
                e = eigentum({"id": "altbestand", "kennung": "legacy_unknown"})
                if feld == "laufordnung":
                    e["freigegeben"] = True
                d.setdefault(feld, {})[key] = e
            e["archiviert"] = archiviert
            self._schreiben(za.pruefe(d))
            return d

    def _schreiben(self, d):
        # Aufruf unter profile._sperre; atomar ersetzen.
        text = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
        self.datei.parent.mkdir(parents=True, exist_ok=True)
        name = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.datei.parent,
                                             prefix=self.datei.name + ".", delete=False) as f:
                name = f.name
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            os.replace(name, self.datei)
        finally:
            if name and os.path.exists(name):
                os.unlink(name)


def eigentum(akteur, kopie_von=None):
    return {"ersteller_id": akteur["id"], "ersteller": akteur.get("alias") or akteur["kennung"],
            "erstellt": datetime.now(timezone.utc).isoformat(), "kopie_von": kopie_von, "archiviert": False}


def szenariokennung(typ, tags):
    from klimacheck_core.laufkennzeichnung import pruefen
    typ, tags = pruefen(typ, tags)
    if typ is None or not tags:
        raise Meldung("msg.access.scenario_type_and_tag_required", "Für neue Szenarien sind Typ und mindestens ein Tag erforderlich")
    return typ.casefold(), tags


# Anmeldeseite für die von der Administration vergebenen Zugänge.
SEITE_V2 = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title data-i18n="ui.login.page_title">KlimaCheck – Anmelden</title>
<style>html{min-height:100%;background:#eef3f3 url('/kc_logo.png') center/contain no-repeat fixed}body{font:16px system-ui,sans-serif;max-width:26rem;margin:4rem auto;padding:1.5rem;color:#202d32;background:rgba(255,255,255,.9);border-radius:12px}
input,button{font:inherit;padding:.5rem}input{width:100%;box-sizing:border-box;margin:.6rem 0}input[type=checkbox]{width:auto;margin-right:.5rem}.hinweise{display:block;margin:.8rem 0;line-height:1.5}#m{color:#a8231c}#zuganganfragen,#zugangkopieren{border:0;background:none;color:#23575d;padding:0;text-decoration:underline;cursor:pointer}</style>
</head><body>""" + ANMELDEKOPF + """
<p data-i18n="ui.login.password_prompt">Bitte mit dem Login und Passwort deines Zugangs (persönlich oder Gruppe) anmelden.</p>
<form id="f"><label><span data-i18n="ui.login.login">Login</span> <input id="l" autocomplete="username" autocapitalize="none" spellcheck="false" required></label>
<label><span data-i18n="ui.login.password">Passwort</span> <input id="s" type="password" autocomplete="current-password" required></label>
<p><a href="/datenschutz" target="_blank" rel="noopener" data-i18n="ui.login.privacy">Impressum und Datenschutzhinweise</a> <small data-i18n="ui.login.privacy_once">(einmal bestätigen; erneut nur, wenn sie sich ändern)</small></p>
<div id="hinweisblock" hidden><label class="hinweise"><input id="hinweise" type="checkbox"><span data-i18n="ui.login.privacy_read">Ich habe die Hinweise zur Kenntnis genommen.</span></label></div>
<button data-i18n="ui.login.submit">Anmelden</button></form><p id="m" role="status"></p>
<p><span data-i18n="ui.login.no_access">Noch kein Zugang?</span> <button type="button" id="zuganganfragen" data-i18n="ui.login.request_access">Per E-Mail anfragen</button>.</p>
<details id="zugangkontakt"><summary data-i18n="ui.login.webmail">Webmailer: Adresse anzeigen</summary>
<label><span data-i18n="ui.login.contact_address">E-Mail-Adresse</span><input id="zugangadresse" readonly autocomplete="off" spellcheck="false"></label>
<p><span data-i18n="ui.login.contact_subject">Betreff</span>: <span>klimacheck account anfrage</span></p>
<button type="button" id="zugangkopieren" data-i18n="ui.login.copy_address">Adresse kopieren</button>
<p id="zugangkopiert" role="status"></p></details>
<p><a href="/admin" data-i18n="ui.login.admin">Admin-Anmeldung</a></p>
<script src="/sprache.js"></script><script>
const zugangAdresse=()=>String.fromCharCode(105,110,102,111,64,115,112,97,116,105,97,108,109,111,100,101,108,105,110,103,46,111,114,103);
document.getElementById('zuganganfragen').onclick=()=>{
 location.href='mailto:'+zugangAdresse()+'?subject='+encodeURIComponent('klimacheck account anfrage');
};
document.getElementById('zugangkontakt').ontoggle=()=>{
 if(document.getElementById('zugangkontakt').open)document.getElementById('zugangadresse').value=zugangAdresse();
};
document.getElementById('zugangkopieren').onclick=async()=>{
 const feld=document.getElementById('zugangadresse'),status=document.getElementById('zugangkopiert');
 feld.value=zugangAdresse();
 try{
  await navigator.clipboard.writeText(feld.value);
  status.textContent=globalThis.KCSprache?.t('ui.login.address_copied')||'Adresse kopiert.';
 }catch(e){
  feld.focus();feld.select();
  status.textContent=globalThis.KCSprache?.t('ui.login.copy_address_manual')||'Bitte die angezeigte Adresse markieren und kopieren.';
 }
};
document.getElementById('f').onsubmit=async e=>{e.preventDefault();const m=document.getElementById('m');
try{const r=await fetch('/api/anmelden',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({login:document.getElementById('l').value,schluessel:document.getElementById('s').value,hinweise_gelesen:document.getElementById('hinweise').checked})});
if(r.ok){location.href='/'}else{const d=await r.json();m.textContent=globalThis.KCSprache?.meldung(d,'ui.login.denied','Anmeldung abgelehnt')||(d.detail||'Anmeldung abgelehnt');
 if(r.status===409&&d.hinweise_noetig){const h=document.getElementById('hinweise');document.getElementById('hinweisblock').hidden=false;h.required=true;h.focus()}}}
catch(e){m.textContent=globalThis.KCSprache?.meldung({},'ui.login.offline','Anmeldung nicht erreichbar. Bitte erneut versuchen.')||'Anmeldung nicht erreichbar. Bitte erneut versuchen.'}};</script></body></html>"""


if __name__ == "__main__":
    sys.exit(startpruefung())
