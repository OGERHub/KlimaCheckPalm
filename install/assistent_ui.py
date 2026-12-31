"""Terminaloberfläche des Installationsassistenten, ohne zusätzliche Pakete."""
from __future__ import annotations

from collections import deque
import json
import os
from pathlib import Path
import sys
import textwrap

from assistent import (AKTIONEN, FELDER, Kontext, Manager, T, bestandspruefung,
                       plan_erzeugen, plan_text)


class Zeilenansicht:
    def waehlen(self, titel, eintraege):
        print('\n+ '+titel+'\n'+'-'*72)
        for i, (_, text) in enumerate(eintraege, 1):
            print(f'{i:2}. {text}')
        try:
            antwort = input(T('choice')+' ').strip()
        except EOFError:
            return None
        if not antwort:
            return None
        try:
            return eintraege[int(antwort)-1][0] if 1 <= int(antwort) <= len(eintraege) else None
        except ValueError:
            return None

    def eingabe(self, titel, vorgabe=''):
        try:
            text = input(titel+(f' [{vorgabe}]' if vorgabe else '')+': ')
            return text or vorgabe
        except EOFError:
            return None

    def zeigen(self, titel, text):
        print('\n'+titel+'\n'+'-'*72+'\n'+text)
        try:
            input(T('continue'))
        except EOFError:
            pass

    def ausgabe(self, text):
        if text is not None:
            print(text, flush=True)

    def stoppen(self):
        return False

    def vertraulich(self, aktion):
        return aktion()


class Bildschirm:
    def __init__(self, fenster):
        import curses
        self.c = curses
        self.f = fenster
        self.log = deque(maxlen=400)
        self.stop = False
        self.f.keypad(True)
        try:
            curses.curs_set(0)
        except curses.error:
            pass

    def malen(self, titel, zeilen, fuss=''):
        self.f.erase()
        h, b = self.f.getmaxyx()
        def zeile(y, text, modus=0):
            try:
                self.f.addnstr(y, 1, str(text).replace('\t', '    '), max(1, b-3), modus)
            except self.c.error:
                pass
        zeile(0, titel, self.c.A_BOLD)
        for i, (text, aktiv) in enumerate(zeilen[:max(0, h-4)], 2):
            zeile(i, text, self.c.A_REVERSE if aktiv else 0)
        zeile(max(1, h-1), fuss)
        self.f.refresh()

    def waehlen(self, titel, eintraege):
        index = 0
        while True:
            h, _ = self.f.getmaxyx()
            anzahl = max(1, h-4)
            start = max(0, min(index-anzahl+1, len(eintraege)-anzahl))
            self.malen(titel, [(str(i+1)+'. '+text, i == index)
                              for i, (_, text) in enumerate(eintraege) if start <= i < start+anzahl], T('navigation'))
            k = self.f.getch()
            if k in (27, ord('q')):
                return None
            if k in (self.c.KEY_UP, ord('k')):
                index = (index-1) % len(eintraege)
            elif k in (self.c.KEY_DOWN, ord('j')):
                index = (index+1) % len(eintraege)
            elif k in (10, 13, self.c.KEY_ENTER):
                return eintraege[index][0]

    def eingabe(self, titel, vorgabe=''):
        wert, position = vorgabe, len(vorgabe)
        self.c.curs_set(1)
        try:
            while True:
                h, b = self.f.getmaxyx()
                if h < 6 or b < 20:
                    raise ValueError(T('terminal_small'))
                breite = b-4
                anfang = max(0, position-breite+1)
                self.malen(titel, [(wert[anfang:anfang+breite], False)], T('input_hint'))
                self.f.move(2, 1+position-anfang)
                self.f.refresh()
                k = self.f.get_wch()
                if k in ('\n', '\r', self.c.KEY_ENTER):
                    return wert
                if k == '\x1b':
                    return None
                if k == self.c.KEY_LEFT:
                    position = max(0, position-1)
                elif k == self.c.KEY_RIGHT:
                    position = min(len(wert), position+1)
                elif k == self.c.KEY_HOME:
                    position = 0
                elif k == self.c.KEY_END:
                    position = len(wert)
                elif k in (self.c.KEY_BACKSPACE, '\x7f', '\b'):
                    if position:
                        wert = wert[:position-1]+wert[position:]
                        position -= 1
                elif k == self.c.KEY_DC:
                    wert = wert[:position]+wert[position+1:]
                elif isinstance(k, str) and k.isprintable():
                    wert = wert[:position]+k+wert[position:]
                    position += len(k)
        finally:
            self.c.curs_set(0)

    def zeigen(self, titel, text):
        index = 0
        while True:
            h, b = self.f.getmaxyx()
            zeilen = [teil for z in str(text).splitlines() for teil in (textwrap.wrap(z, max(10, b-4),
                         replace_whitespace=False, drop_whitespace=False) or [''])]
            self.malen(titel, [(z, False) for z in zeilen[index:]], T('scroll_hint'))
            k = self.f.getch()
            if k in (27, ord('q'), 10, 13):
                return
            if k in (self.c.KEY_DOWN, self.c.KEY_NPAGE):
                index = min(max(0, len(zeilen)-max(1, h-4)), index+(1 if k == self.c.KEY_DOWN else max(1, h-4)))
            elif k in (self.c.KEY_UP, self.c.KEY_PPAGE):
                index = max(0, index-(1 if k == self.c.KEY_UP else max(1, h-4)))

    def ausgabe(self, text):
        if text is not None:
            self.log.append(text)
        h, _ = self.f.getmaxyx()
        self.malen(T('executing'), [(z, False) for z in list(self.log)[-max(1, h-4):]],
                   T('stop_pending') if self.stop else T('stop_hint'))
        self.f.nodelay(True)
        try:
            if self.f.getch() == ord('q'):
                self.stop = True
        finally:
            self.f.nodelay(False)

    def stoppen(self):
        return self.stop

    def vertraulich(self, aktion):
        self.c.def_prog_mode()
        self.c.endwin()
        try:
            return aktion()
        finally:
            self.c.reset_prog_mode()
            self.f.refresh()


