# Building and maintaining the manuals

The build combines the 38 registered source documents, existing language
catalogues and graphics into two volumes. Volume 1 is the user manual;
volume 2 also covers administration, installation and methods. Both volumes
are provided in German and English as Markdown and PDF. The online help
continues to use `web/hilfe_bauen.py`. [Deutsch](README.md)

## Build and verification

Run from the repository root with Python 3, `jsonschema` and `fitz`
(PyMuPDF), plus the existing Python dependencies of the help builder and
material-list generator. The external tools are `pandoc`, `xelatex`,
`rsvg-convert`, `pdfinfo` and `fc-match`; the fonts are DejaVu Serif, Sans
and Sans Mono. The builder does not install packages.

```bash
python3 scripts/handbuch_quellen.py
python3 scripts/handbuch_bauen.py --streng-sprache
python3 scripts/handbuch_bauen.py --pruefen
```

`--streng-sprache` requires a current English counterpart for every selected
German block. Without it, a missing or outdated translation leaves the German
text with a visible notice and a manifest entry. `--sprache de` or
`--sprache en` restricts the languages; build the normal delivery without
this restriction. `--ziel /another/directory` changes the output root.

Each successful generation resides in `staende/<run-id>-<source-hash>/`.
The relative symlink `aktuell` points to the last complete generation.
It contains `band1.de.md`, `band1.de.pdf`, `band1.en.md`, `band1.en.pdf`
and the equivalent four files for volume 2. Distribute the whole generation,
including `grafiken/`, `belege/`, licences and `handbuch_manifest.json`.
Markdown files depend on these relative asset paths.

The build uses a temporary source snapshot. Source changes during the build
prevent publication. A file lock serialises builds at the same target;
manifest readers wait for a writing build. On failure, `aktuell` keeps
pointing to the previous generation. Other builds' work directories are
preserved. A hard interruption may leave `.gen-*` directories for inspection.
The persistent `.handbuch.lock` file does not itself indicate an active lock.

## Maintaining sources and translations

`handbuch_quellen.json` binds files and blocks by SHA-256 and exact text
boundaries. Each block belongs to either or both volumes, or is explicitly
excluded with a reason. German and English have separate block addresses.
Language assignments are stored before rendering, including the mixed-language
installation instructions.

After a substantive change, update the German source and its English
counterpart. New counterparts use adjacent `*.en.md` paths, or `docs/web/en/`
for web help. Their `source-sha256` comment records the hash of the complete
German file. Update it only after comparing the contents. See the complete
inventory and maintenance rules in
[Language and messages](../i18n/README.md#englische-handbuchquellen).

Generate both material-list languages from the same unchanged input data:

```bash
PYTHONPATH=core:web python3 scripts/gui_materialliste.py --sprache de
PYTHONPATH=core:web python3 scripts/gui_materialliste.py --sprache en
python3 scripts/handbuch_quellen.py --schreiben
python3 scripts/handbuch_quellen.py
```

`--schreiben` creates explicit block boundaries and language pairs using
the editorial register in `scripts/handbuch_quellen.py`. Review the configuration
diff, particularly after changes to headings or structure. Fresh hashes do
not establish substantive agreement. Then run the bibliography synchronisation,
documentation checks, help build and manual build; see [Tools](../werkzeuge.en.md).

## Evidence and limits

The manifest records source commit, working-tree changes, product version
from `web/klimacheck_web/version.py`, build date, input/output hashes,
block assignments, language fallbacks, citation locations, graphic pairs,
tool versions, font hashes and PDF checks. Citations are collected from
selected Markdown blocks and structured material/parameter catalogues before
replacing source bibliography sections. The four run-management diagrams use
editorial Draw.io/SVG pairs whose embedded models are compared.

Checks cover book anchors, local references, PDF destinations, missing glyphs
and text outside page bounds. Typesetting warnings remain visible in the
manifest and `*.druck.log`. Technical build checks do not constitute scientific
validation or complete editorial acceptance. Current evidence is recorded
in [STATE.md](../../STATE.md).
