"""Vorgelagerter Vertrag des Fallbaus (spec/fallrezept.md), ohne Modellimport."""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from .laufkennzeichnung import erstellen as kennzeichnen, lesen as kennzeichnung_lesen
from .meldungen import Meldung
from . import palm_parameter

# Vorgaben für Weboberfläche und Server (DECISIONS 21.12., Entscheidung 1; sonne_ab 1,5 nach S0-9, ersetzt 30).
# wasser_temperatur bleibt im Schema, neue Fälle setzen ihn nie (Entscheidung 6).
# stufe: Pufferstufe entfällt als Eingabe (DECISIONS W3, creu 23.12.2026); einzige Stellschraube ist der Faktor
# puffer, Vorgabe 2,0. stufe 1–3 mit puffer None gibt es nur noch in alten Rezepten (Lesepfad, F3).
# utc_versatz: keine Vorgabe (Entscheidung creu 24.12.2026, Ortszeit): vorbereiten bestimmt ihn aus der Zeitzone des
# Standortpakets und dem Lauftag (ortszeit.versatz_fuer_fall); ein Entwurf ohne Angabe trägt None, gespeicherte
# Rezepte immer eine ganze Zahl.
VORGABEN = dict(stufe=None, puffer=2.0, kontext=0.0, hmax=None, tag="2026-07-20", von=9, bis=18,
                utc_versatz=None, sonne_ab=1.5, winddamp=False, modus="les", wasser_temperatur=None,
                ensemble=0, minuten=None, transpiration=True, baeume_weglassen=True, wind_min=None,
                vorlauf_verfahren=None, boden_quelle=None, boden_tief_c=None, boden_begruendung=None,
                richtung_regel="fix", puffer_regel="stufig", pufferart="wind", fft_anpassung=None, fft_unten=None,
                druckloeser=None)
# Rechenfelder, die nach dem ersten Rezeptvertrag hinzukamen: gespeicherte Rezepte ohne sie bleiben lesbar und
# erhalten beim Lesen die Vorgabe (vorlauf_verfahren: DECISIONS 21.12., S0-4; boden_*: Bodenquelle, 22.12.2026;
# richtung_regel/puffer_regel: DECISIONS W2/W3, Block B1 23.12.2026, ohne Angabe genau die Regel, nach der sie
# gebaut wurden: feste Richtung, Puffer stufig).
NACHGETRAGEN = {"vorlauf_verfahren", "boden_quelle", "boden_tief_c", "boden_begruendung", "richtung_regel",
                "puffer_regel", "pufferart", "fft_anpassung", "fft_unten", "druckloeser"}
# Drucklöser der LES (creu 28.12.2026, nur LES): „nach_prozessen“ ist die Vorgabe neuer LES-Rezepte; der Bau setzt
# psolver = 'poisfft_sm' ab DRUCKLOESER_SM_AB Prozessen (palm_prozesse, laufzeit.kerne_fuer_gebiet), sonst 'poisfft',
# und schreibt den Wert ausdrücklich in die Namelist (fall_bauen.py, druckloeser_waehlen). „poisfft“ tragen Kopien
# alter LES-Rezepte. Ohne Angabe (alte Rezepte, Oberfläche, RANS) keine Zeile: PALM nimmt seine Vorgabe 'poisfft'.
# npex/npey bleiben ungesetzt (poisfft_sm verlangt das, PALM 25.10.1 init_pegrid.f90, PAC0232).
# Im PALM-Expertenmodus wählbar (creu 29.12.2026): automatisch (nach_prozessen, Vorgabe), poisfft, poisfft_sm;
# poisfft_sm verlangt mindestens DRUCKLOESER_SM_MIN Prozesse (PALM 25.10.1 PAC0231), sonst verweigert der Bau.
DRUCKLOESER = ("nach_prozessen", "poisfft", "poisfft_sm")
DRUCKLOESER_SM_AB = 8
DRUCKLOESER_SM_MIN = 4
# Pufferart (creu 25.12.2026, nur LES): „wind“ = Breiten nach dem Wind (puffer_regel stetig, alte Rezepte stufig),
# Vorgabe; „gleichmaessig“ = auf allen vier Seiten N × h_max, N = puffer von 1 bis 6 in Schritten von 0,5, winddamp
# immer eingeschaltet. Alte Rezepte ohne Angabe: „wind“ (NACHGETRAGEN), sie bauen unverändert.
PUFFERARTEN = ("wind", "gleichmaessig")
# N von 0,25 bis 6 in Schritten von 0,25 (Nachtrag „LES schneller“, creu 25.12.2026; vorher 1 bis 6 in 0,5); unter 1
# eine Warnung im Fallbau und in der Vorschau, keine Sperre.
GLEICHMAESSIG_N = (0.25, 6.0, 0.25)            # kleinster, größter Wert, Schritt
GLEICHMAESSIG_WARNUNG_N = 1.0
# Pufferkarten im Fallformular (Auftrag „Ein Formular“, creu 25.12.2026; nur LES, kein Rezeptschlüssel): „literatur“ =
# pufferart wind, „verkleinert“ = pufferart gleichmaessig, je mit den wählbaren Stufen (Faktor N × h_max) und der
# Vorgabe. Die Prüfung des Rezepts bleibt unverändert (pufferart_pruefen, Pufferfaktor 0,25 bis 10): ältere Rezepte
# mit anderen Werten bleiben gültig und behalten sie beim Bearbeiten.
PUFFERKARTEN = {"literatur": {"pufferart": "wind", "stufen": (1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0), "vorgabe": 2.0},
                "verkleinert": {"pufferart": "gleichmaessig",
                                "stufen": tuple(k * 0.25 for k in range(1, 9)), "vorgabe": 1.0}}


# Schmaler Rand der Oberflächenrechnung (creu 25.12.2026, Teil 4a-B; domain.rand_oberflaeche): puffer 0 bei modus
# „oberflaeche“ ist nur die interne Kennung dieser Regel, kein Faktor und kein eigener Schlüssel. Neue Oberflächen-
# rechnungen erhalten sie auf allen Wegen (vorbereiten); alte Oberflächenrezepte mit puffer ab 0,25 bauen unverändert.
PUFFER_RAND = 0.0


def schmaler_rand(r: dict) -> bool:
    """True, wenn ein Rezept (Rechnung) oder ein Fall den schmalen Rand der Oberflächenrechnung verwendet."""
    return r.get("modus") == "oberflaeche" and r.get("puffer") == PUFFER_RAND


def puffer_nach_rechenart(werte: dict, oberflaeche_windpuffer: bool = False) -> dict:
    """Puffer eines neuen Falls nach seiner Rechenart (Teil 4a-B, creu 25.12.2026): Oberfläche immer PUFFER_RAND
    (außer oberflaeche_windpuffer); eine Kopie einer Oberflächenrechnung mit schmalem Rand als LES oder RANS erhält
    die Vorgabe VORGABEN["puffer"] statt der Kennung 0."""
    werte = dict(werte)
    modus = werte.get("modus", VORGABEN["modus"])
    if modus == "oberflaeche" and not oberflaeche_windpuffer:
        werte["puffer"] = PUFFER_RAND
    elif modus != "oberflaeche" and werte.get("puffer") == PUFFER_RAND:
        werte["puffer"] = VORGABEN["puffer"]
    return werte


def pufferkarte(pufferart: str | None) -> str:
    """Karte zur Pufferart eines Rezepts (ohne Angabe: wind, also „literatur“)."""
    return "verkleinert" if pufferart == "gleichmaessig" else "literatur"


def naechste_pufferstufe(pufferart: str | None, faktor) -> float | None:
    """Nächstgrößere Stufe derselben Karte über dem Faktor, None auf oder über der größten Stufe (Knopf „Mit größerem
    Puffer neu anlegen“ an einer abgebrochenen LES)."""
    if faktor is None:
        return None
    groesser = [s for s in PUFFERKARTEN[pufferkarte(pufferart)]["stufen"] if s > float(faktor) + 1e-9]
    return groesser[0] if groesser else None
