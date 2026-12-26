"""Testserver für die Rechteprüfung über echtes HTTP (Teil 4a-C Punkt 9, web/tests/test_rechte_http.py).

Aufruf: python rechte_http_server.py DATENORDNER PORT. Eigener Prozess mit erfundenen Daten aus DATENORDNER
(Profildatei, Zugangsdatei aus der Umgebung KC_PROFILE und KC_BENUTZER); Pakete wie in test_profile.speicher. Fallbau,
Start, Weiterrechnen und Batchstart sind Attrappen, die nach der Rechteprüfung des Servers nur eine Antwort liefern:
kein PALM, kein palmrun, keine Warteschlange.
"""
import sys
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
for p in (REPO / "core", REPO / "web", REPO):
    sys.path.insert(0, str(p))


def main(ordner: str, port: str) -> None:
    import uvicorn
    from web.tests.test_profile import speicher
    sp = speicher(Path(ordner))
    patch("klimacheck_core.palm_baum._vegetation", side_effect=RuntimeError("Kein externer Katalog im Test")).start()
    with patch("klimacheck_web.speicher.Speicher", return_value=sp):
        from klimacheck_web import server
    server.sp = sp
    import json
    import os
    for sid in filter(None, os.environ.get("KC_TEST_PROJEKTE", "").split(",")):   # eigene Projekte der Zugänge
        paket = sp.k.pakete / sid / "paket.json"
        paket.parent.mkdir(parents=True)
        kopf = {"name": sid, "spalten": 30, "zeilen": 20, "zeitzone": "Europe/Berlin"}
        if sid in os.environ.get("KC_TEST_UMGEBUNG", "").split(","):     # Paket mit 5 m Umgebung je Seite
            kopf.update(zelle_m=1.0, dynamik_ausdehnung=[5, 15, 5, 25])
        paket.write_text(json.dumps(kopf))
        (Path(ordner) / "projekte" / sid).mkdir(parents=True, exist_ok=True)   # Ablage eigener Messreihen
    server.bt = server.Batches(sp, sp.k.batches)
    # Attrappen hinter der Rechteprüfung (server._palm_rezeptfreigabe_pruefen, Middleware zugang_pruefen)
    sp.rezept_bauen = lambda fall, sha256, **kw: {"fall": fall, "attrappe": "gebaut"}
    # Einreihen merkt sich den Lauf als wartend (Datei TEST_WARTET im Jobordner), FERTIG beendet ihn; TEST_LANGSAM
    # im Jobordner öffnet mit einer Pause das Fenster für zwei gleichzeitige Anfragen (Schritt 4, Stufe Einfach)
    import time

    def einreihen(fall, **kw):
        job = sp.k.jobs / fall
        if (job / "TEST_LANGSAM").exists():
            time.sleep(0.8)
        job.mkdir(parents=True, exist_ok=True)
        (job / "TEST_WARTET").write_text("")
        return {"zustand": "wartet", "fall": fall, "vor": 0}

    def status(fall, **kw):
        job = sp.k.jobs / fall
        return {"zustand": "fertig" if (job / "FERTIG").exists() else "wartet" if (job / "TEST_WARTET").exists()
                else "gebaut"}
    sp.lauf_starten = einreihen
    sp.lauf_weiterrechnen = einreihen
    sp.lauf_status = status
    sp.fall_bauen = lambda sid, sz, **kw: {"fall": "kc_attrappe_alt", "attrappe": "fall"}
    sp.berechnen = lambda sid, sz, **kw: {"fall": "kc_attrappe_alt", "attrappe": "berechnen"}
    (sp.k.jobs / "kc_attrappe_alt").mkdir(parents=True, exist_ok=True)

    def batch_starten(name, fall_pruefen):
        for e in server.bt.status(name)["eintraege"]:
            fall_pruefen(e["fall"])
        return {"name": name, "eintraege": [], "attrappe": "batch"}
    server.bt.starten = batch_starten
    uvicorn.run(server.app, host="127.0.0.1", port=int(port), log_level="error", access_log=False, lifespan="off")


if __name__ == "__main__":
    main(*sys.argv[1:3])