def grundeinstellungen(k, ui):
    """Wichtige Parameter vor dem Installationsplan, mit den geladenen Vorgaben."""
    def frage(name):
        alt = k.werte.get(name, '')
        titel = T('field.'+FELDER[name])
        if name == 'KC_ROLLE':
            titel += ' (gesamt / web / rechner)'
        wert = ui.eingabe(titel, alt)
        if wert is None:
            return False
        if wert != alt:
            k.setzen(name, wert)
        return True

    if not frage('KC_ROLLE') or not frage('KC_DATEN'):
        return False
    rolle = k.werte['KC_ROLLE']
    felder = []
    if rolle != 'web':
        felder.append('KC_PALM_ARBEIT')
    felder += ['KC_JOBS', 'KC_BATCHES']
    if rolle != 'web':
        felder.append('KC_KERNE')
    if rolle != 'rechner':
        felder += ['KC_PORT', 'KC_ABARBEITER']
    if rolle != 'gesamt':
        felder.append('KC_KNOTENSCHLUESSEL')
    for name in felder:
        if not frage(name):
            return False
    archiv = ui.eingabe(T('archive_input'), k.archiv)
    if archiv is None:
        return False
    dienst = ui.eingabe(T('service_mode')+' (nein / vorbereiten / starten)', k.dienst)
    if dienst is None:
        return False
    k.archiv, k.dienst = archiv, dienst
    return True