# FFT-Anpassung (Nachtrag „LES schneller“, creu 25.12.2026, nur LES): „kleiner“ (Vorgabe neuer LES-Rezepte),
# „groesser“, „keine“ (domain.fft_zellen); fft_unten = {"x": k, "y": k} weitere günstige Größen nach unten (nur
# „kleiner“, k ≤ domain.FFT_UNTEN_MAX). Alte Rezepte ohne Angabe: None = Regel bis 25.12.2026 (Vielfaches 8, beim
# stetigen Puffer günstige Länge bis 6 %); sie bauen bytegleich.
from .domain import FFT_ANPASSUNGEN, FFT_UNTEN_MAX  # noqa: E402
# Wind- und Pufferregel (DECISIONS W2/W3, creu 23.12.2026). Nur intern gesetzt: fallrezept.vorbereiten bestimmt sie
# auf allen Wegen (Oberfläche, Kopie, Batch, Direktaufruf) mit wind_regeln aus Rechenart und Reihenkopie; von außen
# nicht setzbar (von_aussen_ablehnen).
# var = Richtung je Stunde (Reihenkopie richtung_fall), fix = eine feste Richtung; stetig = Puffer je Seite aus dem
# Wind (domain.puffer_stetig), stufig = Puffer nach einer Richtung (domain._seiten, Luv/Lee/Seite oder alte Stufe).
RICHTUNG_REGELN = ("var", "fix")
PUFFER_REGELN = ("stetig", "stufig")
REGELFELDER = ("richtung_regel", "puffer_regel")
# Vom Server bestimmt, kein Eingabefeld (Ortszeit, creu 24.12.2026): von außen nur derselbe Wert, ein abweichender
# wird abgelehnt (ortszeit.versatz_fuer_fall); eine Kopie oder Ableitung bestimmt ihn zum eigenen Tag neu.
BESTIMMT = ("utc_versatz",)
# Bodenquelle (DECISIONS S0-5, Projektleiter 22.12.2026): Jahresreihe aus HOSTRADA, TRY oder der Messung, sonst
# Handwert der tiefsten Temperatur mit Begründung. Bei Messreihen Pflicht (Vorauswahl nach Präferenz nur im
# Formular, kein Standardwert im Fallbau); beim Idealtag gilt das Potsdam-Monatsmittel automatisch (boden_quelle muss dann None sein, Prüfung im Fallbau).
BODEN_QUELLEN = ("hostrada", "try", "messung", "handwert")
VORLAUF_VERFAHREN = ("extreme", "wettergang")
# Vorlauf-Luft ohne Angabe im Rezept (None): Vorgabe nach Antriebsart (Projektleiter 21.12.2026, S0-4).
# Messreihe (eingaben.antrieb_reihe, mehrtägig mit wechselndem Tmin) „wettergang“, Idealtag (eingaben.antrieb,
# periodischer Tagesgang) „extreme“. Aufgelöst wird beim Fallbau (fall_bauen.py), weil rechnung() die Eingaben
# nicht kennt; der Fall hält Verfahren und Herkunft fest.
VORLAUF_VORGABE = {"messreihe": "wettergang", "idealtag": "extreme"}


def vorlauf_verfahren(wert, messreihe: bool):
    """(Verfahren, Herkunft): der Rezeptwert, sonst die Vorgabe der Antriebsart."""
    if wert is not None:
        return wert, "rezept"
    return VORLAUF_VORGABE["messreihe" if messreihe else "idealtag"], "vorgabe_antriebsart"


# Mindestwind je Fall und Rechenart (DECISIONS W1, umgesetzt 23.12.2026): Reihen speichern nur den gemessenen Wind;
# der Fall setzt je Stunde wind = max(wind_gemessen, wind_min) beim Einfrieren der Reihe (speicher.fall_vorbereiten,
# antrieb.reihe_ausschnitt). rechnung.wind_min None = Vorgabe der Rechenart; nur mit Messreihe, der Idealtag bleibt
# unverändert. 0,5 m/s = UTCI-Untergrenze (komfort.py, biometeorology_mod.f90); RANS 2 m/s wie bisher.
MINDESTWIND_VORGABE = {"les": 0.0, "oberflaeche": 0.5, "rans": 2.0}


def mindestwind(wert, modus: str):
    """(Mindestwind m/s, Herkunft): der Rezeptwert, sonst die Vorgabe der Rechenart."""
    if wert is not None:
        return float(wert), "rezept"
    return MINDESTWIND_VORGABE[modus], "vorgabe_rechenart"


def mindestwind_les_pruefen(wert, modus: str) -> None:
    """Neue LES-Fälle rechnen immer mit dem gemessenen Wind (DECISIONS W1, Ergänzung F2 vom 23.12.2026): leer und 0
    zulässig, ein Mindestwind über 0 nicht. Nur beim Anlegen eines Falls (speicher.fall_vorbereiten, Direktaufruf
    fall_bauen.py ohne --rezept); vorhandene Rezepte bleiben ladbar und baubar (F3), daher nicht in rechnung,
    laden, pruefen oder mindestwind."""
    if modus == "les" and wert is not None and float(wert) > 0:
        raise Meldung("msg.case_recipe.wind_min_not_for_les", "LES rechnet mit dem gemessenen Wind; Mindestwind nur bei Oberflächenrechnung und RANS")
def wind_angehoben(reihe) -> bool:
    """Wind der eingefrorenen Reihe in mindestens einer Stunde angehoben (wind > wind_gemessen); fehlt
    wind_gemessen, entscheidet wind_min über 0 im Kopf (DECISIONS W1, F2). Vorher speicher._wind_angehoben."""
    prot = json.loads(Path(reihe).read_text(encoding="utf-8"))
    st = prot.get("stunden") or []
    if st and all(h.get("wind_gemessen") is not None for h in st):
        return any(h["wind"] > h["wind_gemessen"] for h in st)
    return (prot.get("wind_min") or 0) > 0


def kopie_les_pruefen(reihe, modus: str) -> None:
    """Jede Kopie eines Rezepts mit Ziel LES (speicher.rezept_kopieren, scripts/fall_ableiten.py; Vierter Nachtrag B1,
    Antwort creu 24.12.2026), vor dem neuen Jobordner: Reihenkopie der Vorlage mit angehobenem Wind (wind_angehoben)
    → msg.case_recipe.copy_les_with_raised_wind (DECISIONS W1, F2), auch aus älteren Vorlagen. Die Kopie behält
    wind_min der Vorlage; mindestwind_les_pruefen gilt nur beim Anlegen neuer Fälle."""
    if modus == "les" and reihe and wind_angehoben(reihe):
        raise Meldung("msg.case_recipe.copy_les_with_raised_wind",
                      "Vorlage mit angehobenem Wind: für LES einen neuen Fall aus der Reihe anlegen")


RANS_MINUTEN = 15
RECHNUNGSFELDER = {
    "stufe": "buffer_level", "puffer": "buffer_factor", "kontext": "context_m", "hmax": "h_max_m",
    "tag": "date", "von": "start_local_h", "bis": "end_local_h", "utc_versatz": "utc_offset_h",
    "sonne_ab": "sun_elevation_min_deg", "winddamp": "winddamp", "ensemble": "ensemble", "modus": "mode",
    "wasser_temperatur": "water_temperature_c", "minuten": "les_duration_min", "transpiration": "transpiration_enabled",
    "baeume_weglassen": "skip_incomplete_trees", "wind_min": "wind_min_ms",
    "vorlauf_verfahren": "spinup_air_method",
    "boden_quelle": "soil_source", "boden_tief_c": "soil_deep_temperature_c", "boden_begruendung": "soil_reason",
    "richtung_regel": "direction_rule", "puffer_regel": "buffer_rule", "pufferart": "buffer_type",
    "fft_anpassung": "fft_adjustment", "fft_unten": "fft_steps_down", "druckloeser": "pressure_solver",
}
EINGABEN = {"paket", "quelle", "szenario", "antrieb", "antrieb_reihe"}
AUSFUEHRUNG = {"palm_arbeit", "palmrun", "palmrun_optionen", "pmeteo_venv"}
ABSCHNITTE = {"Fallrezept": "case_recipe", "rechnung": "simulation", "eingaben": "inputs",
              "projekt": "project", "ausfuehrung": "execution"}
JSON_EINGABEFELDER = {"szenario": "inputs.scenario", "antrieb": "inputs.forcing",
                      "antrieb_reihe": "inputs.forcing_series"}
