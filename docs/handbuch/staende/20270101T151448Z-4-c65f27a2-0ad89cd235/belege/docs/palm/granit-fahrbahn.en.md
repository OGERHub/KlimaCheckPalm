# Granite paving: albedo from the literature

[Deutsch](granit-fahrbahn.md)

The material database uses the values in Table C.1 of Kotthaus et al. (2014)
for the albedo of both granite paving classes. These literature values
superseded the earlier estimates based on photographs.

## Granite roadway

`granit_fahrbahn`, code 16, uses a broadband albedo of **0.28**, the mean
of samples G002 (0.34) and G005 (0.22).

## Granite parking bay

`granit_parktasche`, code 17, uses a broadband albedo of **0.22** from
sample G005.

The catalogue binds each albedo to its material database entry. The remaining
pavement parameters use PALM pavement type 5.

This mapping describes the catalogue defaults. Package-specific materials
and the saved material state of a built case are separate states; correcting
the documentation does not change their numerical values.

[Kotthaus et al. (2014)](../literatur/literatur.md#kotthaus2014) ·
[Material database](../../core/klimacheck_core/materialdatenbank.json) ·
[Material catalogue](../../core/klimacheck_core/materialkatalog_v0_1.json).
