"""Schätzung der Zeit je LES-Zeitschritt eichen (klimacheck_core.rechenzeit, creu 25.12.2026, Nachtrag „LES schneller“).

Liest je Jobordner die PALM-Zeitmessung (MONITORING/<fall>_cpu.*, letzte Datei) und die Punktzahl (INPUT/<fall>_p3d:
nx, ny, nz), nimmt die Zeit je Schritt ohne den Turbulenzgenerator (timesteps − synthetic_turbulence_gen) und
fft_x + fft_y je Schritt und schreibt a und b nach core/klimacheck_core/rechenzeit_eichung.json.

    python3 scripts/rechenzeit_eichen.py <jobordner> …
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core import rechenzeit  # noqa: E402


def lauf(job: Path) -> dict:
    fall = job.name
    t = sorted((job / "MONITORING").glob(f"{fall}_cpu.*"))[-1].read_text(errors="replace")
    zeit = lambda name: float(re.search(rf"^{re.escape(name)}\s+([\d.]+)", t, re.M).group(1))  # noqa: E731
    n = int(re.search(r"nr of timesteps:\s+(\d+)", t).group(1))
    pe = re.search(r"CPU measures for\s+(\d+) PEs", t).group(1)
    p3d = (job / "INPUT" / f"{fall}_p3d").read_text()
    g = {k: int(re.search(rf"\b{k}\s*=\s*(\d+)", p3d).group(1)) for k in ("nx", "ny", "nz")}
    stg = zeit("synthetic_turbulence_gen") if re.search(r"^synthetic_turbulence_gen\s", t, re.M) else 0.0
    return {"fall": fall, "px": g["nx"] + 1, "py": g["ny"] + 1, "nz": g["nz"], "prozesse": int(pe),
            "s_je_zeitschritt": (zeit("timesteps") - stg) / n, "fft_s": (zeit("fft_x") + zeit("fft_y")) / n}


def main(argv=None) -> int:
    laeufe = [lauf(Path(j)) for j in (argv if argv is not None else sys.argv[1:])]
    if not laeufe or len({l["prozesse"] for l in laeufe}) != 1:
        print("Jobordner mit derselben Prozesszahl angeben", file=sys.stderr)
        return 2
    e = rechenzeit.eichen(laeufe)
    d = {"beschreibung": "Eichung von rechenzeit.schaetzen: t = a · Px · Py · nz + b · nz · (Py · T(Px) + Px · T(Py)); "
                         "Zeit je Schritt ohne Turbulenzgenerator; scripts/rechenzeit_eichen.py",
         "a": e["a"], "b": e["b"], "prozesse": laeufe[0]["prozesse"],
         "geeicht_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "laeufe": [dict(l, a=round(a, 12), b=round(b, 6)) for l, a, b in zip(laeufe, e["einzeln"]["a"], e["einzeln"]["b"])]}
    rechenzeit.EICHUNG.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rechenzeit._eichung.cache_clear()
    rechenzeit._zeiten.cache_clear()
    for l in laeufe:
        s = rechenzeit.schaetzen(l["px"], l["py"], l["nz"])
        print(f"{l['fall']}: gemessen {l['s_je_zeitschritt']:.3f} s, geschätzt {s['s_je_zeitschritt']:.3f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