ZUORDNUNGSFELDER = {"standort_id": "annotations.site_id", "szenario_name": "annotations.scenario_name"}
FALLKENNUNG_MAX = 80
# Ausschließlich Dateien, die standort.lade_paket benutzt; Abwesenheit optionaler Dateien gehört zum Stand.
PAKET_DATEIEN = ("paket.json", "gebaeude_hoehe_m.tif", "boden_code.tif", "herkunft.tif", "gelaende_m.tif",
                 "veg_typ.tif", "veg_hoehe_m.tif", "gebaeude_typ.tif", "gruen_eg.tif", "gruen_og.tif",
                 "gruen_dach.tif", "gruen_dach_art.tif", "wand_code.tif", "dach_code.tif", "veg_lad.tif",
                 "veg_lai.tif", "materialien.json", "pflanzen.json", "baeume.gpkg")
FELDER = {"version", "fall", "jobs", "projekt", "eingaben", "rechnung", "ausgabe", "ausfuehrung",
          "laufkennzeichnung", "notizen", "pruefsummen"}


_REGELMELDUNGEN = {
    "unknown": "msg.case_recipe.wind_rule_unknown",
    "var_requires_continuous_buffer": "msg.case_recipe.wind_rule_var_requires_continuous_buffer",
    "les_only": "msg.case_recipe.wind_rule_les_only",
    "buffer_factor_required": "msg.case_recipe.wind_rule_buffer_factor_required",
    "series_required": "msg.case_recipe.wind_rule_series_required",
    "series_without_hourly_direction": "msg.case_recipe.wind_rule_series_without_hourly_direction",
}


def _regel_meldung(regel: str, wert, grund: str) -> Meldung:
    return Meldung(_REGELMELDUNGEN[grund], f"Unzulässige Wind- oder Pufferregel {regel}={wert!r}: {grund}",
                   field=f"simulation.{RECHNUNGSFELDER[regel]}", value=str(wert))


def _regeln_pruefen(r) -> None:
    """Werte und Kombinationen von richtung_regel/puffer_regel ohne Eingaben (DECISIONS W2/W3, creu 23.12.2026):
    var/stufig ausgeschlossen; var und stetig nur bei LES; stetig nur mit Faktorpuffer (rechnung.puffer)."""
    if r["richtung_regel"] not in RICHTUNG_REGELN:
        raise _regel_meldung("richtung_regel", r["richtung_regel"], "unknown")
    if r["puffer_regel"] not in PUFFER_REGELN:
        raise _regel_meldung("puffer_regel", r["puffer_regel"], "unknown")
    if r["richtung_regel"] == "var" and r["puffer_regel"] == "stufig":
        raise _regel_meldung("richtung_regel", "var", "var_requires_continuous_buffer")
    if r["modus"] != "les" and (r["richtung_regel"] == "var" or r["puffer_regel"] == "stetig"):
        regel = "richtung_regel" if r["richtung_regel"] == "var" else "puffer_regel"
        raise _regel_meldung(regel, r[regel], "les_only")
    if r["puffer_regel"] == "stetig" and r["puffer"] is None:
        raise _regel_meldung("puffer_regel", "stetig", "buffer_factor_required")


def pufferart_pruefen(r) -> None:
    """Pufferart (creu 25.12.2026): „gleichmaessig“ nur bei LES, mit N = puffer von 1 bis 6 in Schritten von 0,5 und
    winddamp eingeschaltet; eine abweichende Angabe wird abgelehnt."""
    art = r["pufferart"]
    if art not in PUFFERARTEN:
        raise Meldung("msg.case_recipe.buffer_type_unknown", f"Pufferart {art!r} unbekannt",
                      field="simulation.buffer_type", value=str(art), allowed=", ".join(PUFFERARTEN))
    if art != "gleichmaessig":
        return
    if r["modus"] != "les":
        raise Meldung("msg.case_recipe.buffer_type_les_only", "Pufferart gleichmäßig nur bei LES",
                      field="simulation.buffer_type", mode=str(r["modus"]))
    unten, oben, schritt = GLEICHMAESSIG_N
    n = r["puffer"]
    if n is None or not unten <= n <= oben or abs(n / schritt - round(n / schritt)) > 1e-9:
        raise Meldung("msg.case_recipe.uniform_buffer_factor_invalid",
                      f"Gleichmäßiger Puffer: N von {unten:g} bis {oben:g} in Schritten von {schritt:g}",
                      field="simulation.buffer_factor", min=unten, max=oben, step=schritt,
                      value=None if n is None else float(n))
    if r["winddamp"] is not True:
        raise Meldung("msg.case_recipe.uniform_buffer_requires_winddamp",
                      "Gleichmäßiger Puffer: winddamp ist immer eingeschaltet", field="simulation.winddamp")


def druckloeser_pruefen(r) -> None:
    """Drucklöser (creu 28.12.2026): nur LES, Werte aus DRUCKLOESER oder ohne Angabe."""
    v = r["druckloeser"]
    if v is not None and (v not in DRUCKLOESER or r["modus"] != "les"):
        raise Meldung("msg.common.value_not_allowed", f"Drucklöser {v!r}: nur bei LES, erlaubt {DRUCKLOESER}",
                      field="simulation.pressure_solver", value=str(v),
                      allowed=", ".join(DRUCKLOESER) if r["modus"] == "les" else "–")


def druckloeser_waehlen(regel, prozesse):
    """psolver für die Namelist: None ohne Angabe (alte Rezepte, Oberfläche, RANS), sonst poisfft oder poisfft_sm."""
    if regel is None:
        return None
    if regel == "poisfft_sm" or (regel == "nach_prozessen" and prozesse is not None and prozesse >= DRUCKLOESER_SM_AB):
        return "poisfft_sm"
    return "poisfft"


def druckloeser_prozesse_pruefen(regel, prozesse) -> None:
    """Ausdrücklich gewählter poisfft_sm (Expertenmodus) mit weniger als DRUCKLOESER_SM_MIN Prozessen oder ohne
    bekannte Prozesszahl: Meldung statt eines Abbruchs von PALM (PAC0231, creu 29.12.2026)."""
    if regel == "poisfft_sm" and (prozesse is None or prozesse < DRUCKLOESER_SM_MIN):
        raise Meldung("msg.case_recipe.pressure_solver_too_few_processes",
                      f"poisfft_sm braucht mindestens {DRUCKLOESER_SM_MIN} Prozesse, dieser Fall rechnet mit "
                      f"{prozesse if prozesse is not None else 'unbekannt vielen'}; automatisch oder poisfft wählen",
                      minimum=DRUCKLOESER_SM_MIN, processes=prozesse if prozesse is not None else "–")


def druckloeser_kopie(alt_rechnung, rechnung_neu):
    """Drucklöser einer Kopie (creu 28.12.2026): die Kopie übernimmt den Löser der Vorlage; eine LES-Vorlage ohne
    Angabe (vor dem 28.12.2026) ergibt ausdrücklich poisfft. Ohne LES keine Angabe. Eine andere mitgegebene Angabe
    bleibt und wird von rechnung() geprüft."""
    modus = rechnung_neu.get("modus", alt_rechnung["modus"])
    v = rechnung_neu.get("druckloeser")
    alt = alt_rechnung.get("druckloeser")
    if modus != "les":
        return None if v == alt else v
    if v is None or v == alt:
        if alt is not None:
            return alt
        return "poisfft" if alt_rechnung["modus"] == "les" else None
    return v


def fft_pruefen(r) -> None:
    """FFT-Anpassung (creu 25.12.2026): nur LES; fft_unten nur mit „kleiner“, je Achse 0 bis FFT_UNTEN_MAX."""
    art, unten = r["fft_anpassung"], r["fft_unten"]
    if art is not None and art not in FFT_ANPASSUNGEN:
        raise Meldung("msg.case_recipe.fft_adjustment_unknown", f"FFT-Anpassung {art!r} unbekannt",
                      field="simulation.fft_adjustment", value=str(art), allowed=", ".join(FFT_ANPASSUNGEN))
    if art is not None and r["modus"] != "les":
        raise Meldung("msg.case_recipe.fft_adjustment_les_only", "FFT-Anpassung nur bei LES",
                      field="simulation.fft_adjustment", mode=str(r["modus"]))
    if unten is None:
        return
    if (not isinstance(unten, dict) or not set(unten) <= {"x", "y"}
            or any(type(v) is not int or not 0 <= v <= FFT_UNTEN_MAX for v in unten.values())):
        raise Meldung("msg.case_recipe.fft_steps_invalid",
                      f"FFT-Anpassung: weitere Größen nach unten je Achse x, y von 0 bis {FFT_UNTEN_MAX}",
                      field="simulation.fft_steps_down", max=FFT_UNTEN_MAX)
    if art != "kleiner" and any(unten.values()):
        raise Meldung("msg.case_recipe.fft_steps_require_smaller",
                      "Weitere Größen nach unten nur mit der FFT-Anpassung „kleiner“", field="simulation.fft_steps_down")


