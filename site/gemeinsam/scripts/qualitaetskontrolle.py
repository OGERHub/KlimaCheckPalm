#!/usr/bin/env python3
"""Kompatibler Einstiegspunkt: aktualisiert Modellkarte, Default-/QA-Flächen und Bericht."""
from modellkarte_aktualisieren import effective_and_report
import json
if __name__=='__main__':
 print(json.dumps(effective_and_report(),ensure_ascii=False,indent=2))
