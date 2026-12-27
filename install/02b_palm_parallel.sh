#!/bin/bash
# Paralleles NetCDF für PALM (KlimaCheck 0.2, ADR 0006): netcdf-fortran gegen das parallele NetCDF-C bauen und PALM
# als zweite Konfiguration gfortran_parallel übersetzen. Der serielle Build gfortran_default bleibt unverändert.
#
# Warum: Die PALM-Flächenausgabe (surface_data_output_mod.f90 Z. 1297–1300) legt ihre Datei immer mit
# NF90_NETCDF4 + NF90_MPIIO an. Das NetCDF-Paket der Distribution ist gegen serielles HDF5 gebaut (beobachtet unter
# Ubuntu 24.04: libnetcdf19t64, libnetcdff7, nc-config --has-parallel4: no); PALM brach deshalb mit NCF5550 ab
# (Ausgabetest 07.12.2026). Unterstützte Systeme: install/systeme.txt.
#
# Voraussetzung (Debian oder Ubuntu, mit Administratorrechten):  sudo apt install libnetcdf-mpi-dev libhdf5-mpi-dev
# Die Pakete liefern NetCDF-C parallel (Quellpaket netcdf-parallel; unter Ubuntu 24.04 Version 4.9.0) und HDF5 mit
# OpenMPI, aber keine parallele Fortran-Schnittstelle; die baut dieses Skript aus dem Unidata-Quellarchiv in einen
# eigenen Ordner.
#
#   bash install/02b_palm_parallel.sh            # baut, prüft paralleles Schreiben, legt gfortran_parallel an
#                                                  (Teil von install/installieren.sh für Rechen- und Einzelknoten)
#   KC_MAKE_J=8 bash install/02b_palm_parallel.sh  # weniger gleichzeitige Übersetzer (Vorgabe 4)
#   KC_PALM_STUFE=nativ KC_PALM_STUFE_BESTAETIGT=1 bash install/02b_palm_parallel.sh
#                                                  # zusätzlich eine Fassung nach CPU-Stufe (unbeaufsichtigt)
# CPU-Stufe (creu 25.12.2026, Schritt 5): Vor dem Setzen der Compileroptionen fragt das Skript CPU und Compiler ab
# (klimacheck_core.palm_stufe). Am Terminal ohne KC_PALM_STUFE fragt es nach der Stufe und einer Bestätigung; ohne
# Terminal, ohne Antwort oder bei unbekannter CPU bleibt es konservativ. Eine Stufe bekommt eine eigene Konfiguration
# und ein eigenes MAKE_DEPOSITORY (gfortran_parallel_<stufe>); die konservative Fassung bleibt die Vorgabe.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/lib.sh"
install_vorgaben

NETCDFF_VERSION="4.5.4"   # wie das serielle Distributionspaket libnetcdff7 unter Ubuntu 24.04 (4.6.0+really4.5.4)
NETCDFF_URL="https://downloads.unidata.ucar.edu/netcdf-fortran/${NETCDFF_VERSION}/netcdf-fortran-${NETCDFF_VERSION}.tar.gz"
NETCDFF_SHA256="${NETCDFF_SHA256:-0a19b26a2b6e29fab5d29d7d7e08c24e87712d09a5cafeea90e16e0a2ab86b81}"   # Abruf 2026-12-07, Unidata
NC_MPI_INC="${KC_NC_MPI_INC:-/usr/lib/x86_64-linux-gnu/netcdf/mpi/include}"   # dpkg -L libnetcdf-mpi-dev
NC_MPI_LIB="${KC_NC_MPI_LIB:-/usr/lib/x86_64-linux-gnu/netcdf/mpi}"
PREFIX="${KC_NETCDFF_MPI:-$KC_DEV/_palm_libs/netcdf-fortran-${NETCDFF_VERSION}-mpi}"
J="${KC_MAKE_J:-4}"
QUELLE="$KC_DEV/_palm_libs/src"
CFG_SER="$KC_PALM_ARBEIT/.palm.config.gfortran_default"
CFG_PAR="$KC_PALM_ARBEIT/.palm.config.gfortran_parallel"

for w in mpif90 mpicc mpirun curl make sha256sum; do gibt "$w" || fehler "$w fehlt"; done
[ -f "$NC_MPI_INC/netcdf_par.h" ] && [ -e "$NC_MPI_LIB/libnetcdf.so" ] \
  || fehler "Paralleles NetCDF-C fehlt: sudo apt install libnetcdf-mpi-dev libhdf5-mpi-dev"