def richtung_je_stunde(prot: dict) -> bool:
    """Reihenkopie mit Richtung je Stunde (antrieb.richtung_fall_anwenden): mindestens eine Stunde mit richtung_fall
    und keine vorgegebene Richtung (richtung_herkunft „--richtung“)."""
    from .antrieb import RICHTUNG_VORGEGEBEN
    return (prot.get("richtung_herkunft") not in RICHTUNG_VORGEGEBEN
            and any(h.get("richtung_fall") is not None for h in prot.get("stunden") or []))


def windregel_aus_fall(fj: dict) -> dict:
    """Angewandte Wind- und Pufferregel aus fall.json (DECISIONS W2/W3, creu 23.12.2026). Fälle ohne Angabe, auch
    Altfälle ohne Rezept: feste Richtung, Puffer stufig; Grund „rechenart“ bei Oberfläche/RANS, sonst
    „rezept_ohne_angabe“."""
    w = fj.get("windregel") if isinstance(fj.get("windregel"), dict) else None
    if w is None:
        return {"richtung_regel": "fix",
                "richtung_grund": "rechenart" if fj.get("modus") in ("oberflaeche", "rans") else "rezept_ohne_angabe",
                "puffer_regel": "stufig", "puffer_zusatz": None, "pufferart": "wind"}
    aus = {k: w.get(k) for k in ("richtung_regel", "richtung_grund", "puffer_regel", "puffer_zusatz")}
    aus["pufferart"] = w.get("pufferart") or "wind"   # Pufferart (creu 25.12.2026); ältere Fälle: nach Wind
    if aus["pufferart"] == "gleichmaessig":
        aus.update(puffer_faktor=w.get("puffer_faktor"), puffer_seiten=w.get("puffer_seiten"))
    return aus


