# Comparison report

<!-- source-sha256: 62d3193a059c54938140c186ff1fa21625c60b47e82682e6b2a014622fbab085 -->

German source: [vergleichsbericht.md](vergleichsbericht.md).

The command `python -m klimacheck_web.bericht BASIS_LAUF --vergleich SZENARIO_LAUF`
defines the roles. The report calculates **Base run − Scenario run**.
Positive temperature differences mean lower
values (cooling) in the scenario run. Both HTML language versions and the JSON
identify the runs and the calculation direction.

## Spatial reference

The map API and comparison report check the same stored core grid:
raster shape, coordinate reference system and affine raster transformation must
match. The basis is the INPUT static file and stored core mask, not
the project state, which may have changed since. A missing or differing spatial reference
blocks the comparison report. Different computational buffers are allowed if
the evaluated core is identical.

## Time and interpretation

The report pairs by local time (since 28 December 2026, `bericht.zeitpaare`): the local time
of an output is `ortszeit_null_h + zeit_s/3600`, without modulo 24, as in the map
in `server.ergebnis`. A pair is formed only if both outputs are each other's
nearest neighbour (the earlier one in a tie) and no more than
`ergebnisse.VERGLEICHSTOLERANZ_S` (936 s) apart; each output is
used at most once. Example: base 12:00, 12:15, 12:30, 12:45 versus
scenario 12:15, 12:30, 12:45, 13:00 gives three pairs with a gap of 0; 12:00 and
13:00 remain unpaired. The difference bands of the QGIS export pair using
the same function. Each row carries
both indices (`index_a`, `index_b`) and both model local times. Unpaired outputs
receive no metrics; the report lists their number and times for each
variable (JSON `unterschiede.ohne_partner`). If there is no pair at all, text
appears instead of the table. The same tolerance applies to the map, daily cycle, cross sections, QGIS export and the
interface (`/api/groessen`, field `vergleichstoleranz_s`).

If the runs calculate different days (local date of model time 0 from
`origin_utc` and `ortszeit.utc_versatz` in `fall.json`, `ergebnisse.lauftag`),
the map, daily cycle, comparison report and QGIS export name both days
(notice `day_differs`). This is only a notice, not a block; if the
information is missing, it is omitted. An assessment of a measure's effect still requires
comparable computational conditions. The interactive map view calculates
A − B in the selected order.

## Storage and web retrieval

New reports are called `<basis>__<szenario>_vergleich.*` and are stored in `vergleich/`
of the base run. Both HTML language versions
(`.de.html`, `.en.html`), `.json` and `.sha256` are generated together from the same JSON data and are not
overwritten. Retrieval makes the report available once the manifest is published.
After an interruption, a repeated call resumes publication.
Archived reports and older `*_ist_minus_soll.*` files
remain unchanged and readable. The JSON metadata `comparison` identifies
`base_run`, `scenario_run`, `direction` (`base_minus_scenario`) and
`time_pairing` (`local_time`; reports before 28 December 2026: `output_index`).

Under **Compare simulations**, the comparison report for A
(base run) and B (scenario run) can be generated when needed (`POST /api/lauf/vergleichsbericht`)
and opened in the selected interface language (`GET /api/lauf/vergleichsbericht`,
checked against the `.sha256` file). Read-only access (observers, guests,
admin view as an access role) opens existing comparison reports without write access.

## Limitations (28 December 2026)

The moisture information for each run comes from `<fall>_fall.json`. The
report preferentially shows `boden.feuchte_gerechnet_m3m3`. These are the values after
limiting to the saturation of the dominant soil type for soil initialisation.
If limiting occurred, the report also states the entered values. The
actual limiting in PALM occurs per surface and layer.
If the information is absent from the case, “not saved” appears (B19).
An entered initial profile may come from measurements. The provenance
of the entered values cannot be inferred from this report row.
If either run has PALM-BIO outputs, the report names their incorrect
input values (`comparison_report.limit.palm_bio`, B21).