def bedienen(k, ui):
    while True:
        titel = T('title')+' | '+k.werte['KC_ROLLE']+' | '+str(k.umgebung)
        auswahl = ui.waehlen(titel, [(x, T('menu.'+x)) for x in
            ('konfiguration', 'netzablage', 'ssh', 'bestand', 'plan', 'ausfuehren', 'fortsetzen', 'komponenten',
             'pruefungen', 'dienste', 'werkzeuge', 'hinweise', 'ende')])
        try:
            if auswahl in (None, 'ende'):
                return 0
            if auswahl == 'netzablage':
                netzablage_dialog(k,ui)
            elif auswahl == 'ssh':
                ssh_dialog(k,ui)
            elif auswahl == 'konfiguration':
                while True:
                    feld = ui.waehlen(T('menu.konfiguration'),
                        [('GRUNDEINSTELLUNGEN', T('basic_settings'))]+
                        [(name, T('field.'+code)+': '+k.werte.get(name, '')) for name, code in FELDER.items()]+
                        [('PALM_ARCHIV', T('archive_input')+': '+k.archiv),
                         ('DIENST', T('service_mode')+': '+k.dienst),
                         ('PALM_STUFE', T('palm_level_dialog')+': '+(k.werte.get('KC_PALM_STUFE') or 'konservativ'))])
                    if feld is None:
                        break
                    if feld == 'GRUNDEINSTELLUNGEN':
                        grundeinstellungen(k, ui)
                    elif feld == 'PALM_STUFE':
                        palm_stufe_dialog(k, ui)
                    elif feld == 'DIENST':
                        wert = ui.waehlen(T('service_mode'), [(x, T('service.'+x)) for x in ('nein','vorbereiten','starten')])
                        if wert is not None:
                            k.dienst = wert
                    else:
                        alt = k.archiv if feld == 'PALM_ARCHIV' else k.werte.get(feld, '')
                        wert = ui.eingabe(feld, alt)
                        if wert is not None:
                            if feld == 'PALM_ARCHIV':
                                k.archiv = wert
                            else:
                                k.setzen(feld, wert)
            elif auswahl == 'bestand':
                befund = bestandspruefung(k)
                stand = Manager(plan_erzeugen(k)).lesen()
                befund['ablauf'] = {name:stand[name] for name in ('status','aktualisiert','protokoll','schritte') if name in stand}
                ui.zeigen(T('menu.bestand'), json.dumps(befund, ensure_ascii=False, indent=2)+'\n'+T('presence_only'))
            elif auswahl == 'hinweise':
                ui.zeigen(T('menu.hinweise'), T('operating_notes'))
            else:
                fortsetzen = auswahl == 'fortsetzen'
                aktion, ziel, instanz = 'installation', '', '0.2'
                if auswahl == 'ausfuehren' and not grundeinstellungen(k, ui):
                    continue
                if fortsetzen:
                    alt = Manager(plan_erzeugen(k)).lesen()
                    if not alt:
                        raise ValueError(T('no_state'))
                    d = alt['plan']
                    k = Kontext.aus_dokument(d, repo=k.repo)
                    aktion, ziel, instanz = d['aktion'], d['ziel'], d['instanz']
                elif auswahl in ('komponenten', 'pruefungen', 'dienste', 'werkzeuge'):
                    gruppen = {
                        'komponenten': ('systempakete', 'palm_csd', 'palm', 'parallel', 'meteo', 'klimacheck', 'venv'),
                        'pruefungen': ('pruefung', 'vollpruefung', 'rauchtest'),
                        'dienste': ('dienst', 'dienst_status', 'dienst_start', 'dienst_stop', 'dienst_neustart'),
                        'werkzeuge': ('beispiel', 'parallel_instanz', 'archiv', 'adminpasswort', 'sitzung', 'watchdog_paket'),
                    }
                    erlaubt = [x for x in gruppen[auswahl] if not (k.werte['KC_ROLLE']=='web' and x in ('palm','parallel','meteo'))
                               and not (k.werte['KC_ROLLE']!='web' and x == 'palm_csd')
                               and not (k.werte['KC_ROLLE']!='gesamt' and x in ('beispiel','rauchtest'))]
                    aktion = ui.waehlen(T('menu.'+auswahl), [(x, T('step.'+x)) for x in erlaubt])
                    if not aktion:
                        continue
                    if aktion in ('parallel_instanz','archiv','watchdog_paket'):
                        ziel = ui.eingabe(T('destination'))
                        if not ziel:
                            continue
                    if aktion == 'parallel_instanz':
                        instanz = ui.eingabe(T('instance'), '0.2')
                        if not instanz:
                            continue
                plan = plan_erzeugen(k, aktion, ziel, instanz)
                angezeigter_plan = plan.fingerabdruck
                ui.zeigen(T('menu.plan'), plan_text(plan))
                if auswahl == 'plan':
                    continue
                plan.pruefen()
                if os.geteuid() == 0:
                    raise ValueError(T('normal_user'))
                token = T('confirmation_token')
                if ui.eingabe(T('confirm', token=token)) != token:
                    continue
                if plan.fingerabdruck != angezeigter_plan:
                    raise ValueError(T('plan_changed'))
                if isinstance(ui, Bildschirm):
                    ui.stop = False
                    ui.log.clear()
                manager = Manager(plan)
                vertraulich = any(s.vertraulich for s in plan.schritte)
                ausgabe = Zeilenansicht().ausgabe if vertraulich else ui.ausgabe
                tun = lambda: manager.ausfuehren(fortsetzen=fortsetzen, ausgabe=ausgabe, beenden=ui.stoppen)
                rc = ui.vertraulich(tun) if vertraulich else tun()
                ui.zeigen(T('result'), T('return_code', code=rc, path=manager.datei))
        except (ValueError, KeyError, OSError) as e:
            ui.zeigen(T('error_title'), str(e))