def regeln_eingaben_pruefen(d, reihe: dict | None = None) -> None:
    """richtung_regel „var“ nur mit einer Messreihe, deren Kopie eine Richtung je Stunde trägt (DECISIONS W2,
    creu 23.12.2026). reihe: Inhalt der Reihenkopie, sonst wird die eingefrorene Kopie gelesen."""
    if d["rechnung"]["richtung_regel"] != "var":
        return
    pfad = d["eingaben"]["antrieb_reihe"]
    if not pfad:
        raise _regel_meldung("richtung_regel", "var", "series_required")
    if reihe is None:
        try:
            reihe = json.loads(Path(pfad).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return                                   # fehlende Kopie meldet eingaben_pruefen (input_file_missing)
    if not richtung_je_stunde(reihe):
        raise _regel_meldung("richtung_regel", "var", "series_without_hourly_direction")


def _felder(d, soll, name):
    if not isinstance(d, dict) or set(d) != set(soll):
        felder = sorted(soll)
        raise Meldung("msg.case_recipe.fields_incomplete", f"{name}: Felder müssen vollständig {felder} sein",
                      section=ABSCHNITTE[name], expected_fields=felder)


def rechnung(werte):
    """Entwürfe vervollständigen; gespeicherte Rezepte müssen bereits vollständig sein."""
    if not isinstance(werte, dict):
        raise Meldung("msg.common.object_required", "Unbekannte Rechenparameter im Fallrezept", field="simulation")
    unbekannt = set(werte) - VORGABEN.keys() - {"palm"}
    if unbekannt:
        raise Meldung("msg.case_recipe.simulation_unknown_fields", "Unbekannte Rechenparameter im Fallrezept",
                      fields=sorted(str(field) for field in unbekannt))
    r = {**VORGABEN, **werte}
    if r["pufferart"] == "gleichmaessig" and "winddamp" not in werte:
        r["winddamp"] = True                     # gleichmäßiger Puffer: winddamp immer ein (creu 25.12.2026)
    for k, v in r.items():
        if k == "palm":
            continue
        feld = f"simulation.{RECHNUNGSFELDER[k]}"
        if k in ("winddamp", "transpiration", "baeume_weglassen"):
            if type(v) is not bool:
                raise Meldung("msg.common.boolean_required", f"{k}: wahr oder falsch erforderlich", field=feld)
        elif k in ("stufe", "von", "bis", "utc_versatz", "ensemble"):
            if type(v) is not int and not (k in ("stufe", "utc_versatz") and v is None):
                raise Meldung("msg.common.integer_required", f"{k}: ganze Zahl erforderlich", field=feld)
        elif k not in ("tag", "modus", "vorlauf_verfahren", "boden_quelle", "boden_begruendung", "pufferart",
                       "fft_anpassung", "fft_unten", "druckloeser", *REGELFELDER) and v is not None:
            if type(v) not in (int, float) or not math.isfinite(v):
                raise Meldung("msg.common.finite_number_required", f"{k}: endliche Zahl erforderlich", field=feld)
    try:
        if not isinstance(r["tag"], str) or len(r["tag"]) != 10:
            raise ValueError()
        date.fromisoformat(r["tag"])
    except (TypeError, ValueError):
        raise Meldung("msg.common.date_required", "tag: gültiges Datum JJJJ-MM-TT erforderlich", field="simulation.date") from None
    if r["vorlauf_verfahren"] is not None and r["vorlauf_verfahren"] not in VORLAUF_VERFAHREN:
        raise Meldung("msg.case_recipe.spinup_air_method_invalid", "Vorlaufverfahren unbekannt",
                      method=str(r["vorlauf_verfahren"]), allowed=", ".join(VORLAUF_VERFAHREN))
    _regeln_pruefen(r)
    pufferart_pruefen(r)
    fft_pruefen(r)
    druckloeser_pruefen(r)
    if r["boden_quelle"] is not None and r["boden_quelle"] not in BODEN_QUELLEN:
        raise Meldung("msg.case_recipe.soil_source_invalid", "Bodenquelle unbekannt",
                      source=str(r["boden_quelle"]), allowed=", ".join(BODEN_QUELLEN))
    if r["boden_quelle"] == "handwert":
        if r["boden_tief_c"] is None:
            raise Meldung("msg.case_recipe.soil_deep_value_required", "Handwert: tiefste Bodentemperatur fehlt",
                          field="simulation.soil_deep_temperature_c")
        if not isinstance(r["boden_begruendung"], str) or not r["boden_begruendung"].strip():
            raise Meldung("msg.case_recipe.soil_reason_required", "Handwert: Begründung fehlt",
                          field="simulation.soil_reason")
    elif r["boden_tief_c"] is not None or r["boden_begruendung"] is not None:
        raise Meldung("msg.case_recipe.soil_hand_value_without_source",
                      "Tiefste Bodentemperatur und Begründung nur mit Bodenquelle „handwert“")
    if r["modus"] not in ("les", "oberflaeche", "rans") or r["stufe"] not in (None, 1, 2, 3):
        raise Meldung("msg.case_recipe.mode_or_buffer_level_invalid", "Modus oder Pufferstufe ungültig")
    if r["puffer"] is None and r["stufe"] is None:   # puffer None nur in alten Rezepten mit Stufe (W3, 23.12.2026)
        raise Meldung("msg.case_recipe.buffer_factor_required", "Pufferfaktor fehlt (Vorgabe 2,0)",
                      field="simulation.buffer_factor")
    if not 0 <= r["von"] < r["bis"] <= 24 or (r["utc_versatz"] is not None and not -12 <= r["utc_versatz"] <= 14):
        raise Meldung("msg.case_recipe.time_window_or_utc_offset_invalid", "Zeitfenster oder UTC-Versatz ungültig")
    for k, unten, oben in (("puffer", .25, 10), ("kontext", 0, 300), ("hmax", 0, math.inf),
                           ("sonne_ab", 0, 90), ("wasser_temperatur", 0, 40), ("wind_min", 0, 10),
                           ("ensemble", 0, 99)):
        if k == "puffer" and schmaler_rand(r):    # Kennung des schmalen Rands, nur bei der Oberflächenrechnung
            continue
        if r[k] is not None and not unten <= r[k] <= oben:
            raise Meldung("msg.common.out_of_range", f"{k}: außerhalb {unten} bis {oben}",
                          field=f"simulation.{RECHNUNGSFELDER[k]}", min=unten, max=None if oben == math.inf else oben)
    if r["kontext"] is None:
        raise Meldung("msg.common.number_required", "kontext: Zahl erforderlich", field="simulation.context_m")
    if r["modus"] == "rans" and r["minuten"] is None:
        r["minuten"] = RANS_MINUTEN
    max_minuten = (r["bis"] - r["von"]) * 60
    if r["minuten"] is not None and not 0 < r["minuten"] <= max_minuten:
        raise Meldung("msg.case_recipe.les_minutes_invalid", "minuten: größer null und höchstens das gewählte Zeitfenster",
                      max_duration_min=max_minuten)
    if r["modus"] == "oberflaeche" and (r["ensemble"] or r["minuten"] is not None):
        raise Meldung("msg.case_recipe.ensemble_requires_les", "Ensemble und verkürzte LES nur im LES-Modus")
    if r["modus"] == "rans" and r["ensemble"]:
        raise Meldung("msg.case_recipe.ensemble_les_only", "Zufällige Anfangsstörungen sind der LES vorbehalten")
    if "palm" in r:
        r["palm"] = palm_parameter.pruefen(r["palm"], r["modus"])
        if r["palm"] and (r["sonne_ab"] is None or r["modus"] == "oberflaeche"):
            dauer = r["minuten"] * 60 if r["minuten"] is not None else (r["bis"] - r["von"]) * 3600
            palm_parameter.ausgabe(r["palm"], r["modus"], dauer)
    return r


def _pfad(p, basis):
    if not isinstance(p, str) or not p.strip():
        raise Meldung("msg.common.path_required", "Nichtleerer Dateipfad erforderlich")
    p = Path(p).expanduser()
    return str((p if p.is_absolute() else basis / p).resolve())


def pruefen(d, *, basis=None):
    """Nur Struktur/Parameter prüfen; keine Eingaben öffnen oder Dateien schreiben."""
    d = json.loads(json.dumps(d, allow_nan=False))
    _felder(d, FELDER, "Fallrezept")
    if type(d["version"]) is not int or d["version"] not in (1, 2):
        raise Meldung("msg.case_recipe.version_unsupported", "Nicht unterstützte Fallrezeptversion",
                      version=d["version"])
    if not isinstance(d["fall"], str) or not re.fullmatch(rf"[A-Za-z0-9_]{{1,{FALLKENNUNG_MAX}}}", d["fall"]):
        raise Meldung("msg.case_recipe.case_id_invalid",
                      f"Fallkennung: 1–{FALLKENNUNG_MAX} Buchstaben, Ziffern oder Unterstriche",
                      max_length=FALLKENNUNG_MAX)
    soll = VORGABEN.keys() | ({"palm"} if d["version"] == 2 else set())
    if isinstance(d["rechnung"], dict) and set(d["rechnung"]) <= soll and soll - set(d["rechnung"]) <= NACHGETRAGEN:
        soll = set(d["rechnung"])                        # Rezept vor einem Nachtrag: Vorgabe ergänzt rechnung()
    _felder(d["rechnung"], soll, "rechnung")
    d["rechnung"] = rechnung(d["rechnung"])
    if d["rechnung"]["utc_versatz"] is None:         # gespeicherte Rezepte tragen den bestimmten Wert (Ortszeit)
        raise Meldung("msg.common.integer_required", "utc_versatz: ganze Zahl erforderlich", field="simulation.utc_offset_h")
    _felder(d["eingaben"], EINGABEN, "eingaben")
    e = d["eingaben"]
    if bool(e["paket"]) == bool(e["quelle"]) or bool(e["antrieb"]) == bool(e["antrieb_reihe"]):
        raise Meldung("msg.case_recipe.base_and_forcing_required", "Genau eine Basis und genau ein Wetterantrieb erforderlich")
    if e["szenario"] and not e["paket"]:
        raise Meldung("msg.case_recipe.scenario_requires_site_package", "Szenario nur mit Standortpaket")
    if not e["paket"] and d["rechnung"].get("palm", {}).get("horizontal_refinement", 1) != 1:
        raise Meldung("msg.case_recipe.palm_parameter_invalid", "Horizontale Verfeinerung benötigt ein Standortpaket",
                      parameter="horizontal_refinement")
    if d["rechnung"]["wind_min"] is not None and not e["antrieb_reihe"]:
        raise Meldung("msg.forcing.wind_min_requires_series", "Mindestwind nur mit Messreihe")
    _felder(d["projekt"], {"kennung", "domain", "szenario"}, "projekt")
    if any(not isinstance(v, str) or not v for v in d["projekt"].values()):
        raise Meldung("msg.case_recipe.project_ids_missing", "Projekt-/Domain-/Szenariokennung fehlt")
    d["laufkennzeichnung"] = kennzeichnung_lesen(d["laufkennzeichnung"])
    if d["laufkennzeichnung"]["domain"] != d["projekt"]["domain"]:
        raise Meldung("msg.case_recipe.domain_conflicts_run_label", "Domain widerspricht der Laufkennzeichnung")
    if d["ausgabe"] != {"profil": "standard-v1"}:
        ausgabe = d["ausgabe"]
        raise Meldung("msg.case_recipe.output_profile_unknown", "Unbekanntes Ausgabeprofil",
                      output_profile=ausgabe.get("profil") if isinstance(ausgabe, dict) else None)
    if not isinstance(d["notizen"], dict) or any(not re.fullmatch(r"[a-z_][a-z0-9_]{0,40}", k)
            or not isinstance(v, str) for k, v in d["notizen"].items()):
        raise Meldung("msg.case_recipe.notes_invalid", "Notizen: Textwerte mit gültigen Schlüsseln erforderlich")
    for k, v in (("standort_id", d["projekt"]["kennung"]), ("szenario_name", d["projekt"]["szenario"])):
        if k in d["notizen"] and d["notizen"][k] != v:
            raise Meldung("msg.case_recipe.conflicts_project_assignment", f"{k} widerspricht der Projektzuordnung",
                          field=ZUORDNUNGSFELDER[k])
    basis = Path.cwd() if basis is None else Path(basis)
    d["jobs"] = _pfad(d["jobs"], basis)
    for k, p in e.items():
        if p is not None:
            e[k] = _pfad(p, basis)
    if d["ausfuehrung"] is not None:
        _felder(d["ausfuehrung"], AUSFUEHRUNG, "ausfuehrung")
        if any(not isinstance(v, str) or not v for v in d["ausfuehrung"].values()):
            raise Meldung("msg.case_recipe.execution_incomplete", "Ausführungsangaben müssen vollständig sein")
        for k in ("palm_arbeit", "pmeteo_venv"):
            d["ausfuehrung"][k] = _pfad(d["ausfuehrung"][k], basis)
    if not isinstance(d["pruefsummen"], dict) or any(v is not None and
            (not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{64}", v)) for v in d["pruefsummen"].values()):
        raise Meldung("msg.case_recipe.input_checksums_invalid", "Ungültige Eingabeprüfsummen")
    d["pruefsummen"] = {_pfad(k, basis): v for k, v in d["pruefsummen"].items()}
    return d


def sha256(pfad):
    h = hashlib.sha256()
    with Path(pfad).open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def _quellen(e):
    pfade = [Path(p) for k, p in e.items() if p and k != "paket"]
    if e["paket"]:
        from .kronenvolumen import RASTER
        paket = Path(e["paket"])
        pfade += [paket / name for name in PAKET_DATEIEN]
        pfade += [paket / name for name in RASTER.values() if (paket / name).is_file()]
    return {str(p): sha256(p) if p.is_file() else None for p in pfade}


def _fallmitte(e) -> tuple[float, float]:
    """Breite und Länge der Gebietsmitte wie im Fallbau: Paket-Georeferenz, sonst origin_lat/lon des Static-Treibers."""
    if e["paket"]:
        from .standort import lage_aus_paket
        lage = lage_aus_paket(e["paket"])
        return lage["breite"], lage["laenge"]
    from netCDF4 import Dataset
    with Dataset(e["quelle"]) as src:
        return float(getattr(src, "origin_lat", 50.94)), float(getattr(src, "origin_lon", 6.96))


def rechenfenster(r: dict, breite=None, laenge=None) -> dict | None:
    """Modellzeit in vollen Ortsstunden, wie der Fallbau sie rechnet (antrieb.rechenbeginn): mit sonne_ab das
    Sonnenfenster (LES und RANS ab 00:00), sonst von und bis; dazu die Modelldauer wie fall_bauen (minuten, sonst
    bis − von Stunden). Für Anzeigen in Rezept und Formular, damit der Browser nicht selbst rechnet. None, wenn
    das Sonnenfenster nicht bestimmbar ist (ohne UTC-Versatz oder Lage, Sonne zu tief)."""
    from datetime import datetime
    from .antrieb import rechenbeginn
    von, bis = r["von"], r["bis"]
    if r.get("sonne_ab") is not None:
        if r.get("utc_versatz") is None or breite is None or laenge is None:
            return None
        try:
            von, bis, *_ = rechenbeginn(datetime.fromisoformat(r["tag"]), r["modus"], von, bis, r["sonne_ab"],
                                        r["utc_versatz"], breite, laenge)
        except Meldung:
            return None
    dauer = r["minuten"] * 60 if r.get("minuten") else (bis - von) * 3600
    return {"von": von, "bis": bis, "sonnenfenster": r.get("sonne_ab") is not None, "dauer_s": float(dauer)}


def rezept_rechenfenster(d: dict) -> dict | None:
    """rechenfenster eines gespeicherten Rezepts mit der Gebietsmitte wie im Fallbau (_fallmitte)."""
    r = d["rechnung"]
    if r.get("sonne_ab") is None:
        return rechenfenster(r)
    try:
        lage = _fallmitte(d["eingaben"])
    except (OSError, KeyError, ValueError, Meldung):
        return None
    return rechenfenster(r, *lage)


def _bodenquellen(d) -> dict:
    """Jahresdaten des Bodenstarts (HOSTRADA-Monate, für den Boden gelesene TRY- oder Messreihe) mit SHA-256, als Teil
    der geprüften Eingaben (Projektleiter 22.12.2026, B6). Monate und Zelle wie im Fallbau: Vorlaufbeginn =
    Rechenbeginn (antrieb.rechenbeginn) − Vorlaufdauer, Zelle aus der Paket-Georeferenz."""
    from datetime import datetime, timedelta
    r, e = d["rechnung"], d["eingaben"]
    quelle = r.get("boden_quelle")
    if quelle in (None, "handwert") or not e.get("antrieb_reihe") or not Path(e["antrieb_reihe"]).is_file():
        return {}
    if e["paket"] and not (Path(e["paket"]) / "gebaeude_hoehe_m.tif").is_file():
        return {}           # ohne Georaster keine Lage und Zelle; der Fallbau bricht dann selbst ab (lage_aus_paket)
    from . import ablage, boden
    from .antrieb import rechenbeginn
    lage = _fallmitte(e) if r["sonne_ab"] is not None else (None, None)
    zelle = None
    if e["paket"]:
        from .standort import lage_aus_paket
        zelle = lage_aus_paket(e["paket"])["zelle_3034"]
    beginn = rechenbeginn(datetime.fromisoformat(r["tag"]), r["modus"], r["von"], r["bis"], r["sonne_ab"],
                          r["utc_versatz"], *lage)[4]
    vorlauf_beginn = beginn - timedelta(hours=(r.get("palm") or {}).get("surface_spinup_h", 24))
    dateien = boden.jahresdateien(quelle, e["antrieb_reihe"], ablage.wurzel(), zelle, vorlauf_beginn)
    return {str(Path(p).resolve()): sha256(p) if Path(p).is_file() else None for p in dateien}


def _fehlende_eingabe() -> Meldung:
    return Meldung("msg.case_recipe.input_file_missing", "Erforderliche Eingabedatei fehlt")


def eingabedatei_lesen(pfad: str | Path) -> bytes:
    """Rezept-Eingabedatei lesen und fehlende Quellen einheitlich melden."""
    try:
        return Path(pfad).read_bytes()
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        raise _fehlende_eingabe() from None


def eingabe_json_lesen(pfad: str | Path, eingabe: str) -> tuple[bytes, dict]:
    """JSON-Eingabe lesen und ihre Originalbytes zum Einfrieren zurückgeben."""
    roh = eingabedatei_lesen(pfad)
    try:
        inhalt = json.loads(roh.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        inhalt = None
    if eingabe == "szenario" and (not isinstance(inhalt, dict) or not isinstance(inhalt.get("massnahmen", []), list)):
        raise Meldung("msg.case_recipe.scenario_invalid", "Ungültiges Szenario")
    if not isinstance(inhalt, dict):
        raise Meldung("msg.common.object_required", f"{eingabe}: JSON-Objekt erforderlich",
                      field=JSON_EINGABEFELDER[eingabe])
    return roh, inhalt


def eingaben_pruefen(d):
    e = d["eingaben"]
    erforderlich = [Path(p) for k, p in e.items() if p and k != "paket"]
    if e["paket"]:
        erforderlich.append(Path(e["paket"]) / "paket.json")
    if any(not p.is_file() for p in erforderlich):
        raise _fehlende_eingabe()
    ist = _quellen(e) | _bodenquellen(d)
    if ist != d["pruefsummen"]:
        anders = sorted(k for k in set(ist) | set(d["pruefsummen"]) if ist.get(k) != d["pruefsummen"].get(k)
                        or (k in ist) != (k in d["pruefsummen"]))
        dateinamen = [Path(p).name for p in anders]
        raise Meldung("msg.case_recipe.inputs_changed",
                      "Eingaben seit Rezeptvorbereitung verändert: " + ", ".join(dateinamen), inputs=dateinamen)


def _json_bytes(d):
    return (json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def _neu(p, inhalt):
    """Vorhandene Eingaben niemals mit abweichendem Inhalt überschreiben."""
    if p.exists():
        if p.read_bytes() != inhalt:
            raise Meldung("msg.case_recipe.frozen_file_differs",
                          f"Bereits eingefrorene Datei unterscheidet sich: {p.name}",
                          file_name=p.name, nur_protokoll={"path": str(p)})
    else:
        with p.open("xb") as f:
            f.write(inhalt)


def _wetter(d):
    from .antrieb import ANTRIEB_FELDER, SimpleForcing
    werte = d.get("werte", d)
    if not isinstance(werte, dict):
        raise Meldung("msg.common.object_required", "Unbekannte Felder im idealen Wetter", field="forcing.ideal_day")
    unbekannt = set(werte) - set(ANTRIEB_FELDER) - {"wasser_t"}
    if unbekannt:
        raise Meldung("msg.forcing.ideal_day_unknown_fields", "Unbekannte Felder im idealen Wetter",
                      fields=sorted(str(feld) for feld in unbekannt))
    # Grundsatz W2 (creu 24.12.2026): Wind 0 hat keine Richtung, Wind über 0 braucht eine. richtung null ist deshalb
    # kein ungültiger Wert, sondern Windstille ohne Richtung; geprüft wird sie unten gegen den Wind des Idealtags.
    if any(type(v) not in (int, float) or not math.isfinite(v)
           for k, v in werte.items() if not (k == "richtung" and v is None)):
        raise Meldung("msg.forcing.values_not_finite", "Wetterparameter müssen endliche Zahlen sein")
    vorgaben = SimpleForcing()
    voll = {k: getattr(vorgaben, k) for k in ANTRIEB_FELDER}
    voll.update(werte)
    if voll["richtung"] is None and voll["wind_10m"] != 0:
        # Der Idealtag hat in jeder Stunde seines Tagesgangs denselben Wind: 24 Stunden ohne Richtung.
        raise Meldung("msg.forcing.wind_without_direction", "Wind über 0 ohne Richtung", hours=24,
                      field="forcing.wind_direction_deg")
    return {**d, "werte": voll} if "werte" in d else voll


def cli_werte(a):
    werte = {k: getattr(a, k) for k in VORGABEN if hasattr(a, k)}
    werte.update(winddamp=not a.ohne_winddamp, transpiration=not a.ohne_transpiration,
                 baeume_weglassen=a.unvollstaendige_baeume_weglassen)
    if getattr(a, "palm_parameter", None) is not None:
        werte["palm"] = a.palm_parameter
    return rechnung(werte)


# Von außen nicht setzbar (creu 23.12.2026): Pufferstufe (entfällt als Eingabe, W3) und Wind-/Pufferregel (W2/W3).
# Eine Meldung je Ablehnung auf allen Wegen: Formular, Hauptseite, API, Batch, projekt.py, Unterrichtsprofil.
GESPERRT = {"stufe": "msg.case_recipe.buffer_level_not_settable",
            "richtung_regel": "msg.case_recipe.wind_rule_not_settable",
            "puffer_regel": "msg.case_recipe.wind_rule_not_settable"}


def _gesperrt(k) -> Meldung:
    text = ("Die Pufferstufe gibt es nicht mehr; den Rand stellt der Pufferfaktor ein" if k == "stufe"
            else f"{k} wird beim Anlegen des Falls bestimmt")
    return Meldung(GESPERRT[k], text, field=f"simulation.{RECHNUNGSFELDER[k]}")


def von_aussen_ablehnen(felder) -> None:
    """Jeder von außen gelieferte gesperrte Schlüssel wird abgelehnt (felder: Schlüssel oder dict)."""
    for k in GESPERRT:
        if k in felder:
            raise _gesperrt(k)


def regeln_von_aussen_ablehnen(werte: dict) -> None:
    """Vollständige Rechnung eines neuen Rezepts (vorbereiten): gesperrte Werte, die von der Vorgabe abweichen."""
    for k in GESPERRT:
        if k in werte and werte[k] != VORGABEN[k]:
            raise _gesperrt(k)


def wind_regeln(modus: str, reihe: dict | None) -> dict:
    """Wind- und Pufferregel eines neuen Rezepts, einzige Zuordnung für alle Wege einschließlich Direktaufruf
    (DECISIONS W2/W3, creu 23.12.2026): LES puffer_regel „stetig“, richtung_regel „var“ bei einer Reihenkopie mit
    Richtung je Stunde (richtung_je_stunde), sonst „fix“ (Idealtag, Reihe ohne Richtung, --richtung); Oberfläche und
    RANS fix/stufig mit Faktor (Luv F, Lee 2F, Seite F/2). reihe: Inhalt der Reihenkopie (reihenkopie_richtung)."""
    if modus != "les":
        return {"richtung_regel": "fix", "puffer_regel": "stufig"}
    return {"richtung_regel": "var" if reihe is not None and richtung_je_stunde(reihe) else "fix",
            "puffer_regel": "stetig"}


def reihenkopie_richtung(prot: dict, modus: str) -> dict:
    """Richtung je Stunde in der Reihenkopie eines LES-Falls (DECISIONS W2, F-c; antrieb.richtung_fall_anwenden),
    einmal: eine Kopie mit Vermerk (richtung_fall_vermerk) bleibt unverändert, Oberfläche und RANS ebenso."""
    if modus != "les" or "richtung_fall_vermerk" in prot:
        return prot
    from .antrieb import richtung_fall_anwenden
    return richtung_fall_anwenden(prot)[0]


def reihenkopie(prot: dict, r: dict, *, paket=None, feste_richtung: float | None = None) -> tuple[dict, float, str]:
    """Reihenkopie eines neuen Falls, eine Funktion für den Webweg (speicher.fall_vorbereiten) und den Direktaufruf
    von fall_bauen.py ohne --rezept (Punkt 6, creu 24.12.2026; DECISIONS W1 F1/F2, W2):

    1. Mindestwind nach Rechenart (mindestwind_les_pruefen, mindestwind): Wert und Herkunft.
    2. antrieb.reihe_ausschnitt: Gesamtreihe → Tagesausschnitt mit Vorlaufdauer (palm.surface_spinup_h), UTC-Versatz
       und Mindestwind, beim TRY mit Dezember davor; sonst die ganze Reihe mit dem Mindestwind.
    3. antrieb.richtung_des_falls: Richtung des Lauftags (6–20 Uhr Ortszeit) bzw. feste Richtung im Fall.
    4. reihenkopie_richtung: bei LES die Richtung je Stunde (W2).
    r: Rechnung des Entwurfs mit tag, modus, wind_min, palm; utc_versatz wird hier aus paket bestimmt (ortszeit),
    ohne Paket gilt der Wert aus r. Zurück: (Kopie, wind_min, Herkunft des Mindestwinds)."""
    from .antrieb import reihe_ausschnitt, richtung_des_falls
    from .ortszeit import versatz_fuer_fall
    mindestwind_les_pruefen(r["wind_min"], r["modus"])
    wind_min, herkunft = mindestwind(r["wind_min"], r["modus"])
    versatz = versatz_fuer_fall(paket, r["tag"], r.get("utc_versatz"))["utc_versatz"]
    aus = reihe_ausschnitt(prot, r["tag"], wind_min, herkunft, (r.get("palm") or {}).get("surface_spinup_h", 24), versatz)
    aus = richtung_des_falls(aus, r["tag"], versatz, feste_richtung)
    # Ergänzung zu W2 (creu 28.12.2026): Oberflächenmodus, Richtungen heben sich auf, Wind über 0: Richtung ohne
    # Wirkung, der Fall läuft mit der Stärke (antrieb.RICHTUNG_OHNE_WIRKUNG_OFL); RANS und LES unverändert
    from .antrieb import RICHTUNG_AUFGEHOBEN, RICHTUNG_OHNE_WIRKUNG_OFL
    if r["modus"] == "oberflaeche" and aus.get("richtung") is None and aus.get("richtung_herkunft") == RICHTUNG_AUFGEHOBEN:
        aus["richtung_herkunft"] = RICHTUNG_OHNE_WIRKUNG_OFL
    return reihenkopie_richtung(aus, r["modus"]), wind_min, herkunft


def richtung_bedarf(prot: dict, r: dict, *, paket=None) -> bool:
    """True, wenn ein neuer Fall aus dieser Reihe eine feste Richtung braucht (Formular, Hauptseite, Batch fragen
    sie genau dann ab; Punkt 4d, creu 24.12.2026)."""
    try:
        reihenkopie(prot, dict(r), paket=paket)
    except Meldung as e:
        if e.code == "msg.forcing.case_direction_required":
            return True
        raise
    return False


def vorbereiten(*, fall, jobs, eingaben, werte, notizen=None, kennzeichnung=None, projekt=None, ausfuehrung=None,
                antrieb_reihe_inhalt=None, oberflaeche_windpuffer=False):
    """Entwurf vervollständigen und Eingabe-JSONs vor dem Modellbau einfrieren.

    antrieb_reihe_inhalt: schon aufbereitetes Reihenprotokoll (Direktaufruf von fall_bauen.py mit angewandtem
    Mindestwind, DECISIONS W1/F1); eingefroren wird dann dieser Inhalt statt der Bytes der Quelldatei. Bei LES
    erhält die Reihenkopie einmal die Richtung je Stunde (reihenkopie_richtung, W2), etwa in Kopien alter Rezepte.
    Pufferstufe, richtung_regel und puffer_regel: in werte nur die Vorgaben; die Regeln bestimmt wind_regeln aus
    Rechenart und Reihenkopie (DECISIONS W2/W3, creu 23.12.2026), der Faktor ist Pflicht.
    Oberflächenrechnung (creu 25.12.2026, Teil 4a-B): neue Fälle erhalten immer den schmalen Rand (PUFFER_RAND), auch
    Kopien alter Rezepte mit Windpuffer. oberflaeche_windpuffer=True behält den angegebenen Faktor; nur für
    Vergleichsrechnungen (scripts/legacy_hof_randvergleich.py), kein Weg der Oberfläche."""
    regeln_von_aussen_ablehnen(werte)
    werte = puffer_nach_rechenart(werte, oberflaeche_windpuffer)
    if werte.get("modus", VORGABEN["modus"]) == "les" and werte.get("fft_anpassung") is None:
        werte["fft_anpassung"] = "kleiner"       # Vorgabe neuer LES-Rezepte (creu 25.12.2026); alte bleiben ohne Angabe
    if werte.get("modus", VORGABEN["modus"]) == "les" and werte.get("druckloeser") is None:
        werte["druckloeser"] = "nach_prozessen"  # Vorgabe neuer LES-Rezepte (creu 28.12.2026); Kopien: druckloeser_kopie
    r = rechnung({**werte, "stufe": None, "richtung_regel": VORGABEN["richtung_regel"],
                  "puffer_regel": VORGABEN["puffer_regel"]})
    e = {k: _pfad(str(eingaben[k]), Path.cwd()) if eingaben.get(k) is not None else None for k in EINGABEN}
    if bool(e["paket"]) == bool(e["quelle"]) or (e["antrieb"] and e["antrieb_reihe"]):
        raise Meldung("msg.case_recipe.base_and_forcing_required", "Eindeutige Basis und Wetterantrieb erforderlich")
    if r["boden_quelle"] is not None and not e["antrieb_reihe"]:      # Idealtag: Potsdam automatisch (S0-5, 22.12.2026)
        raise Meldung("msg.case_build.soil_source_ideal_day", "Beim Idealtag keine Bodenquelle wählen")
    if r["boden_quelle"] is None and e["antrieb_reihe"]:              # keine Vorgabe im Fallbau (22.12.2026)
        raise Meldung("msg.case_build.soil_source_required", "Bodenquelle fehlt (Messreihe als Wetter)")
    # Ortszeit (creu 24.12.2026): aus der Paketzeitzone und dem Lauftag; ohne Paket Pflichtangabe
    from .ortszeit import versatz_fuer_fall
    r["utc_versatz"] = versatz_fuer_fall(e["paket"], r["tag"], r["utc_versatz"])["utc_versatz"]
    notizen = dict(notizen or {})
    sz_roh, sz = eingabe_json_lesen(e["szenario"], "szenario") if e["szenario"] else (b"", {})
    domain = (kennzeichnung or {}).get("domain") or notizen.get("standort_id") or (Path(e["paket"]).name if e["paket"] else "legacy_static")
    projekt = projekt or dict(kennung=notizen.get("standort_id", domain), domain=domain,
                              szenario=notizen.get("szenario_name", sz.get("name", "ist")))
    kennzeichnung = kennzeichnung or kennzeichnen(domain, szenario=projekt["szenario"], ensemble=r["ensemble"],
                                                 typen=[m["typ"] for m in sz.get("massnahmen", [])])
    kopien = {}
    reihe_inhalt = None
    job = Path(jobs).expanduser().resolve() / fall
    for k in ("szenario", "antrieb", "antrieb_reihe"):
        if e[k]:
            roh, inhalt = (sz_roh, sz) if k == "szenario" else eingabe_json_lesen(e[k], k)
            ziel = job / f"{fall}_{k}.json"
            # Schon eingefrorene Dateien bytegenau erhalten (auch ihre Formatierung).
            if k == "antrieb":
                normal = _wetter(inhalt)
                if normal != inhalt:
                    roh = _json_bytes(normal)
            if k == "antrieb_reihe":
                if antrieb_reihe_inhalt is not None:
                    inhalt = antrieb_reihe_inhalt
                    roh = _json_bytes(inhalt)
                # eine schon eingefrorene Kopie im Jobordner (Eingabe = Ziel) bleibt bytegenau (speicher.fall_vorbereiten
                # ergänzt die Richtung vor dem Schreiben)
                mit_richtung = inhalt if Path(e[k]) == ziel else reihenkopie_richtung(inhalt, r["modus"])
                if mit_richtung is not inhalt:
                    inhalt, roh = mit_richtung, _json_bytes(mit_richtung)
                reihe_inhalt = inhalt
            kopien[ziel] = roh
            e[k] = str(ziel)
    if not e["antrieb"] and not e["antrieb_reihe"]:
        ziel = job / f"{fall}_antrieb.json"
        kopien[ziel] = _json_bytes(_wetter({}))
        e["antrieb"] = str(ziel)
    r.update(wind_regeln(r["modus"], reihe_inhalt))
    _regeln_pruefen(r)
    d = dict(version=2 if "palm" in r else 1, fall=fall, jobs=str(Path(jobs).expanduser().resolve()), projekt=projekt,
             eingaben=e, rechnung=r, ausgabe={"profil": "standard-v1"}, ausfuehrung=ausfuehrung,
             laufkennzeichnung=kennzeichnung, notizen=notizen, pruefsummen={})
    d = pruefen(d)
    regeln_eingaben_pruefen(d, reihe_inhalt)
    # Vor Schreibzugriffen auch die Basis auf Lesbarkeit prüfen.
    if not Path(e["paket"] if e["paket"] else e["quelle"]).exists():
        raise Meldung("msg.case_recipe.base_missing", "Basis des Fallrezepts fehlt")
    for ziel, inhalt in kopien.items():
        if ziel.exists() and ziel.read_bytes() != inhalt:
            raise Meldung("msg.case_recipe.frozen_file_differs",
                          f"Eingefrorene Eingabe unterscheidet sich: {ziel.name}",
                          file_name=ziel.name, nur_protokoll={"path": str(ziel)})
    job.mkdir(parents=True, exist_ok=True)
    for ziel, inhalt in kopien.items():
        _neu(ziel, inhalt)
    d["pruefsummen"] = _quellen(e) | _bodenquellen(d)    # mit den Jahresdaten des Bodenstarts (B6)
    return d


def speichern(d):
    d = pruefen(d)
    eingaben_pruefen(d)
    job = Path(d["jobs"]) / d["fall"]
    job.mkdir(parents=True, exist_ok=True)
    p = job / f"{d['fall']}_rezept.json"
    if p.exists():
        if laden(p, quellen_pruefen=False) != d:
            raise Meldung("msg.case_recipe.frozen_recipe_differs",
                          f"Bereits eingefrorenes Fallrezept unterscheidet sich: {p.name}",
                          file_name=p.name, nur_protokoll={"path": str(p)})
    else:
        _neu(p, _json_bytes(d))
    return p


def _unlesbares_rezept(pfad: Path, fehler: Exception) -> Meldung:
    return Meldung("msg.case_recipe.recipe_file_unreadable", f"Fallrezeptdatei {pfad.name} enthält ungültiges JSON",
                  file_name=pfad.name, nur_protokoll={"diagnostic_detail": str(fehler)})


def rezept_json_lesen(pfad: Path, *, erwartet: str | None = None):
    try:
        roh = pfad.read_bytes()
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        raise Meldung("msg.case_recipe.recipe_file_missing", f"Fallrezeptdatei {pfad.name} fehlt",
                      file_name=pfad.name) from None
    if erwartet is not None and hashlib.sha256(roh).hexdigest() != erwartet:
        raise Meldung("msg.case_recipe.changed_since_preparation",
                      "Fallrezept seit Vorbereitung verändert; neue Vorbereitung erforderlich")
    try:
        return json.loads(roh.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise _unlesbares_rezept(pfad, e) from e


def laden(pfad, *, erwartet=None, quellen_pruefen=True):
    p = Path(pfad).expanduser().absolute()
    roh = rezept_json_lesen(p, erwartet=erwartet)
    try:
        d = pruefen(roh, basis=p.resolve().parent)
    except Meldung:
        raise
    except ValueError as e:
        # Nicht endliche JSON-Werte sind im gespeicherten Rezept unzulässig.
        raise _unlesbares_rezept(p, e) from e
    if quellen_pruefen:
        eingaben_pruefen(d)
    regeln_eingaben_pruefen(d)
    return d


def argumente(d):
    """Explizites Rezept an den vorhandenen Fallbauer übergeben, ohne neue Defaults."""
    r, e = d["rechnung"], d["eingaben"]
    return SimpleNamespace(palm=r.get("palm", {}),
                           **{k: v for k, v in r.items() if k not in ("winddamp", "transpiration", "baeume_weglassen", "palm")},
                           **e, fall=d["fall"], jobs=d["jobs"], ohne_winddamp=not r["winddamp"],
                           ohne_transpiration=not r["transpiration"],
                           unvollstaendige_baeume_weglassen=r["baeume_weglassen"])