[ -f "$CFG_SER" ] || fehler "Serielle PALM-Konfiguration fehlt: $CFG_SER (install/02_palm.sh)"
export PATH="$KC_PALM_BUILD/bin:$PATH"
mpi_ohne_netz           # Probe mit mpirun auch ohne Netz (lib.sh, laufzeit.MPI_OHNE_NETZ)
gibt palmbuild || fehler "palmbuild fehlt (install/02_palm.sh)"

palm="$KC_PALM_ARBEIT/MAKE_DEPOSITORY_gfortran_parallel/palm"
bindung_pruefen() {   # Build-Prüfung: paralleles netcdf-fortran gebunden, kein serielles HDF5, keine fehlende Bibliothek
  local b; b="$(ldd "$palm" 2>&1 | grep -v '^\s*rrtmg/' | grep -E 'netcdf|hdf5|not found')" || true   # rrtmg: relativ, im Lauf
  ! grep -q "hdf5_serial\|not found" <<< "$b" && grep -q "$PREFIX/lib/libnetcdff" <<< "$b"
}
gebaut=0

# 1. netcdf-fortran gegen das parallele NetCDF-C
if [ -f "$PREFIX/lib/libnetcdff.so" ]; then
  log "netcdf-fortran parallel vorhanden: $PREFIX"
else
  gebaut=1
  mkdir -p "$QUELLE"
  archiv="$QUELLE/netcdf-fortran-${NETCDFF_VERSION}.tar.gz"
  if [ ! -f "$archiv" ]; then
    log "netcdf-fortran ${NETCDFF_VERSION} herunterladen: $NETCDFF_URL"
    lauf curl -fL --retry 3 -o "$archiv.tmp" "$NETCDFF_URL"
    mv -f "$archiv.tmp" "$archiv"
  fi
  summe="$(sha256sum "$archiv" | cut -d' ' -f1)"
  if [ -n "$NETCDFF_SHA256" ]; then
    [ "$summe" = "$NETCDFF_SHA256" ] || fehler "Prüfsumme netcdf-fortran falsch: $summe (erwartet $NETCDFF_SHA256)"
  else
    log "Prüfsumme netcdf-fortran ${NETCDFF_VERSION} (noch nicht festgeschrieben): $summe"
  fi
  printf 'Quelle: %s\nAbruf: %s\nSHA-256: %s\nLizenz: UCAR/Unidata (siehe COPYRIGHT im Archiv)\nGebaut gegen: %s, %s\n' \
    "$NETCDFF_URL" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$summe" "$NC_MPI_LIB" "$(mpif90 --showme:version 2>&1)" \
    > "$QUELLE/HERKUNFT_netcdf-fortran-${NETCDFF_VERSION}.txt"
  bau="$QUELLE/netcdf-fortran-${NETCDFF_VERSION}"
  rm -rf "$bau"; lauf tar -xzf "$archiv" -C "$QUELLE"
  log "\$ configure netcdf-fortran (CC=mpicc FC=mpif90) --prefix=$PREFIX"
  ( cd "$bau" && CC=mpicc FC=mpif90 F77=mpif90 CPPFLAGS="-I$NC_MPI_INC" \
      LDFLAGS="-L$NC_MPI_LIB -Wl,-rpath,$NC_MPI_LIB" LIBS="-lnetcdf" \
      ./configure --prefix="$PREFIX" --disable-static ) >> "$KC_INSTALL_LOG" 2>&1 \
    || fehler "configure netcdf-fortran fehlgeschlagen (siehe $KC_INSTALL_LOG)"
  ( cd "$bau" && make -j "$J" && make install ) >> "$KC_INSTALL_LOG" 2>&1 \
    || fehler "Bau netcdf-fortran fehlgeschlagen (siehe $KC_INSTALL_LOG)"
  [ -f "$PREFIX/lib/libnetcdff.so" ] || fehler "netcdf-fortran: libnetcdff.so fehlt nach make install"
fi

# 2. Prüfen, dass paralleles Schreiben geht: dieselbe Art Aufruf wie die PALM-Flächenausgabe, mit 2 Prozessen.
#    Entfällt, wenn ein vorhandenes paralleles PALM die Build-Prüfung besteht (nichts neu übersetzen).
if [ "$gebaut" -eq 0 ] && [ -x "$palm" ] && bindung_pruefen; then
  log "Paralleles PALM vorhanden, Bindung geprüft: $palm"
