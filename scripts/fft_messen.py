"""FFT-Zeit je Länge messen, wie PALM sie bei nichtzyklischen Rändern rechnet (creu 25.12.2026, Nachtrag „LES
schneller“, Punkt 1d).

PALM 25.10.1 (fft_xy_mod.f90, fft_init) plant bei nichtzyklischen Rändern je Achse eine reelle Kosinustransformation
FFTW_REDFT00 über nx+1 Punkte mit FFTW_ESTIMATE und führt sie Zeile für Zeile aus (FFTW_EXECUTE_R2R, je Richtung hin
und zurück). Die Laufzeit hängt von den Primfaktoren der Länge nx = Punkte − 1 ab (PAC0203). Dieses Skript übersetzt
ein kleines C-Programm gegen dieselbe Bibliothek (libfftw3), misst für jede Punktzahl die Zeit einer Hin- und
Rücktransformation auf einem Kern und schreibt core/klimacheck_core/fft_zeiten.json. Die Werte sind Rechnerwerte:
rechenzeit.py nutzt nur ihr Verhältnis zueinander und eicht den Maßstab an gemessenen PALM-Läufen.

    python3 scripts/fft_messen.py [--von 40] [--bis 1300] [--ziel core/klimacheck_core/fft_zeiten.json]

Nur auf einem sonst ruhigen Rechner ausführen (kein PALM-Lauf).
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ZIEL = REPO / "core" / "klimacheck_core" / "fft_zeiten.json"

C = r"""
#include <fftw3.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static double jetzt(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+1e-9*t.tv_nsec;}
int main(int argc,char**argv){
  int von=atoi(argv[1]),bis=atoi(argv[2]);
  for(int n=von;n<=bis;n++){
    double*a=fftw_malloc(sizeof(double)*n),*b=fftw_malloc(sizeof(double)*n);
    fftw_plan hin=fftw_plan_r2r_1d(n,a,b,FFTW_REDFT00,FFTW_ESTIMATE);
    fftw_plan rueck=fftw_plan_r2r_1d(n,b,a,FFTW_REDFT00,FFTW_ESTIMATE);
    for(int i=0;i<n;i++)a[i]=(double)(i%7)-3.0;
    long w=1;double t=0;
    for(;;){double t0=jetzt();for(long k=0;k<w;k++){fftw_execute(hin);fftw_execute(rueck);}t=jetzt()-t0;
      if(t>0.02)break;w*=2;}
    double best=t/w;
    for(int r=0;r<4;r++){double t0=jetzt();for(long k=0;k<w;k++){fftw_execute(hin);fftw_execute(rueck);}
      double x=(jetzt()-t0)/w;if(x<best)best=x;}
    printf("%d %.6e\n",n,best);
    fftw_destroy_plan(hin);fftw_destroy_plan(rueck);fftw_free(a);fftw_free(b);
  }
  return 0;}
"""


def messen(von: int, bis: int) -> dict[int, float]:
    with tempfile.TemporaryDirectory(prefix="kc-fft-") as d:
        quelle, programm = Path(d) / "fft.c", Path(d) / "fft"
        quelle.write_text(C, encoding="utf-8")
        subprocess.run(["gcc", "-O2", "-o", str(programm), str(quelle), "-lfftw3", "-lm"], check=True)
        aus = subprocess.run([str(programm), str(von), str(bis)], check=True, capture_output=True, text=True).stdout
    return {int(n): float(t) for n, t in (z.split() for z in aus.splitlines())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--von", type=int, default=40, help="kleinste Punktzahl")
    ap.add_argument("--bis", type=int, default=1300, help="größte Punktzahl")
    ap.add_argument("--ziel", type=Path, default=ZIEL, help="Ausgabedatei")
    a = ap.parse_args(argv)
    werte = messen(a.von, a.bis)
    try:
        cpu = next(z.split(":", 1)[1].strip() for z in Path("/proc/cpuinfo").read_text().splitlines()
                   if z.startswith("model name"))
    except (OSError, StopIteration):
        cpu = platform.processor() or None
    d = {"beschreibung": "Zeit einer Hin- und Rücktransformation FFTW_REDFT00 (FFTW_ESTIMATE) je Punktzahl nx+1, "
                         "ein Kern; gemessen mit scripts/fft_messen.py",
         "einheit": "s", "cpu": cpu, "gemessen_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "punkte": {str(n): float(f"{t:.4e}") for n, t in sorted(werte.items())}}
    a.ziel.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(werte)} Längen geschrieben: {a.ziel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