def starten(kontext, *, textmodus=False):
    if textmodus:
        return bedienen(kontext, Zeilenansicht())
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError(T('need_terminal'))
    import curses
    return curses.wrapper(lambda f: bedienen(kontext, Bildschirm(f)))


def palm_stufe_dialog(k, ui, abfrage=None):
    """PALM-Übersetzung nach CPU-Stufe (creu 25.12.2026): CPU und Compiler abfragen, nur Angebotenes wählen; eine
    optimierte Stufe erst nach Nennung von CPU, Optionen und Folgen und Eingabe ihres Namens; Vorgabe extra."""
    import sys as _sys
    _sys.path.insert(0, str(k.repo/'core'))
    from klimacheck_core import palm_stufe
    a = abfrage() if abfrage else palm_stufe.abfrage()
    from klimacheck_web import sprachmodul
    text = lambda schluessel, **p: sprachmodul.text(schluessel, p, sprache=sprachmodul.kommandozeilensprache())
    ui.zeigen(T('palm_level_dialog'), palm_stufe.bericht(a, text))
    stufe = ui.waehlen(T('palm_level_dialog'), [(s, s+' ('+palm_stufe.OPTIONEN[s]+')' if palm_stufe.OPTIONEN[s] else s)
                                                 for s in palm_stufe.angeboten(a)])
    if stufe is None:
        return
    if stufe == 'konservativ':
        for name, wert in (('KC_PALM_STUFE', 'konservativ'), ('KC_PALM_STUFE_BESTAETIGT', ''), ('KC_PALM_STUFE_VORGABE', '0')):
            k.setzen(name, wert)
        return
    ui.zeigen(T('palm_level_dialog'), palm_stufe.bestaetigungstext(a, stufe, text))
    if palm_stufe.antwort_lesen(ui.eingabe(text('cli.palm_level.confirm_prompt', level=stufe)) or '') != stufe:   # creu 27.12.2026
        ui.zeigen(T('palm_level_dialog'), text('cli.palm_level.kept_conservative'))
        return
    vorgabe = ui.waehlen(T('palm_level_default_question', level=stufe),
                         [('0', T('palm_level_default.no')), ('1', T('palm_level_default.yes', level=stufe))])
    for name, wert in (('KC_PALM_STUFE', stufe), ('KC_PALM_STUFE_BESTAETIGT', '1'), ('KC_PALM_STUFE_VORGABE', vorgabe or '0')):
        k.setzen(name, wert)