else
probe="$(mktemp -d)"; trap 'rm -rf "$probe"' EXIT
cat > "$probe/probe.f90" <<'EOF'
program probe
  use mpi
  use netcdf
  implicit none
  integer :: ierr, nc, st, rang
  call MPI_INIT(ierr)
  call MPI_COMM_RANK(MPI_COMM_WORLD, rang, ierr)
  st = nf90_create('probe.nc', IOR(NF90_NETCDF4, NF90_MPIIO), nc, comm=MPI_COMM_WORLD, info=MPI_INFO_NULL)
  if (st /= NF90_NOERR) then
    if (rang == 0) print '(A)', 'FEHLER '//trim(nf90_strerror(st))
    call MPI_ABORT(MPI_COMM_WORLD, 1, ierr)
  end if
  st = nf90_close(nc)
  if (rang == 0) print '(A)', 'paralleles NetCDF4: ok'
  call MPI_FINALIZE(ierr)
end program probe
EOF
( cd "$probe" && mpif90 probe.f90 -I"$PREFIX/include" -L"$PREFIX/lib" -Wl,-rpath,"$PREFIX/lib" -lnetcdff \
    -L"$NC_MPI_LIB" -Wl,-rpath,"$NC_MPI_LIB" -lnetcdf -o probe ) >> "$KC_INSTALL_LOG" 2>&1 \
  || fehler "Probeprogramm ließ sich nicht übersetzen (siehe $KC_INSTALL_LOG)"
ausgabe="$(cd "$probe" && mpirun -n 2 ./probe < /dev/null 2>&1 | tail -3)"
log "Probe: $ausgabe"
grep -q "paralleles NetCDF4: ok" <<< "$ausgabe" || fehler "Paralleles Schreiben mit NetCDF4 geht nicht: $ausgabe"
fi

# 3. PALM-Konfiguration gfortran_parallel aus der seriellen ableiten: Fortran-Module und Bibliotheken der
#    parallelen Fassung zuerst; sonst unverändert
python3 - "$CFG_SER" "$CFG_PAR" "$PREFIX" "$NC_MPI_INC" "$NC_MPI_LIB" <<'EOF'
import sys
from pathlib import Path
ser, par, prefix, inc, lib = sys.argv[1:]
zeilen, ersetzt = [], {"compiler_options": 0, "linker_options": 0}
for z in Path(ser).read_text(encoding="utf-8").splitlines():
    teile = z.split(None, 1)
    key = teile[0].lstrip("%") if teile and teile[0].startswith("%") else None
    if key in ("compiler_options", "compiler_options_rrtmg"):
        z = f"{teile[0]:<24} {teile[1].replace('-I /usr/include', f'-I {prefix}/include -I {inc} -I /usr/include', 1)}"
        ersetzt["compiler_options"] += 1
    elif key in ("linker_options", "linker_options_rrtmg"):
        alt = "/usr/lib/x86_64-linux-gnu/libnetcdff.so"
        if alt not in teile[1]:
            sys.exit(f"{ser}: {key} ohne {alt}")
        neu = f"-L{prefix}/lib -Wl,-rpath,{prefix}/lib -lnetcdff -L{lib} -Wl,-rpath,{lib} -lnetcdf"
        z = f"{teile[0]:<24} {teile[1].replace(alt, neu)}"
        ersetzt["linker_options"] += 1
    zeilen.append(z)
if ersetzt != {"compiler_options": 2, "linker_options": 2}:
    sys.exit(f"{ser}: unerwarteter Aufbau {ersetzt}")
kopf = ("# Abgeleitet von .palm.config.gfortran_default durch install/02b_palm_parallel.sh: paralleles NetCDF "
        f"({prefix}, {lib})")
inhalt = kopf + "\n" + "\n".join(zeilen) + "\n"
if not Path(par).is_file() or Path(par).read_text(encoding="utf-8") != inhalt:
    Path(par).write_text(inhalt, encoding="utf-8")
EOF
[ -f "$CFG_PAR" ] || fehler "Konfiguration $CFG_PAR nicht geschrieben"
log "Konfiguration bereit: $CFG_PAR"

# 4. PALM übersetzen und Bindung prüfen
if [ -x "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_gfortran_parallel/palm" ]; then
  log "MAKE_DEPOSITORY_gfortran_parallel vorhanden (zum Neubau den Ordner entfernen)"
