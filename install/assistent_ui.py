"""Terminaloberfläche des Installationsassistenten, ohne zusätzliche Pakete."""
from __future__ import annotations

from collections import deque
import json
import os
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


def bedienen(k, ui):
    while True:
        titel = T('title')+' | '+k.werte['KC_ROLLE']+' | '+str(k.umgebung)
        auswahl = ui.waehlen(titel, [(x, T('menu.'+x)) for x in
            ('konfiguration', 'bestand', 'plan', 'ausfuehren', 'fortsetzen', 'komponenten',
             'pruefungen', 'dienste', 'werkzeuge', 'hinweise', 'ende')])
        try:
            if auswahl in (None, 'ende'):
                return 0
            if auswahl == 'konfiguration':
                while True:
                    feld = ui.waehlen(T('menu.konfiguration'),
                        [(name, T('field.'+code)+': '+k.werte.get(name, '')) for name, code in FELDER.items()]+
                        [('PALM_ARCHIV', T('archive_input')+': '+k.archiv),
                         ('DIENST', T('service_mode')+': '+k.dienst)])
                    if feld is None:
                        break
                    if feld == 'DIENST':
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