def netzablage_dialog(k,ui):
    from dataclasses import asdict
    import pwd
    from netzablage import (Ablageplan,PFADFELDER,T as N,plandatei,probe,
                           schreiben,zugriff_pruefen)
    if k.werte['KC_ROLLE'] not in ('web','rechner'):
        ui.zeigen(N('title'),N('role'))
        return
    datei=plandatei(k.umgebung)
    if datei.exists():
        plan=Ablageplan.laden(datei)
        werte=asdict(plan)
    else:
        konto=pwd.getpwuid(os.getuid()).pw_name
        werte=dict(pfade={name:k.werte[name] for name in PFADFELDER},speicher='',server='',
                   export=k.werte['KC_DATEN'],clients='',konto_web=konto if k.werte['KC_ROLLE']=='web' else '',
                   konto_rechner=konto if k.werte['KC_ROLLE']=='rechner' else '',uid=str(os.getuid()),gid=str(os.getgid()),technik='')
    while True:
        try:
            action=ui.waehlen(N('title'),[(x,N('menu.'+x)) for x in ('einstellungen','anleitung','speichern','zugriff','probe','zurueck')])
            if action in (None,'zurueck'):
                return
            if action=='einstellungen':
                while True:
                    felder=[(x,N('field.'+x)+': '+str(werte[x])) for x in werte if x!='pfade']
                    felder += [(name,name+': '+werte['pfade'][name]) for name in PFADFELDER]
                    name=ui.waehlen(N('menu.einstellungen'),felder)
                    if name is None:
                        break
                    if name in ('speicher','technik'):
                        optionen=('web','rechner','nas') if name=='speicher' else ('nfs','vorhanden')
                        value=ui.waehlen(N('field.'+name),[(x,N('choice.'+x)) for x in optionen])
                    else:
                        value=ui.eingabe(name,werte['pfade'].get(name,werte.get(name,'')))
                    if value is not None:
                        if name in PFADFELDER:
                            werte['pfade'][name]=value
                        else:
                            werte[name]=value
                continue
            plan=Ablageplan(**werte)
            plan.pruefen()
            if action=='anleitung':
                ui.zeigen(N('menu.anleitung'),plan.anleitung())
            elif action=='speichern':
                ui.zeigen(N('menu.anleitung'),plan.anleitung()+'\n\n'+N('save_notice',path=datei))
                if ui.eingabe(T('confirm',token=T('confirmation_token')))==T('confirmation_token'):
                    # Einstellungen erst prüfen, bevor die bisherige Auswahl ersetzt wird.
                    kandidat=Kontext(k.repo,k.umgebung,k.overrides|plan.pfade,archiv=k.archiv,dienst=k.dienst)
                    kandidat.pruefen()
                    schreiben(datei,plan.dokument())
                    k.__dict__.update(kandidat.__dict__)
                    ui.zeigen(N('title'),N('saved',path=datei))
            elif action=='zugriff':
                ui.zeigen(N('menu.zugriff'),json.dumps(zugriff_pruefen(plan,k.werte['KC_ROLLE']),ensure_ascii=False,indent=2))
            elif action=='probe':
                if not datei.is_file() or Ablageplan.laden(datei).hash!=plan.hash:
                    raise ValueError(N('save_first'))
                optionen=('vorbereiten','web_abschluss') if k.werte['KC_ROLLE']=='web' else ('antworten','rechner_abschluss')
                vorgang=ui.waehlen(N('menu.probe'),[(x,N('probe.'+x)) for x in optionen])
                if vorgang is None:
                    continue
                kennung='' if vorgang=='vorbereiten' else ui.eingabe(N('probe_input'))
                if kennung is None:
                    continue
                ui.zeigen(N('menu.probe'),N('probe_notice',paths='\n'.join(plan.wurzeln())))
                if ui.eingabe(T('confirm',token=T('confirmation_token')))!=T('confirmation_token'):
                    continue
                kennung=probe(plan,vorgang,kennung)
                schreiben(Path(str(k.umgebung)+'.ablage-pruefung.json'),dict(plan=plan.hash,aktion=vorgang,kennung=kennung))
                ui.zeigen(N('menu.probe'),N('probe_result',value=kennung,step=N('probe.'+vorgang)))

        except (ValueError, KeyError, OSError, TypeError) as e:
            ui.zeigen(T('error_title'),str(e))

def ssh_dialog(k,ui):
    from dataclasses import asdict
    from pathlib import Path
    from netzablage import schreiben
    from ssh_vertrauen import SSHPlan,T as S
    datei=Path(str(k.umgebung)+'.ssh-plan.json')
    ordner=k.umgebung.parent/'ssh-klimacheck'
    if datei.exists():
        werte=asdict(SSHPlan.laden(datei))
    else:
        peer='rechner' if k.werte['KC_ROLLE']=='web' else 'web'
        werte=dict(alias='klimacheck-'+peer,host='',port='22',konto='',
                   schluessel=str(Path.home()/'.ssh'/('klimacheck_'+peer)),hostschluessel='',erwartet='')
    ui.zeigen(S('title'),S('intro'))
    while True:
        try:
            action=ui.waehlen(S('title'),[(x,S('menu.'+x)) for x in ('einstellungen','anleitung','vorbereiten','testen','zurueck')])
            if action in (None,'zurueck'):
                return
            if action=='einstellungen':
                while True:
                    name=ui.waehlen(S('menu.einstellungen'),[(x,S('field.'+x)+': '+v) for x,v in werte.items()])
                    if name is None:
                        break
                    value=ui.eingabe(S('field.'+name),werte[name])
                    if value is not None:
                        werte[name]=value
                continue
            plan=SSHPlan(**werte);plan.pruefen()
            if action=='anleitung':
                ui.zeigen(S('menu.anleitung'),plan.anleitung(ordner))
                continue
            ui.zeigen(S('menu.anleitung'),plan.anleitung(ordner))
            if ui.eingabe(T('confirm',token=T('confirmation_token')))!=T('confirmation_token'):
                continue
            if action=='vorbereiten':
                cfg=plan.vorbereiten(ordner)
                schreiben(datei,plan.dokument())
                ui.zeigen(S('title'),S('prepared',path=cfg))
            elif action=='testen':
                ui.zeigen(S('title'),json.dumps(plan.testen(ordner),ensure_ascii=False,indent=2)+'\n'+S('probe_scope'))
        except (ValueError, KeyError, OSError, TypeError) as e:
            ui.zeigen(T('error_title'),str(e))