else
  gebaut=1
  log "\$ cd $KC_PALM_ARBEIT && palmbuild -v -c gfortran_parallel"
  ( cd "$KC_PALM_ARBEIT" && palmbuild -v -c gfortran_parallel < /dev/null ) >> "$KC_INSTALL_LOG" 2>&1 \
    || fehler "palmbuild gfortran_parallel fehlgeschlagen (siehe $KC_INSTALL_LOG)"
fi
[ -x "$palm" ] || fehler "palmbuild hat kein ausführbares PALM erzeugt"
bindung="$(ldd "$palm" | grep -E 'netcdf|hdf5')"
log "Bibliotheken von $palm:"; log "$bindung"
grep -q "hdf5_serial" <<< "$bindung" && fehler "PALM ist noch gegen serielles HDF5 gebunden"
grep -q "$PREFIX/lib/libnetcdff" <<< "$bindung" || fehler "PALM nutzt nicht das parallele netcdf-fortran"
log "PALM parallel bereit: palmrun -c gfortran_parallel (Arbeitsordner $KC_PALM_ARBEIT)"
if [ "$gebaut" -eq 0 ]; then log "PALM parallel vorhanden, übersprungen: netcdf-fortran $PREFIX, $palm geprüft"; fi

# 5. Zusätzliche Fassung nach CPU-Stufe (creu 25.12.2026): CPU und Compiler abfragen, Probeprogramm je Stufe; eine
#    optimierte Stufe nur nach ausdrücklicher Bestätigung (Terminal oder KC_PALM_STUFE_BESTAETIGT=1)
stufe_py=(env PYTHONPATH="$H/../core" python3 -m klimacheck_core.palm_stufe)
wahl=(waehlen --compiler gfortran)
if [ -n "${KC_PALM_STUFE:-}" ]; then wahl+=(--stufe "$KC_PALM_STUFE"); fi
if [ "${KC_PALM_STUFE_BESTAETIGT:-0}" = 1 ]; then wahl+=(--bestaetigt); fi
if [ "${KC_PALM_STUFE:-}" = konservativ ] || { [ -z "${KC_PALM_STUFE:-}" ] && [ ! -t 0 ]; }; then
  stufe=konservativ          # ohne Terminal und ohne Angabe: keine Abfrage, nichts übersetzt
else
  lauf "${stufe_py[@]}" abfragen --compiler gfortran        # Ergebnis der Abfrage ins Installationsprotokoll
  # Abfrage und Rückfrage auf dem Terminal (stderr), gewählte Stufe auf stdout
  stufe="$("${stufe_py[@]}" "${wahl[@]}")" \
    || fehler "PALM-Stufe nicht gebaut (Meldung oben); die konservative Fassung ist bereit"
fi
log "PALM-Stufe gewählt: $stufe"
if [ "$stufe" = konservativ ]; then
  log "PALM-Stufe: konservativ (gfortran-Vorgabe -march=x86-64 -mtune=generic), keine zusätzliche Fassung"
else
  konf_s="gfortran_parallel_$stufe"
  cfg_s="$KC_PALM_ARBEIT/.palm.config.$konf_s"
  dep_s="$KC_PALM_ARBEIT/MAKE_DEPOSITORY_$konf_s"
  [ ! -L "$dep_s" ] || fehler "$dep_s ist ein Link; eine Stufe braucht ein eigenes Depository"
  lauf "${stufe_py[@]}" ableiten "$CFG_PAR" "$cfg_s" "$stufe"
  if [ -x "$dep_s/palm" ]; then
    log "MAKE_DEPOSITORY_$konf_s vorhanden (zum Neubau den Ordner entfernen)"
  else
    log "\$ cd $KC_PALM_ARBEIT && palmbuild -v -c $konf_s"
    ( cd "$KC_PALM_ARBEIT" && palmbuild -v -c "$konf_s" < /dev/null ) >> "$KC_INSTALL_LOG" 2>&1 \
      || fehler "palmbuild $konf_s fehlgeschlagen (siehe $KC_INSTALL_LOG); die konservative Fassung bleibt"
  fi
  [ -x "$dep_s/palm" ] || fehler "palmbuild hat für $konf_s kein ausführbares PALM erzeugt"
  lauf "${stufe_py[@]}" metadaten "$KC_PALM_ARBEIT" "$konf_s" "$stufe" --compiler gfortran
  lauf "${stufe_py[@]}" pruefen "$KC_PALM_ARBEIT" "$konf_s"
  log "PALM-Stufe $stufe bereit: palmrun -c $konf_s; Vorgabe bleibt gfortran_parallel, bis KC_PALM_STUFE_VORGABE=1 bestätigt ist"
fi
