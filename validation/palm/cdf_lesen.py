#!/usr/bin/env python3
"""Klassische NetCDF-Dateien (CDF-1 und CDF-2, 64-bit offset) nur mit numpy lesen.

Ersatz, wo netCDF4 nicht verfügbar ist. Umgesetzt nach der Formatbeschreibung
„NetCDF Classic and 64-bit Offset File Formats“ (Unidata). Nur lesend.
"""
from __future__ import annotations

import struct
from pathlib import Path

import numpy as np

TYPEN = {1: ">i1", 2: "S1", 3: ">i2", 4: ">i4", 5: ">f4", 6: ">f8"}
GROESSE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 4, 6: 8}


class CDF:
    def __init__(self, pfad: str | Path):
        self.raw = Path(pfad).read_bytes()
        if self.raw[:3] != b"CDF" or self.raw[3] not in (1, 2):
            raise ValueError("kein klassisches NetCDF (CDF-1/2)")
        self.offset64 = self.raw[3] == 2
        self.pos = 4
        self.numrecs = self._i4()
        self.dims = self._dims()
        self.attrs = self._atts()
        self.vars = self._vars()
        rec = [v for v in self.vars.values() if v["record"]]
        self.recsize = sum(v["vsize"] for v in rec)
        if len(rec) == 1:  # Sonderfall der Spezifikation: kein Auffüllen
            v = rec[0]
            self.recsize = int(np.prod([self.dims[d][1] for d in v["dims"][1:]] or [1])) * GROESSE[v["typ"]]

    def _i4(self):
        v = struct.unpack(">i", self.raw[self.pos:self.pos + 4])[0]; self.pos += 4; return v

    def _off(self):
        f = ">q" if self.offset64 else ">i"; n = 8 if self.offset64 else 4
        v = struct.unpack(f, self.raw[self.pos:self.pos + n])[0]; self.pos += n; return v

    def _name(self):
        n = self._i4(); s = self.raw[self.pos:self.pos + n].decode("utf-8", "replace")
        self.pos += (n + 3) // 4 * 4; return s

    def _dims(self):
        tag, n = self._i4(), self._i4(); out = []
        for _ in range(n):
            out.append((self._name(), self._i4()))
        return out

    def _atts(self):
        tag, n = self._i4(), self._i4(); out = {}
        for _ in range(n):
            name = self._name(); typ = self._i4(); k = self._i4()
            nbytes = k * GROESSE[typ]; data = self.raw[self.pos:self.pos + nbytes]
            self.pos += (nbytes + 3) // 4 * 4
            out[name] = data.decode("utf-8", "replace") if typ == 2 else np.frombuffer(data, TYPEN[typ]).tolist()
        return out

    def _vars(self):
        tag, n = self._i4(), self._i4(); out = {}
        for _ in range(n):
            name = self._name(); nd = self._i4(); dimids = [self._i4() for _ in range(nd)]
            atts = self._atts(); typ = self._i4(); vsize = self._i4(); begin = self._off()
            record = bool(dimids) and self.dims[dimids[0]][1] == 0
            out[name] = dict(dims=dimids, attrs=atts, typ=typ, vsize=vsize, begin=begin, record=record)
        return out

    def dimnamen(self, var: str) -> list[str]:
        return [self.dims[d][0] for d in self.vars[var]["dims"]]

    def __getitem__(self, var: str) -> np.ndarray:
        v = self.vars[var]; dt = np.dtype(TYPEN[v["typ"]])
        form = [self.dims[d][1] for d in v["dims"]]
        if not v["record"]:
            n = int(np.prod(form or [1]))
            a = np.frombuffer(self.raw, dt, n, v["begin"]).reshape(form or ())
        else:
            innen = form[1:]; n = int(np.prod(innen or [1]))
            a = np.stack([np.frombuffer(self.raw, dt, n, v["begin"] + r * self.recsize).reshape(innen)
                          for r in range(self.numrecs)]) if self.numrecs else np.empty([0] + innen, dt)
        a = a.astype(float) if dt.kind == "f" else a
        fill = v["attrs"].get("_FillValue")
        if fill is not None and dt.kind == "f":
            a = np.where(a == fill[0], np.nan, a)
        elif dt.kind == "f":
            # ohne _FillValue gilt der netCDF-Standardfüllwert (NC_FILL_FLOAT/DOUBLE = 9.9692099683868690e+36),
            # wie netCDF4 ihn maskiert; hier als Schwelle, da float32 und float64 leicht abweichen
            a = np.where(np.abs(a) >= 9.9692e36, np.nan, a)
        return a


if __name__ == "__main__":
    import sys
    c = CDF(sys.argv[1])
    print("Dimensionen:", c.dims, "Records:", c.numrecs)
    for k, v in c.vars.items():
        print(f"  {k}{tuple(c.dimnamen(k))}")
