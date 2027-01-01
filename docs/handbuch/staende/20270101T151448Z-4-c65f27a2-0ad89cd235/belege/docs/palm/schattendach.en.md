# Shade roof

[Deutsch](schattendach.md)

Status: 31 December 2026. Scope and grid mapping follow
[DECISIONS (German)](../../DECISIONS.md#schattendach-als-maßnahme-mit-freiem-luftraum-darunter-31122026).
The intervention represents a horizontal opaque roof. Permeable shade
sails and electrical PV output are outside its scope. Thermal accuracy
against measurements has not been demonstrated.

## Use and storage

In an editable scenario, select **Shade roof**, enter the underside height
in metres above local ground and draw a rectangle, polygon or circle.
Choose an existing package roof construction or explicitly use PALM bridge
defaults. Height **0** removes the roof within the drawn area. Existing
building cells are skipped; a subsequent new building replaces the shade
roof in its footprint. The surface and soil profile below remain.

The intervention is saved immediately and applied again on loading. Blue
map markings identify roof cells; cell readings show underside height and
roof construction alongside the ground information. These markings are
not computed shadows. Scenario copies and undo use the regular
intervention workflow.

Separate `schattendach_unterkante` and `schattendach_code` grids survive
package storage, cropping, horizontal refinement and padding. New buffer
cells have no roof. The frozen domain export contains both grids.
GeoPackage model cells link the selected package construction through
`schattendach_ref`, separately from `boden_ref`. Old packages need no
additional files.

## PALM mapping and limitations

When roofs are present, `palm_treiber.schattendach_geometrie` writes
`buildings_3d` with `lod=2`, the PALM `z` axis, separate `building_id`
values and `building_type=7`. The bound
[PALM source](../literatur/literatur.md#palm_src_docs_25_10), commit
`d0c15822`, reads this interface in `topography_mod.f90`, lines 767–803.
PALM uses the 3D geometry when both 2D and 3D fields are present. Lines
2034–2073 preserve terrain below type 7 and place the body above local
terrain without filling the air space underneath. The height axis follows
`init_grid.f90`, lines 312–315. No PALM source code is copied or changed
(PALM licence: GPL-3.0).

The underside is rounded up to the next vertical grid boundary. The
numerical roof occupies exactly one grid layer. This is not a physical
material thickness; the selected thermal construction is separate. The
build report records entered and exported underside, top, cell count and
use of bridge defaults. The same information reaches the interface and
reports through `palm_anpassungen`. The numerical roof top contributes to
domain height using the selected vertical spacing.

Ordinary buildings remain filled bodies in the combined 3D field. No 3D
building fields are added without a shade roof. Shade roof surfaces are
fully solid, with no window or green fraction. PALM computes radiation and
heat exchange. Representing a solid body does not demonstrate thermal
accuracy for a thin fabric. The
[BfS report](../literatur/literatur.md#suehring2024_uv_sonnenschutz),
whose scope is discussed in DECISIONS, provides no transferable thermal
accuracy evidence for that use.

## Checks

The [test recipe (German)](../werkzeuge.md#16-schattendach-prüfen)
separates analytical geometry, package/export, API and JavaScript checks
from the real browser workflow. Executed checks and remaining evidence
are recorded in [STATE (German)](../../STATE.md). Building inputs is
neither a PALM run nor scientific validation.
