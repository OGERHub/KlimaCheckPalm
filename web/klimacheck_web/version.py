"""Eine Versionsnummer für das ganze Repository (CHANGELOG): Server, Oberfläche und Fallnamen lesen sie hier."""
from __future__ import annotations

VERSION = "0.3.0-rc"


def fallkennung(version: str = VERSION) -> str:
    """Versionskennung im Fallnamen, nur a-z, 0-9 und _ (PALM run_identifier, Ordner- und Dateinamen).

    Mit Unterversion, damit Läufe verschiedener Stände auch in der gemeinsamen Ergebnisablage getrennt bleiben:
    0.2.0 -> v0_2_0; 0.3.0-rc -> v0_3_0_rc (DECISIONS 01.01.2027)."""
    return "v" + version.replace(".", "_").replace("-", "_")
