# facade

Use when a 3D city/map view needs procedural building facades — seven building
styles (brick, render, glass, grid, warehouse, civic, siding) with fitted
window grids, storefront strips with legible pseudo-lettering signage, roof
materials, room-based lit-window emissive tiles, tangent-space wall normal
maps, ORM (occlusion/roughness/metalness) maps, 1024² world-UV detail tiles
with height in alpha, PBR material parameters for gpu3d material v2/v3/v14
(ORM slot 5, detail overlay slot 9 + detail layer B slot 8 + parallax from
slot-9 alpha, env face-set), batched box geometry extras (cornice, parapet,
balconies, bay windows, corner quoins and downpipes, entrance steps/canopy,
roof units, pitched roofs) AND polygon-footprint buildings (exact-ring walls,
exact-ring flat roofs with optional holes, OBB gable/hip, distance-field hip,
saw-tooth, mansard roofs with closed overhangs), day-interior layering and
LOD bands (near / mid / far) — without any model files or textures shipped
with the app.

Status: **v0.13.0 — dome + onion roof forms and hero extras (Wave 17 P4 T4.2).
Two additions, both additive: (A) **`ROOF_DOME` 13 / `ROOF_ONION` 14**
(`ROOF_COUNT` 15, `roof_id`/`roof_name` names `dome`/`onion`), lathed roof
forms on the polygon path — dome = 1.2 m drum + hemisphere of radius
`min(w, d) * 0.42` (segments 16 × rings 6, **208 tris**), onion = bulbous →
waist → pointed lathe of radius `min(w, d) * 0.36`, height `1.6 * r`
(16 × 8, **240 tris**); both explicit-tag only (`default_roof_form` never
picks them), outward winding, u-around / v-up UVs, centre at the footprint
(OBB) centre, base at the roof height; (B) **`hero.blood` hero extras**:
`HeroExtras` / `HeroExtras.none()` / `hero_extras_for(words)` /
`add_hero_extras(cm, spec, hx) -> u64` (spire 40 tris, colonnade
`4*cols*16 + 16` tris, dome 208, onion 240 — appended into the existing
extras tint slots `SLOT_COPPER` / `SLOT_STONE_MID` / `SLOT_SLATE`, no new
slots, deterministic, no RNG) and the bespoke massing hook `BespokePart` /
`add_bespoke_parts(cm, parts) -> BespokeApplied { tris, applied, rejected }`
(validates slot, array shapes, index range and finite coords; appends valid
parts into `cm.extras[slot]` with re-based indices). 149 tests (11 new in
`tests/facade_v013_tests.blood`). v0.12.0 — seven new OBB roof forms (`ROOF_GAMBREL` 6, `ROOF_SALTBOX` 7, `ROOF_SKILLION` 8, `ROOF_HALF_HIP` 9, `ROOF_PYRAMID` 10, `ROOF_CONE` 11, `ROOF_SPIRE` 12; `ROOF_COUNT` 13) with `obb_gambrel`/`obb_saltbox`/`obb_skillion`/`obb_half_hip`/`obb_pyramid`/`obb_cone`/`obb_spire` meshers, `roof_id`/`roof_name` names (`gambrel`, `saltbox`, `skillion`, `half_hip`, `pyramid`, `cone`, `spire`), complex-footprint fallback list extended, far-LOD prism unchanged (pitched → gable/hip prism). v0.11.0** (Blood 0.0.19; Wave 16 **facade v0.11.0** — two things:
(A) **curtain-wall pane fill** for `STYLE_GLASS` towers (`curtain.blood`:
`CurtainWallOpts`, `curtain_wall_fill` / `curtain_wall_fill_face` ->
`FacadeFill` with glass + spandrel quads per upper floor, vertical mullion +
transom strips, glass/spandrel/mullion material split, wall-space metre UVs,
per-pane `pane_var` grid, 100 % bay x floor coverage — the 0G3 blocker for
the loop tower's open bays; AC18); (B) **15-word sign atlas** (2 x 8 grid of
1024x512 cells in a **2048x4096** albedo with half-res 1024x2048 normal +
emissive, `KIT_SIGN_COUNT 15`, `KIT_KIND_COUNT 21`: cells 0..2 = baked
BAKERY / COFFEE / BOOKS, cells 3..14 = the 12 cross-site OSM words drawn by
`sign_word_board`; ink bounds 15/15 with 12 px keyed pad; `sign_cell_word`,
`sign_atlas_cells_v11`, `SIGN_ATLAS_V11_W/H`). Carried forward from v0.10.1:
sign-cell ink-bounds contract `SIGN_CELL_INK_MARGIN_PX 8`; from v0.10.0:
native kit atlas (2048² albedo + 2048² normal + 1024² ORM + 1024² emissive;
byte-identical), recessed door openings (`DoorUnit` reveal 0.20 m, interior
0.40 m, `cast_shadow = true`), R-DOOR frontage invariant, sign spill decals,
aspect-locked cornice / shutter / awning / sign (`SignFit.LockAspect`),
995/995 roofline kept; **137 tests**). Pure library:
no services (`grep -n "needs\s*{" src/` is empty), deterministic, no
rendering/GPU types, no sky or app vocabulary. Depends on `geom` (`Vec3`) and
`png` (`png.encode` / `png.Image` for PNG helpers and fixtures). gpu3d v0.13
material parameters are emitted as numeric blocks (`StyleMaterial`) and
linear ORM/detail textures — the consumer uploads them and sets
`MeshOpts.orm_texture` / `detail_texture` / `set_env`.

```
Dep { name: "geom" }
Dep { name: "png" }
```

## Contract

All items live in `namespace facade`. Inputs are numbers/records; outputs are
owned values (`TexRgba` RGBA8 buffers, `MeshBuf` flat-shaded triangle buffers,
`CityMesh` batches of them). Nothing touches the filesystem or a device; every
function is deterministic for its arguments (seeded extras use the caller's
`seed`). See `docs/known-issues.md` for accepted limits.

### Styles (`styles.blood`)

```
STYLE_BRICK=0  STYLE_RENDER=1  STYLE_GLASS=2  STYLE_GRID=3  STYLE_WAREHOUSE=4  STYLE_CIVIC=5  STYLE_SIDING=6
STYLE_COUNT=7  VARIANTS=4

ROOF_FLAT=0  ROOF_GABLE=1  ROOF_HIP=2  ROOF_SAW_TOOTH=3  ROOF_MANSARD=4  ROOF_DF_HIP=5  ROOF_AUTO=99  ROOF_COUNT=6
roof_id(name) -> u64      // "flat" | "gable" | "hip" | "saw_tooth" | "mansard" | "df_hip" (typology names)
roof_name(roof) -> str    // canonical name; unknown ids clamp to "flat"

LOD_NEAR=0  LOD_MID=1  LOD_FAR=2  LOD_BAND_COUNT=3  LOD_NEAR_RADIUS_M=80.0  LOD_MID_RADIUS_M=300.0
lod_band_for(dist_m, near_r, mid_r) -> u64

FAMILY_DOWNTOWN=0  FAMILY_RESIDENTIAL=1  FAMILY_INDUSTRIAL=2  geometry_family(style) -> u64
```

style table: `style_id(name) -> u64` (names `brick`/`render`/`glass`/`grid`/
`warehouse`/`civic`/`siding`; unknown → brick), `style_name(style) -> str`
(unknown ids clamp to `civic`), `style_spec(style) -> StyleSpec`:

| Field | Meaning |
| --- | --- |
| `id` | style id |
| `bay_m`, `floor_m` | target bay width / floor height in metres (rounded to whole bays/floors by `wall_fit`) |
| `ground_scale` | storefront band height as a multiple of `floor_h` (capped at 72% of height) |
| `parapet_h` | parapet height above roof (0 = none) |
| `cornice_bands`, `cornice_out`, `cornice_h`, `dentils` | stepped cornice ring count, widest protrusion, total height, dentil row |
| `quoins`, `pilasters`, `sills`, `lintels` | toothed corner quoins; full-height front pilasters; per-window sill blocks; per-window lintel blocks |
| `balconies`, `pitched`, `dormers`, `awning` | balconies (slab + railing + posts + door); pitched gabled roof; roof dormers; storefront awning |
| `storefront`, `plinth`, `roof_units` | storefront strip band; pavement plinth; flat-roof units |
| `entrance_steps`, `canopy`, `dock` | entrance step count; entrance canopy (columns + pediment for civic); loading dock + bollards |
| `win_w`, `win_h` | glazing extent as fractions of the 128 px cell (matches `glass_panes`) |
| `lit_fraction` | base fraction of upper-floor windows lit (row-weighted, room-grouped) |
| `roof_extra` | extras tint slot for ridge caps / chimney caps |
| `wall_tone`, `roof_tone`, `accent_tone` | linear RGB palette hints (wall albedo average, roof tint, sign/awning accent) |

Style table as implemented (`style_spec`):

| Style | bay_m | floor_m | ground_scale | parapet_h | cornice | extras |
| --- | --- | --- | --- | --- | --- | --- |
| brick | 3.6 | 3.0 | 1.05 | 0 | — | quoins, sills, lintels, balconies, bay windows, pitched, dormers, 2 steps |
| render | 3.4 | 3.0 | 1.05 | 0.90 | — | sills, balconies, bay windows, 2 steps, canopy |
| glass | 2.4 | 3.6 | 1.55 | 1.00 | roof trim | copper canopy (podium band 1.55x floor) |
| grid | 3.2 | 3.4 | 1.30 | 0.95 | 1 band + dentils | awning, 1 step |
| warehouse | 4.6 | 5.0 | 1.25 | 0 | — | pitched, dock + bollards |
| civic | 3.8 | 4.4 | 1.35 | 1.10 | 3 bands + dentils | pilasters, sills, 4 steps, portico canopy + columns + pediment |
| siding | 3.0 | 3.0 | 1.00 | 0 | — | sills, pitched, dormers, no storefront band (v0.6.0) |

Window proportions (`win_w`×`win_h`): brick 0.50×0.516, render 0.438×0.50,
glass 0.938×0.656, grid 0.563×0.469, warehouse 0.531×0.281, civic 0.438×0.50,
siding 0.44×0.52. Base lit fractions: brick 0.46, render 0.48, glass 0.58,
grid 0.42, warehouse 0.16, civic 0.38, siding 0.46 (measured aggregate densities over 16 variants: see
`tests/fixtures/lit_stats.tsv` and the table below).

### Tint slots (`extra_tint(slot) -> [f32; 3]` linear RGB)

`EXTRA_SLOTS = 17` (v0.3.1 adds `SLOT_PLINTH`); out-of-range slots wrap modulo 17. Extras are tint-only
meshes (`MeshBuf`, UV `[0,0]`) batched per slot; draw with a white 1×1 albedo
and `extra_tint(slot)` as the tint multiplier.

| Slot | Constant | Hex (sRGB) | Used for |
| --- | --- | --- | --- |
| 0 | `SLOT_TRIM` | `#b4ada0` | parapet + cap, cornice bands/dentils, bulkhead, canopy slab, steps, sills/lintels (brick), eave fascia, roof vent caps, dormer body, balcony top/side rails |
| 1 | `SLOT_METAL` | `#505762` | balcony railings/posts/balusters, AC boxes, louver stack + slats, vent pipes, gutters/downspouts, bay-edge downpipe + brackets + hopper, bay shadow reveals/corbels, quoin shadow backing, hanging-sign arm/hangers, floor bands + mullion fins (glass), structural columns + dock canopy (warehouse) |
| 2 | `SLOT_TERRACOTTA` | `#94482f` | ridge caps + chimney caps on brick pitched roofs |
| 3 | `SLOT_SLATE` | `#434a54` | ridge caps (warehouse), cylindrical roof tanks, secondary roof boxes, skylight frame glass base |
| 4 | `SLOT_AWNING` | `#8a2a22` | storefront awning (grid) |
| 5 | `SLOT_CREAM` | `#d6cbb4` | civic pilasters, sills, base course, steps, canopy columns, entablature, pediment, parapet balustrade blocks |
| 6 | `SLOT_BRICK_DARK` | `#7c4536` | continuous alternate long/short brick quoins, chimney stacks (gable ends are wall-base textured since v0.3.1) |
| 7 | `SLOT_WOOD` | `#5c4630` | balcony door panels, planter soil, entrance doors |
| 8 | `SLOT_GLASS_DARK` | `#435d72` | bay-window centre lite + cheek glazing, balcony-door upper pane, dormer glass, skylight glazing |
| 9 | `SLOT_COPPER` | `#3f6b5e` | glass + civic entrance canopy / fascia |
| 10 | `SLOT_STONE_MID` | `#8f8672` | balcony slabs, planter bodies, render window sills, bay sill/cap base |
| 11 | `SLOT_SAFETY_YELLOW` | `#c9a227` | warehouse dock bollards |
| 12 | `SLOT_SIGN_WARM` | `#f1d9a8` | hanging blade sign board (perpendicular + parallel read under bracket) |
| 13 | `SLOT_PLANT_GREEN` | `#4a6038` | window-box foliage blobs |
| 14 | `SLOT_BAY_FRAME` | `#cbc0aa` | projecting bay-window frames/caps/sills/mullions/corner posts, dormer framed windows |
| 15 | `SLOT_SHUTTER_BLUE` | `#35495a` | bay-window side-lite glazing, open shutters on selected brick/render windows |
| 16 | `SLOT_PLINTH` | `#6b6a66` | concrete pavement / plinth slab at the building base (v0.3.1: mid concrete grey instead of the bright trim beige; never out-shines a wall highlight) |

### v0.4.0 realism-pass APIs (`materials.blood`, `signs.blood`, `normals.blood`, `styles.blood`)

```
StyleMaterial { masonry_roughness, masonry_specular, masonry_env,
                glass_roughness, glass_specular, glass_env, glass_metallic,
                storefront_roughness, storefront_env, roof_roughness,
                day_lights_scale }
style_material(style) -> StyleMaterial
```

Numeric PBR parameters for gpu3d v0.12 material v2 (`MeshOpts.roughness` /
`specular` / `metallic` / `env_reflect`; scalar roughness only — no roughness
texture sampling). Example values: glass 0.12 roughness / 0.90 specular / 0.80
env / 0.40 metallic; masonry 0.62–0.86 roughness / 0.04–0.12 specular /
0.03–0.12 env; storefront 0.12 roughness / 0.88 env; roof 0.85–0.91
roughness. Table pinned by `tests/fixtures/materials.tsv`.

Normal maps: `NORMAL_W = NORMAL_H = 512`, `wall_normal_texture(style, variant)`
→ linear RGB `0.5n+0.5` tangent-space normals, alpha 255 (`TexSet.wall_normal`),
sharing the 1024² wall albedo UV layout (128 px cells). Height fields per
style: brick mortar recess + brick-face bevel/face offsets, render trowel
noise/grooves, glass mullion/transom/spandrel relief, grid panel joints and
chamfers, warehouse corrugated ribs + seams, civic ashlar joints; recessed
glass panes have a 2 px bevel so pane interiors decode flat to `(128,128,255)`.
PNG helper: `wall_normal_png(style, variant)`.

Signs: deterministic 5×7 pixel font `glyph_rows(ch)` (A–Z, 0–9, `&`, `-`, `.`,
space; each row a 5-bit mask), `glyph_advance(style)`, `draw_sign_text`,
`sign_text_width`, `sign_fit_scale`; four glyph styles (`sign_glyph_style(style,
variant)`: 0 block, 1 drop-shadow, 2 condensed, 3 slab-serif); curated tenant
list `sign_tenant(style, seed, bay)` (BAKERY, CAFE 27, HARDWARE, BOOKS,
PHARMACY, STUDIO 9, MARKET, TAILOR, OPTICS, DELI, FLORIST, HOTEL, CINEMA,
GARAGE, LAUNDRY, CLINIC — generic names, no real brands); `sign_palette(style)`
→ `(bg, fg)`; `draw_sign_panel_at(t, style, tenant, gstyle, x0, y0, w, h,
scale_in)` framed board with highlight/underside/divider/underline;
`sign_panel(style, seed, w_px, h_px)` + `sign_panel_png`; `hanging_sign(style,
seed)` 64×40 board + `hanging_sign_png`. Every storefront bay draws one
coherent tenant panel (warehouse gets a top fascia strip) and nights emit a
warm sign lightbox glow.

Structural variant families (`styles.blood`, additive): `lintel_family(style,
variant) -> 0..2`, `sill_family(style, variant) -> 0..2`, `mullion_pattern(
style, variant) -> 0..3`, `ground_plan(style, variant) -> 0..3`,
`door_bay_variant(style, variant)` (entrance bay rotates per variant; variant 0
equals `door_bay(style)`), `warehouse_form(variant) -> 0..3`,
`roof_unit_forms() -> 5`, `roof_has_penthouse(seed)`,
`pick_variant_for_building(style, seed, index)` (cycles all four variants in a
row of four). `tests/fixtures/layout_variants.tsv` pins the family table.

### v0.4.1 fix-round APIs (additive)

- **Signage placement/tenants:** `sign_tenant(style, seed, bay)` is now a
  deterministic permutation of the 16-entry pool per building (a per-seed
  affine rotation + stride over the tenant index), so adjacent bays and the
  whole facade carry distinct names for every `(style, seed)`; `SIGN_PANEL_MARGIN
  = 4` px;  `sign_layout(tenant, gstyle, x0, y0, w, h, scale_in) -> SignLayout`
  (`x0,y0,x1,y1, tx,ty,tw,th, scale, gstyle, margin_left, margin_right`),
  `sign_bay_probe(style, seed, bay, variant) -> SignProbe` (margins, scale,
  `panel_ok`, `downpipe_hit`/`portal_hit`/`canopy_hit`/`bracket_hit` clearance
  flags), `sign_tenant_unique(style, seed, bays) -> bool`, and
  `storefront_sign_panel(style, variant, bay) -> SignPanel` (the single source
  for both albedo and emissive sign rects).
  Panels reserve >= 4 px left/right and >= 2 px top/bottom ink margins (5 px in
  the 58 px civic entablature panel); fit-scale shrinks long names and the
  render/civic portal/canopy/brackets/downpipes are outside the lettering bbox
  (`sign_probes.tsv`, 96 rows, all ok). Civic pilasters narrowed to 3 px so
  `STUDIO 9` renders in full (never `STUDI`).
- **Lettered hanging signs:** `hanging_sign(style, seed)` / `hanging_sign_png`
  carry a 3-glyph code (`hanging_sign_code(style, seed)` = `HANGING_CODES[tenant_index(style, seed, 0)]`,
  `hanging_signs.tsv`; 369–531 fg pixels per 64×40 board) drawn with
  `glyph_rows` and a frame on the warm board; 3D blade meshes carry per-pixel
  glyph bars through both faces of the framed perpendicular board.
- **Lit sign lightboxes:** `facade_storefront_lights` draws the sign lightbox
  from `storefront_sign_panel` + `sign_layout` + `sign_tenant`; `sign_light_mask_probe
  (style, variant, bay) -> LitSignProbe` (`glyph_px, bg_px, panel_px,
  glyph_mean, bg_mean, contrast, bright_px, bright_on_glyph, precision,
  recall, max_channel, ok`; `lit_sign_probes.tsv`, all 96 rows ok: min
  precision/recall 1.000, min contrast 311.6, max channel 236, glyph pixels
  58–366 of 840 px panel) proves the glow is glyph-shaped, not a blank pale
  square.
- **Shaped corbels & glazed bay cheeks:** balcony and bay-window brackets use
  6-face tapered prisms (`add_corbel`: 0.15 m wall plate tapering to 0.084 m
  front, 0.15 m tall, 0.30–0.34 m deep) instead of cubic blocks; bay-window
  cheeks carry two-band glazed panes (upper `SLOT_GLASS_DARK`, lower
  `SLOT_SHUTTER_BLUE`) matching the front lites, and slabs meet the wall plane
  (`BAY_TRIS` 188 -> 192).
- **World-metric variant families:** `style_spec_variant(style, variant) ->
  StyleSpec` and `wall_fit_style_variant(wall_len, height, style, variant) ->
  WallFit` apply variant `bay_m`/`floor_m`/`parapet_h` for render/grid/glass
  (variant 0 = base spec): render v1 2.6 m bays / 3.9 m floors / 1.30 m parapet
  with tall narrow 104×170 px unshuttered windows and raised stepped parapet;
  grid v1 2.1 m bays / 2.4 m floors / 0.65 m parapet; glass v1 1.7/2.8/1.35.
  `layout_variants.tsv` includes `variant_bay_m`, `variant_floor_m`,
  `bays_7m`, `floors_12_2m`.
- **Curtain-wall sky reflections:** `glass_pane_phase` bounded to ±1.5% and
  `glass_sky_top`/`glass_sky_bottom`/`glass_sky_luma` shared vertical sky
  gradient (`glass_reflection_probe(style, variant) -> GlassReflectionProbe`:
  monotonic top→bottom, max adjacent pane delta < 10 luma units, |phase| ≤
  0.0151; `glass_reflections.tsv` all 4 variants ok). Variant colour schemes
  unchanged.
- **Roof calm:** warehouse pitched roof uses mode 4 galvanised standing-seam
  metal (mid-grey 330–520 luma band, seam contrast ≤ 150, sd < 25); render
  roof-wash noise halved and clamped 0.45–0.92 (`roof_luma.tsv`, all ok).
- **Probes:** `sign_bay_probe`, `sign_light_mask_probe`, `glass_reflection_probe`
  are public; fixtures `sign_probes.tsv`, `hanging_signs.tsv`,
  `lit_sign_probes.tsv`, `glass_reflections.tsv`, `roof_luma.tsv`.

### v0.5.0 ORM / detail-normal / deeper-lights APIs (additive)

- **ORM maps** (`orm.blood`): `ORM_W = ORM_H = 512`, `STORE_ORM_W = 256`,
  `STORE_ORM_H = 128`, `ROOF_ORM_W = ROOF_ORM_H = 256`,
  `DETAIL_W = DETAIL_H = 512`, `DETAIL_TILE_M = 2.4`, `DETAIL_PX_PER_M = 213.33`.
  Linear RGBA8 (R AO / G roughness / B metalness / A 255) — upload with
  `srgb = false`, bind as gpu3d v0.13 `MeshOpts.orm_texture` (slot 5):
  - `orm_texture(style, variant) -> TexRgba` — 512² wall ORM sharing the wall
    albedo/normal UV layout: masonry walls (brick/render/grid/warehouse/civic)
    AO 0.60–1.0 in joints/reveals and under-sill grime, roughness 0.62–0.86
    per style with wear streaks/variation (brick mean ~0.80, warehouse 0.67),
    metal 0; window panes on all styles glossy glass (non-glass panes
    roughness 0.05–0.12, metalness 0.35–0.50, AO 0.86–1.0; glass tower panes
    roughness 0.06–0.16 clean/dirty per pane, metalness 0.50–0.70, AO 1.0);
    mullions/spandrels/frames rougher (glass tower frames rough 0.28–0.60,
    metal 0.25–0.55).
  - `storefront_orm_texture(style, variant)` — 256×128 ORM matching the
    storefront strip UVs: shop + door glass roughness 0.05–0.12, metalness
    0.40–0.60, AO 1.0; frames, sign fascia, walls, wood doors, metal
    kickplates/push bars and roller shutters in their own rougher bands.
  - `roof_orm_texture(style, variant)` — 256² ORM matching roof/pitched UVs:
    roughness 0.80–0.92, AO 0.76–1.0 in laps/seams, metal 0 except warehouse
    standing-seam galvanised steel (metal 0.28–0.38).
  - `orm_png(style, variant)`, `storefront_orm_png(style, variant)`,
    `roof_orm_png(style, variant)` -> deterministic PNG bytes.
  - `orm_reflection_probe(style, variant) -> OrmReflectionProbe { pane_metal_mean,
    pane_rough_mean, expected_reflect, wall_rough_mean, wall_metal_mean,
    glass_tower }` — ORM-derived expected env reflection strength
    (`expected_reflect = pane_metal_mean * (1 - pane_rough_mean)`): glass
    tower highest (0.52–0.56), masonry styles 0.38–0.40 on their window
    panes, walls dielectric (wall metal 0); `orm_reflection.tsv`.
- **2.4 m world-UV detail-normal tile** (KI-27 fix, gpu3d slot 9):
  `detail_normal_texture(style) -> TexRgba` — 512² linear tangent-space
  normal tile (`0.5n+0.5`, alpha 255) per **style** (not per variant), tiling
  every 2.4 m of wall (~213 px/m): brick = 12 bricks × 36 courses running
  bond with beveled/chipped faces + 2 px joints (0.20 m × 0.067 m bricks);
  optional companions for render (periodic trowel relief), grid/civic
  (ashlar joints), warehouse (ribs). `detail_png(style)` -> PNG bytes.
  `detail_normal.tsv` records relief stats: brick mean |nx| 0.071, |ny| 0.219,
  nz 0.901, relief energy 0.278 (per metre 0.116 vs wall normal 0.041 —
  2.8×), seam continuous. In gpu3d v0.13 the slot-9 detail overlay samples
  RGB luma; the same tile also feeds `normal_texture` for a detail-normal
  pass at app level.
- **Deeper lights (interior-map fallback, Decision 4 0b NO-GO):**
  `facade_wall_lights` keeps the 4×4 room grid and strengths, now with a
  3-stop room gradient, stronger ceiling light line + under-glow, bright
  wall/main lamp cores with larger soft halos, per-room colour temperature
  (`lit_tinted`), 6 furniture silhouette types (sofa/table+chairs+pendant/
  bookcase+chair/bed/desk/wardrobe), partial blinds (¼/½/¾, stronger slat
  contrast), curtains, clear-glass side-wall/cabinet hints, TV/screen cool
  glow (72 % of cool rooms), corner vignette. `room_luma_std_probe(lights,
  style) -> f64` measures mean within-room luma std: all styles higher than
  v0.4.1 variant-0 baselines (brick 24.0→24.7, render 22.5→27.2, glass
  19.7→22.4, grid 20.2→20.9, warehouse 21.9→23.7, civic 24.7→26.4; 16-variant
  means 20.1–27.6). Clip stays 0 (max ≤ 246, R ≥ 250 fraction 0.0000).
  Storefront emissive `light_pane` gains ceiling strip, 1–2 pendant cores,
  shelf rows + stock blocks, counter + register silhouette and corner
  vignette; `storefront_light_std_probe(lights) -> f64` = 38–50 (pane_std in
  `storefront_stats.tsv`).
- **Storefront daylight glass sheen:** `shop_interior` now paints a darker,
  cool three-stop sky gradient (deep cool-sky top → bright cool horizon band →
  dark street base), two diagonal sheen bands and low-luma interior hints;
  `storefront_glass_probe(style, variant) -> StorefrontGlassProbe { top_luma,
  horizon_luma, bottom_luma, max_pane_luma, max_row, monotonic, cool_ratio,
  ok }` (all 24 rows ok: horizon 142–185 > top + 8 and > bottom + 8; top < 130,
  bottom < 110, bright row ≤ 198 — no flat cream; cool_ratio ≥ 1.34;
  `storefront_glass.tsv`). Window-bay mullions/frames/kickplates/push bars
  stay crisp at the same coordinates.
- **Cleanup:** corbel tops embedded 0.01 m into slab/sill soffits (no
  coplanar z-fight; `add_corbel` top face now sits inside the slab); roof-unit
  polish (tank foot pads + rim collar + lid apex 2.26 m, louver overhanging
  lid, grounded chiller pipe run with elbow); clean `NO. N` address plaque
  texture helper `address_plaque_number(seed)` (1..9),
  `address_plaque_texture(style, seed)` (72×24, 4 pixel-font glyphs, scale 2,
  style palette frame/accent), `address_plaque_png(style, seed)` — the garbled
  tenant plaque is replaced by this clean plate; the library adds no plaque
  mesh to `CityMesh` (consumers place it on a wall decal/quad; KI-28).
- **TexSet additions:** fields `orm`, `storefront_orm`, `roof_orm` before
  `sizes`; `TexSizes` adds `orm_w/h`, `storefront_orm_w/h`, `roof_orm_w/h`,
  `detail_w/h`; `detail_bytes() -> u64` (4,194,304 B per style; 1024² normal + alpha height);
  `texset_bytes_per_style() -> 9,043,968` B; `texture_bytes_per_style()` ->
  `13,238,272` B (TexSet + detail tile); `texture_bytes_all_styles()` ->
  `92,667,904` B (88.38 MiB); `texture_bytes_all_variants()` ->
  `223,346,688` B (213 MiB); `texset_bytes(ts)` sums the 11 buffers.
  Existing signatures unchanged; consumers must add the three new TexSet
  fields where they destructure/construct it.

### v0.6.0 polygon geometry, roofs, siding, detail height, metric UV, day-interior, LOD (additive)

**Polygon buildings (`poly.blood`, `df.blood`) — geometry families.** Entry
point for footprint buildings:

```
add_building_polygon(mut cm: CityMesh, rings: [Vec<P2>], spec: BuildingSpec) -> PolyStats

@derive(Copy, Eq, Default) struct P2 { x: f64, z: f64 }     // ring (x, z) metres, CCW
rings[0]  outer ring; rings[1..] optional courtyard holes (flat/DF roofs only;
          outer walls only — no inner courtyard walls: KI-35)
BuildingSpec.roof   // ROOF_* or ROOF_AUTO
BuildingSpec.lod    // LOD_NEAR | LOD_MID | LOD_FAR
BuildingSpec.house  // true = residential house: one-shot walls (no storefront
                    // band), gable/DF-hip default roof, porch/chimney/dormers
PolyStats { wall_tris, roof_tris, pitched_tris, gable_tris, extra_tris,
            total_tris, roof_used, fallback, h, floors, bays, rng }
```

Walls extrude the exact cleaned ring (`clean_ring(ring, 0.10, 0.02)`; ≥ 4 m²;
CW input is flipped to CCW) with **metric UV fit** and **per-wall u
orientation** (u increases left-to-right as seen from outside, so storefront
lettering and windows are never mirrored; `u_orientation_probe(cm, style)`
returns `(faces_checked, faces_ok)` = all faces ok). Wall bands: commercial
styles use the storefront strip for the ground `floor_m` band + upper mesh;
houses and siding use one `upper` band.

**Roofs (`ROOF_*`, `roof_id`, `roof_name`, `default_roof_form(style, fill,
seed)`).** Policy for `ROOF_AUTO`:
- `fill >= 0.90` (ring area / OBB area): OBB **gable** (60 %, `seed % 5 < 3`)
  or **hip** (40 %) on brick/render/siding (`house` always gable when
  near-rect); warehouse gets **saw-tooth**; glass/grid/civic stay flat.
- `fill < 0.90`: brick/render/siding/houses get the **distance-field hip**
  (`roof_df`, carried from spike 0b.1: 995/995 strict checker pass, 57.8
  tris avg, 207 µs avg); warehouse falls back to flat (`fallback = true`).
- Explicit `ROOF_GABLE`/`ROOF_HIP`/`ROOF_SAW_TOOTH`/`ROOF_MANSARD` on a complex
  footprint (`fill < 0.90`) routes brick/render/siding to DF hip and others to
  flat cap with `fallback = true`; `!df_result.ok` falls back to flat too.
- Overhangs: OBB gable/hip use `ROOF_OVERHANG_M = 0.40` (house 0.45): slopes
  reach `hw + ovh` / `hd + ovh`, eave edge lowered by `ovh * pitch`,
  **gable end caps closed** (2 tris into the pitched mesh), soffit underside
  quad (2 tris into the roofs mesh at the lowered eave), and the wall-plane
  gable-end triangles (2 tris into the gables mesh, wall-base tile UVs) stay
  flush with the walls. Gable slopes 6 tris (4 + 2 caps), hip 6 tris; v0.7.0
  saw-tooth is ring-clipped with `sawtooth_teeth_for`/`sawtooth_rise_for`
  (2.2 m rise on spans ≥ 30 m; 28 tris on the 12×9 probe); mansard 10 tris.
  DF hip has no offset eave overhang (documented carry-over, KI-34).
- Flat caps: exact ring ear-clip (`flat_roof`), or bridged ear-clip with holes
  (`flat_roof_holes`, `triangulate_band`); triangle count `2*(n-2)` for a
  convex outer ring. `roof_check(ring, tris, y0)` / `meshbuf_roof_check(ring,
  mb, y0)` give a strict watertightness check (area ratio, inside, no proper
  crossings, shared-edge height agreement, boundary ring coverage);
  `roof_check` has no hole support (area ratio excludes hole area: KI-35).
  The checker's point/edge quantisation uses a SplitMix64 mix (`mix64`) —
  the legacy XOR `hash_u` collapsed centrally symmetric rings (squares) into
  colliding vertex keys (KI-33, fixed in v0.6.0).

**Geometry families (`geometry_family(style)`).** Near-band extras per family:
- residential (house / brick / render / siding with pitched roof): eave fascia
  ring (4 boxes), gutter lines (2), chimney, door canopy, plus for `house`:
  porch slab + 2 posts + porch roof + hood, 2 dormers on the front slope
  (rect house 9×8 = 180 extra tris; gable roof 6 pitched + 2 gable).
- industrial (warehouse): saw-tooth ridge vents (3) or parapet ring (flat),
  loading dock + canopy + 2 posts + plinth (96 extra tris with saw-tooth).
- downtown (glass / grid / civic): parapet ring on flat roofs + 2 roof units +
  plinth (84 extra tris).
All v0.6.0 extras were OBB-local tint-only boxes; **v0.7.0 replaces every
family with ring-conformant offset bands and edge-anchored boxes** (see the
v0.7.0 section below; OBB extras floated up to 136 m off irregular rings).

**Distance-field hip (`df.blood`, `roof_df(ring, y0, pitch, holes, params) ->
DfResult`).** `DfParams` default `{ gmin 0.07, nmax 6000, kfac 5.5, kmax 6,
tolf 1.3, ridge true, exact true }`, reason codes `DF_*` 0..6 (`DF_OK`),
result `{ ok, reason, bad_k, bad_why, tris, k, loops, bands, caps, dropped,
dmax, g, cells, ridge_caps, fan_caps, flat_caps }`. Deterministic, watertight,
no dependencies beyond std. Fallback contract: caller (or
`add_building_polygon`) uses the flat exact-ring cap when `!ok`.

**Siding style (`siding.blood`, `STYLE_SIDING = 6`).** Two cladding families
by `siding_variant(variant)` (even: horizontal lap 0.16 m boards; odd: gable
clapboard / vertical board-and-batten 0.40 m boards + floor girt), palette per
variant 0..3 (warm grey-beige, pale blue-grey, sage, cream), 1024² wall albedo
+ 512² normal + 512² ORM (`siding_orm`), 1024² detail tile
(`siding_detail_height`, 15 laps over 2.4 m), storefront entry strip (door +
window + sign panel; `storefront=false` so box/polygon walls skip the band),
grey shingle pitched roof, 4-pane 2×2 sash windows, cream casing, `glass_panes`
4 panes.

**Metric wall UV fit + detail constants (`metric_fit`, `poly.blood`).**
`metric_fit(style, variant, height) -> MetricFit { style, variant, bay_m,
floor_m, floors, storefront_h, upper_h, u_per_m, v_per_m, detail_scale, h }`:
heights quantise to storeys `round(max(height, 2.0)/floor_m)` (min 1 floor;
one-storey houses supported), `u_per_m = 1/(4*bay_m)`, `v_per_m = 1/(4*floor_m)`
and `detail_scale = 4*floor_m / 2.4` (2.4 m detail tile per style):
brick 5.0, render 5.0, glass 6.0, grid 5.667, warehouse 8.333, civic 7.333,
siding 5.0. `detail_scale_for(style)`, `detail_strength_for(style)` (0.88
brick, 0.85 siding, 0.70 render, 0.78 grid, 0.80 warehouse, 0.76 civic, 0.35
glass), `style_roof_pitch(style)` (0.70 masonry/siding, 0.50 warehouse, 0.55
civic, 0.60 glass/grid). UV helpers: `metric_upper_uv`, `metric_wall_uv`,
`metric_store_uv`. `tests/fixtures/metric_fit.tsv` pins front/side density
ratio 1.0000 for every style (legacy wall_fit stretched non-multiple walls).

**Detail tiles (`detail_normal.blood`) — 1024² normal RGB + height alpha.**
`DETAIL_W = DETAIL_H = 1024`, `DETAIL_TILE_M = 2.4` (~426.7 px/m). RGB =
tangent-space normal (`0.5n+0.5`, linear); **alpha = height field**
(0 = joint / mortar / shadowed lap top, 255 = brick / board face) for gpu3d
v0.14 `detail_parallax` (slot-9 alpha height, 8 steps recommended) and as a
layer mask. Per-style relief: brick 12 bricks × 36 courses, half-bond, beveled
+ chipped/spalled faces, per-brick height; render trowel noise; glass flat
panes + panel joints; grid pores + sealant joints; warehouse corrugated ribs
0.20 m + lap seam; civic ashlar 4×3; siding 15 lap boards 0.16 m. Upload
linear (`srgb = false`). `detail_height_probe(style) -> DetailHeightProbe
{ w, h, a_min, a_max, a_mean, a_std, slope_mean, unique, ok }` (all 7 styles
ok; range ≥ 80 DN, std ≥ 8). `wall_cell_stage_probe(style, variant)` draws one
128 px albedo cell cheaply for probes.

**Day-interior layering (`day.blood`).** No interior mapping (KI-28 remains
accepted): daylight dims emissive tiles by `StyleMaterial.day_lights_scale`
(0.14, `DAY_LIGHTS_SCALE`), window panes carry a painted sky-sheen albedo
gradient, and the wall ORM/normal maps carry a recessed reveal shadow ring
around every pane. API: `scale_lights_texture(t, scale)`,
`day_lights_texture(style, variant, scale)`,
`day_storefront_lights_texture(style, variant, scale)` (use scale 1.0 at
night), `day_interior_probe(style, variant) -> DayInteriorProbe { pane_top_luma,
pane_bottom_luma, pane_gradient, reveal_ao_ratio, lights_mean, day_lights_mean,
lights_scale, ok }` (`ok`: gradient ≥ 1.5 DN, reveal AO ratio ≤ 0.97, day
emissive ≤ 25 % of night when the variant has lit cells; strongest gradients
6–20 DN on glass/grid/siding brick). `tests/fixtures/day_interior.tsv` pins
variants 0/1 for all styles; siding variants 2/3 are also probed in tests.

**LOD bands (`BuildingSpec.lod`, `lod_band_for`).** NEAR = walls + roof + all
extras; MID = walls + roof (no extras; pitched/gable kept); FAR = box walls
(metric UV, `upper` mesh) + exact-ring flat cap only (no pitched/gable, no
extras). `CityMesh`-level: `city_mesh_draws(cm)` counts non-empty buffers
(per style upper/front/roofs/pitched/gables + extras slots) and
`meshbuf_roof_check` validates buffers. `add_building` (box) honours the same
three bands via `add_building_banded` (mid: walls + roof; far: walls + flat
cap = 18 tris). `tests/fixtures/lod_bands.tsv`: 527 real residential rings
(camera at centroid mean, near 80 m: 9 near / 327 mid / 191 far = 1,610 /
16,139 / 4,256 tris, 15 / 9 / 4 draws, 22,005 tris total at near 80 m; near
120 m: 35 / 301 / 191 = 6,611 / 15,350 / 4,256 tris) — far under the 250k cap.
`tests/fixtures/lod_archetypes.tsv`: nine archetypes near/mid/far (detached
house 198/18/10 tris, warehouse shed 148/52/10, glass tower 102/18/10; far =
2n wall + 2 cap tris, 2 draws). LOD transitions pop extras/pitched roof at
the band edge (KI-37).

**v0.6.0 scratch sheets (`~/.hermes/cache/scratch/facade-sheet/out/`, gpu3d
v0.14.0, honest vision verdicts):**
- `v06_archetypes_lod.png` — nine archetypes × two LOD bands (near row with
  extras, mid row): vision **partial** — archetype variety and roof
  silhouettes read (brick/render/glass/grid/warehouse/civic/siding, saw-tooth,
  gable, hip, DF), but the rows overlap heavily from the chosen camera so the
  near-vs-mid difference is weakly legible and the glass tower crops.
- `v06_closeup_df_hips.png` — L/U/rect DF + hip: vision **fail (visual)** —
  roots attach to the walls (winding fix) and the L brick roof reads well, but
  the U courtyard shows an exposed cap wedge / dark seam at the concave wing
  joins and a clapboard L house's OBB gutter strip crossed the notch (extras
  now skipped for `fill < 0.90`). Checker-valid, not yet clean visually
  (KI-34).
- `v06_closeup_siding.png` — lap vs clapboard houses: vision **partial** —
  gable roofs, 2×2 sash windows, porches/chimneys/dormers present; lap vs
  clapboard distinction is subtle at this resolution and the right house is
  cropped.
- `v06_closeup_gable_overhang.png` — vision **pass** — closed gable end,
  solid fascia beam and visible soffit underside, no holes or floating parts
  (only a minor boxy seam at the fascia junction).
- `v06_closeup_brick_parallax_on.png` / `_off.png` — pixel-identical in the
  scratch harness (the v0.14 parallax path did not change the 960×720 frame
  here; root cause not isolated — tile alpha height verified by
  `detail_height_probe`, parallax remains app-side opt-in).
- `v06_street_residential.png` — vision **weak** — mixed houses (siding/brick/
  render, gable/hip/DF) read as a kitbash line-up; bare porch posts, low-res
  signage, no shadows/street context.
- `v06_street_industrial.png` — vision **weak** — corrugated warehouses with
  saw-tooth silhouettes, roller shutters, dock canopies; beige dock blocks
  untextured, signage repetitive, no real loading-dock platforms.

**gpu3d v0.14 recipe (app-side):** upload `detail_normal_texture(style)` (slot
9, linear `srgb = false`, `detail_world_uv = true`,
`detail_scale = detail_scale_for(style)` — relative to the metric wall UV
where 1 UV unit spans `4*floor_m` metres, a 2.4 m tile is
`4*floor_m / 2.4`; `detail_strength = detail_strength_for(style)`,
`detail_parallax = 8` steps sampling the slot-9 alpha height); optionally a
second detail layer B texture (slot 8, e.g. render/streak overlay) with its
own `detail2_scale`; cutout alpha-test clamp for SSR/foliage is app-side; SSR
itself is a scene post-pass (gpu3d `SsrPass`, app-side, not part of facade).

### v0.7.0 ring-conformant extras, checker tolerance, saw-tooth glazing, far roof prisms, glass constants (Wave 12 Phase 3)

**Ring-conformant extras (`poly.blood`).** No `box_obb` extras remain on the
polygon path — plinth, eave/coping/fascia/gutter/parapet/cornice bands are
mitred offset rings on the exact cleaned ring, attached boxes (porch, dormers,
dock/canopy/posts, ridge vents, roof units) are anchored to the nearest ring
edge with that edge's outward normal, and roof items sit at interior points:

```
offset_ring(ring, d) -> Vec<P2>                // outward (+) / inward (-), mitre clamped 2*d
add_ring_band(mut mb, ring, off_outer, off_inner, y0, y1, inner_face) -> u64
                                                // outer wall + top annulus (+ inner wall); 4n / 6n tris
@derive struct RingEdge { idx, px, pz, nx, nz, tx, tz, len, a_off, b_off }
ring_edge_normal(a, b) -> (f64, f64)            // outward unit normal of CCW edge a->b
nearest_ring_edge(ring, qx, qz) -> RingEdge     // hit point, outward normal, tangent, end offsets
edge_half_span(e, want) -> f64                  // clamps a symmetric span inside the shorter side (floor 0.05)
edge_box(mut mb, e, u0, u1, v0, v1, y0, y1) -> u64   // 12-tri box in the edge frame (u tangent, v outward)
box_at_point(mut mb, x, z, tx, tz, su, sv, y0, y1) -> u64  // 12 tris
interior_point(ring, hx, hz) -> P2              // hint inside -> centroid -> largest ear-clip tri centroid
                                                // -> 8x8 grid scan -> ring[0]
ring_edge_dist(ring, x, z) -> f64
ring_porch(mut cm, ring, ax, az) -> u64         // 5 boxes = 60 tris
ring_dock(mut cm, ring, ax, az) -> u64          // 4 boxes = 48 tris
ring_saw_vents(mut cm, ring, o, rise, h) -> u64 // 3 boxes = 36 tris
ring_roof_units(mut cm, ring, o, h) -> u64      // 2 boxes = 24 tris
```

The private box band builder in `geometry.blood` is renamed `add_box_band`
(box-building path unchanged). Over the 995 real rings (`tests/fixtures/
rings_995.txt`, Wave 11 0b footprints) the near-band gate is **0 buildings
with an extras vertex > 2.6 m outside the ring** (was 341; max overhang
135.97 → 2.28 m); the 130/400 banded extras tris are 12,372 → 12,276
(−0.8 %). Family layout: residential gable/hip = eave fascia band + gutter
band + chimney + porch (house) + 2 dormers; DF hip = fascia + gutter bands +
porch/roof units; flat residential = coping band + roof units; warehouse =
saw vents (saw-tooth) or parapet band with inner face + dock/canopy/posts;
downtown = parapet band (+ cornice band on brick/render/grid/civic) + 2 roof
units.

**Checker tolerance (`poly.blood`).** `f32_ulp_at(m)` = f32 spacing at |m|
(2^(floor(log2|m|)−23)); `boundary_tol(ring, tris)` =
`max(1e-5, 4·f32_ulp_at(max|coord| over ring + triangles))`. `roof_check` /
`meshbuf_roof_check` use it only in `pt_on_ring` (distance test) and
`chord_covered` (endpoint match); structural tests and the length criterion
(`1e-3 + perim·1e-5`) are unchanged. Forced-flat checker over the 995 rings:
**995/995 ok** (was 884; 111 failures were boundary-only at max|coord| ≥
256.25 m), structural fields unchanged (outside 0, crossings 0, height_bad 0,
nonmanifold 0, area ratio 1±0.001).

**Saw-tooth readability (`poly.blood`).**

```
sawtooth_teeth_for(span_w) -> u64       // ~12 m per tooth, clamped 3..24
sawtooth_rise_for(span_w) -> f64        // 2.2 m on spans >= 30 m, 1.6 m 15..30, 1.1 m below
sawtooth_roof_on_ring(o, ring, y_eave, teeth, rise, tris) -> u64
                                        // slopes clipped to ear-clip tris; riser/side runs scanned
                                        // (0.6 m edge tolerance); returns appended tri count
sawtooth_glazing(o, ring, y_eave, teeth, rise, gm, mb) -> u64
                                        // 2 tris per inside run, riser band h = rise-0.5 clamped,
                                        // 0.05 m outward, UVs on glass wall tile; into upper[STYLE_GLASS]
```

`add_building_polygon`'s `ROOF_SAW_TOOTH` path uses `sawtooth_roof_on_ring`
(fallback `obb_sawtooth` if ear-clip fails) and `sawtooth_glazing` into
`CityMesh.upper[STYLE_GLASS]`; glazing tris are counted in
`PolyStats.wall_tris`. No new tint slot, mesh buffer or texture set — the
band uses the glass style wall albedo + ORM + `StyleMaterial`. The ring-clipped
roof fixes the 20 m OBB ribbon over the notched corner of the real 528×183 m
shed; at near LOD the shed has 360 pitched tris (24 teeth × ~15) + 48
glazing tris.

**Far-LOD roof prisms (`poly.blood`).**

```
far_prism_form(form) -> u64             // 0 flat, 1 gable / saw-tooth, 2 hip / mansard / DF hip
obb_far_prism(o, y_eave, pitch, form, tris) -> u64  // 6 tris (2 slope quads + 2 end tris), no overhang
```

Far buildings emit the prism into `CityMesh.pitched[style]` and report
`roof_used = ROOF_GABLE | ROOF_HIP` with `pitched_tris = 6`; flat forms keep
the exact-ring cap; far walls stay in `upper` and the storefront band stays
0 tris. At 60/140 radii: 774 far prisms = 4,644 tris; far tris +607 (+3.6 %).

**Glass legibility constants (`materials.blood`, `textures.blood`).**
`STYLE_GLASS` `glass_roughness` 0.10 → **0.08** (specular 0.95, env 0.85,
metallic 0.50 unchanged; all other styles unchanged). The painted
curtain-wall glazing gradient is scaled ×0.56 via `GLASS_BASE_SCALE = 0.56`
in `glass_scheme(style, variant)` (variant 0 `[118,148,166]→[46,74,90]`
becomes `[66,83,93]→[26,41,50]`; the legacy low-res painter uses the same
default). The projected reflection reads at 2–4× the pane's own albedo.
Consumers must **re-bake the glass wall album tile** (`glass_wall.png` for the
default variant, and any other glass variant they bake; `wall_glass.png` /
`hashes.tsv` changed; ORM, normals, lights, roofs unchanged) and update any
pinned `materials.tsv` row (glass roughness 0.080).

### v0.8.0 scanned substrate, window relief, opening masks, wear masks (Wave 13 Phase 2)

**Scanned CC0 substrate + roof tiles (`substrate.blood`, `scripts/material_sources.json`).**
Five 1K CC0 sets chosen by Wave 13 spike 0M and re-baked here at the library
tile sizes by `scripts/gen_substrate_tiles.py` (dev-only; Pillow + numpy;
sources sha256-verified; committed 512² tiles in `tests/fixtures/substrate/`
with `manifest.tsv` + `SOURCES.md`) — the bake heals `roof_slates_03`'s bright
top trim strip (top 70 px replaced by field rows 350..420, 10 × 35 px slate
courses phase-matched), flattens the baked lighting outlier rows (robust
periodic median profile, window 121), and the 256² roof bakes box-prefilter
4×4 taps across each output-pixel footprint to stop slate-course moiré:

| Kind | Asset | Licence | Tile | Library mapping |
| --- | --- | --- | --- | --- |
| `SUB_BRICK` | Poly Haven `red_brick_03` | CC0 1.0 | 2.4 m | brick wall |
| `SUB_STONE` | Poly Haven `white_sandstone_blocks_02` | CC0 1.0 | 3.0 m | civic wall |
| `SUB_PLASTER` | ambientCG `Plaster001` | CC0 1.0 | 2.0 m | render wall; grid wall (modulated — panel joints kept) |
| `SUB_SLATE` | Poly Haven `roof_slates_03` | CC0 1.0 | 2.4 m | pitched shingle / slate roofs |
| `SUB_BITUMEN` | Poly Haven `bitumen` | CC0 1.0 | 4.0 m | flat roofs + tar-membrane pitched roofs (glass, grid) |

```blood
@derive(Copy, Eq) struct SubstrateTile { kind, albedo, normal, orm }   // 512² TexRgba each
struct Substrate { tiles: Vec<SubstrateTile> }
substrate_new() -> Substrate
substrate_push(mut s, kind, albedo, normal, orm) -> ()
substrate_has(s, kind) -> bool;  substrate_count(s) -> u64
substrate_tile(s, kind) -> SubstrateTile          // cloned; zero-size placeholder when absent
substrate_asset(kind) -> str;  substrate_tile_m(kind) -> f64;  substrate_mean_luma(kind) -> f64
substrate_kind_for_style(style) -> u64            // brick→BRICK, render/grid→PLASTER, civic→STONE, else NONE
substrate_kind_for_pitched_roof(style) -> u64     // warehouse→NONE (metal stays procedural), glass/grid→BITUMEN, else SLATE
substrate_wall_mode(style) -> u64                 // 0 replace, 1 modulate (grid), 2 procedural
substrate_variant_grade(style, variant) -> [f64; 3];  substrate_style_gain(style) -> f64
sub_sample(t, u, v) -> [u8; 4]                    // bilinear wrapped
sub_wall_base_pixel(style, x, y, seed, variant, tile) -> [u8; 3]
sub_wall_normal_pixel(style, x, y, variant, tile) -> [u8; 3]
sub_wall_orm(style, x, y, variant, tile) -> (f64, f64)
sub_gable_pixel(style, x, y, seed, variant, tile) -> [u8; 3]
sub_roof_detail(tile, u, v, mean_luma) -> f64;  sub_roof_orm(tile, u, v) -> (f64, f64)
sub_roof_detail_filtered(tile, u, v, mean, du, dv) -> f64   // 4×4 box prefilter over pixel footprint
sub_roof_orm_filtered(tile, u, v, du, dv) -> (f64, f64)
```

The scanned base is composited **under** the existing procedural window /
frame / relief / wear layers. World mapping: wall tile spans `4·bay_m` ×
`4·floor_m` metres; the substrate tile repeats `round(world/tile_m)` times per
axis (uniform physical scale on the mesh). Grid keeps its procedural precast
joints/bevels and is modulated by scanned plaster detail. Brick/render/civic
replace the procedural base with the scanned tile (per-variant palette grade).

```blood
facade_texture_set_sub(style, variant, sub) -> TexSet                      // weathered
facade_texture_set_wear_sub(style, variant, wear, sub) -> TexSet
gable_texture_sub(style, variant, sub) -> TexRgba
facade_wall_texture_sub(style, variant, sub) -> TexRgba
facade_wall_texture_wear_sub(style, variant, wear, sub) -> TexRgba        // substrate + wear + opening alpha
wall_normal_texture_sub(style, variant, sub) -> TexRgba                   // scanned normal in wall fields
orm_texture_sub(style, variant, sub) -> TexRgba                           // scanned AO/rough + wear + pane mask in alpha
roof_texture_sub(variant, sub) -> TexRgba                                 // bitumen luminance detail
roof_pitched_texture_sub(style, variant, sub) -> TexRgba                  // slate / bitumen; warehouse procedural
roof_orm_texture_sub(style, variant, sub) -> TexRgba                      // scanned roof ORM; warehouse procedural
wall_sub_png / orm_sub_png / roof_pitched_sub_png(style, variant, sub) -> Vec<u8>
```

Every wall and roof tile re-bakes on the `*_sub` path (`v08_tiles.tsv` pins
all 7 styles): wall, ORM, normal (masonry), gable (masonry), flat roof,
pitched roof (non-warehouse), roof ORM (non-warehouse). Wall lights,
storefront, storefront lights and storefront ORM are unchanged from v0.7.0.
The legacy non-`_sub` functions are byte-identical to v0.7.0 (fallback /
existing consumers). **Upload byte counts are unchanged → memory 148.75 MiB
stays neutral.**

**Alpha contracts — exactly which channel carries what (0F spike).**

- **Wall albedo alpha = outer window-assembly opening mask** (`0` inside each
  window's outer assembly rectangle = casings + panes, `255` on the wall).
  This is the cutout that opens the geometric reveal; it is baked into every
  `*_sub` wall albedo and also available as
  `window_openings_alpha(albedo, style, variant) -> TexRgba` (RGB preserved)
  plus scalar `wall_opening_alpha_at(style, x, y) -> u8`. Outer rect =
  `window_outer(style) = (fx0, fy0, fx1, fy1)` fractions of a wall cell; the
  painted casing/frame/glass follows on the recessed window-unit quad.
- **ORM alpha = pane-only mask** (`0` inside the glass sub-panes, `255` on
  casing, frames, mullions, sills and wall). Baked into every `*_sub` wall ORM
  and available as `pane_openings_alpha(albedo, style, variant) -> TexRgba`
  plus `pane_opening_alpha_at(style, x, y) -> u8`. Consumed by gpu3d v0.16
  `MeshOpts.alpha_from_orm` on an opt-in window-unit draw (no second texture,
  no memory growth; 0F recommendation (b)).
- **Shadow-pass rule:** near-band wall meshes are drawn with `alpha_test =
  true`, `alpha_cutoff = 0.5` in **both** the colour pass and the shadow depth
  pass (0F measured ground under a pane / under wall = **3.85** with
  alpha_test on vs 0.99 off). Reveal and window-unit meshes (`cm.relief[style]`,
  `cm.units[style]`) must set `cast_shadow = false`. Mid/far bands draw the
  same wall tile **without** alpha_test (no holes, no relief).
- **Shadow-alpha gotcha:** cutting only panes hides the reveal (painted casing
  stays on the wall plane) — the outer-assembly hole + recessed unit is the
  working mechanism. Default ship is reveals-only: the recessed window-unit
  quad is **opaque painted glass** (no discard, no rooms); the pane mask /
  `alpha_from_orm` path is for the opt-in room-box interior (KI-45).

**WindowRelief + near-band relief geometry (`relief.blood`).**

```blood
@derive struct WindowRelief { reveal_depth_m /*0.30*/, sill_out_m /*0.08*/, sill_h_m /*0.10*/,
                              jamb_w /*0.12*/, head /*RELIEF_HEAD_FLAT|LINTEL*/ }
WindowRelief.default() -> WindowRelief
RELIEF_HEAD_FLAT=0  RELIEF_HEAD_LINTEL=1  RELIEF_TRIS_WINDOW=20  RELIEF_TRIS_REVEAL=18
RELIEF_TRIS_UNIT=2  ROOM_BOX_TRIS=10  RELIEF_NEAR_ONLY_M=80.0
pane_union(style) -> (f64,f64,f64,f64)          // glass pane union in cell fractions
window_outer(style) -> (f64,f64,f64,f64)        // outer assembly rect (pane union + casing margin)
@derive struct WinRect { s0, s1, y0, y1, cell_c, cell_r }
@derive struct EdgeFrame { bx, bz, dx, dz, nx, nz, len }
edge_frame(a: P2, b: P2) -> EdgeFrame;  EdgeFrame.pt(f, s, y, off) -> Vec3
window_cells(edge_len, mf: MetricFit, style, house) -> Vec<WinRect>
window_relief_mesh(mut rev, mut unit, frame, w, mf, upper, spec) -> (18, 2)
room_box_mesh(mut room, frame, w, depth_m, reveal_depth_m, room_uv) -> 10   // opt-in only (KI-45)
relief_tris_for(spec, windows) -> u64            // windows * 20
relief_style(style) -> bool                      // brick, render, civic, grid
@derive struct ExtrasDensity { ac_prob, gutters_per_edge, dormer_scale }
extras_density_for(style) -> ExtrasDensity
@derive struct ReliefStats { windows, reveal_tris, unit_tris, total_tris, ac_units, ac_tris, applied }
add_building_polygon_relief(mut cm, rings, spec, rspec) -> ReliefStats
```

`CityMesh` gains `relief: Vec<MeshBuf>` and `units: Vec<MeshBuf>` (per style),
plus counters `relief_tris`, `unit_tris`, `n_ac_units`. Per window geometry:
reveal ring 4 inward-facing quads = 8 tris + protruding sill ledge = 10 tris
(18) into `relief[style]` (tint mesh, UV 0) and the recessed painted window
unit quad = 2 tris into `units[style]` (wall-tile UVs at the reveal depth) —
**20 tris/window, no room boxes**. Gated to `spec.lod == LOD_NEAR` (80 m) and
masonry styles; `spec.house` single-band walls supported (grid houses get no
relief); `reveal_depth_m <= 0.001` disables. The near-band AC condenser boxes
(0.60×0.42×0.24 m boxes into `cm.extras[SLOT_METAL]`, 12 tris each) follow
`extras_density_for` (per-window probability table: brick 0.10, render 0.12,
civic 0.06, grid 0.08; gutters/dormer levers recorded; deterministic hash of
building seed + edge + cell index). These AC boxes land in `extra_tris` /
`n_ac_units`; relief/unit tris are reported separately.

**Triangle budget table (near band, 80 m; fixture near-band cameras =
densest ring cluster, `v08_sites.tsv`; per-window 20 tris):**

| Fixture site | rings | near rings | windows | reveal tris | unit tris | AC units / tris | total relief tris | budget |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chicago_res | 527 | 57 | 1,349 | 24,282 | 2,698 | 137 / 1,644 | **26,980** | 150,000 |
| chicago_ind | 26 | 8 | 152 | 2,736 | 304 | 12 / 144 | **3,040** | 150,000 |
| golden | 239 | 42 | 877 | 15,786 | 1,754 | 86 / 1,032 | **17,540** | 150,000 |
| loop | 203 | 20 | 2,435 | 43,830 | 4,870 | 197 / 2,364 | **48,700** | 150,000 |

Per style edge-length window counts (`v08_relief.tsv`, height 12 m): brick
8/12/20 m edge = 6/12/18 windows (120/240/360 tris); render 9/12/18
(180/240/360); civic 4/6/10 (80/120/200); grid 9/12/18 (180/240/360). The
older spike 0F bands (max loop 99.3k A / 126.1k B at 80 m including glass) stay
under the same budget; relief is masonry-only here. The 995 real-ring flat
roof checker stays **995/995** (`v0.7.0` test + v0.8.0 relief-on-same-mesh
pass); `add_building_polygon_relief` never writes wall/roof buffers.

**Wear rules + mask channels (`wear.blood`).**

```blood
@derive struct WearSpec { ao_grime, streak, splash }
WEAR_ROLE_SILL=0  WEAR_ROLE_CORNICE=1  WEAR_ROLE_PLINTH=2
WEAR_EXP_SHELTERED=0  WEAR_EXP_RAIN=1  WEAR_EXP_SPLASH=2
wear_for(role, exposure) -> WearSpec     // sill/sheltered (0.20,0,0);
                                         // cornice/rain (0,0.45,0); plinth/splash (0,0,0.25); else zero
wear_mask_texture(style, variant) -> TexRgba   // 1024², channel layout below
wear_albedo_gain(mr, mg, mb) -> [f64; 3]
wear_orm_delta(mr, mg, mb) -> (ao_mul, rough_add)
wall_px_per_m_y(style, variant) -> f64
```

**Mask channel layout (`wear_mask_texture`, 1024² RGBA8): R = under-sill AO
grime, G = cornice leak streaks, B = plinth splash, A = 255.** The masks are
exported to the tile bake (folded into `facade_wall_texture_wear_sub` RGB
darkening and `orm_texture_sub` AO/roughness); the mask texture itself is a
bake-time artefact and is not uploaded. Under-sill = 10 cm band below each
painted outer window rect, width window + 0.2 m; cornice streaks = seeded
vertical streaks from the tile top (world width / 0.24 m columns, 0.07–0.22 m
wide, 1.4–4.0 m long, sixth-power decay + noise); plinth = bottom 0.60 m ramp
+ periodic noise + droplets. Probe values over the 0M-style regions
(`tests/fixtures/v08_tiles.tsv`, brick variant 0): under-sill cover **2.3 %**,
mean Δ **−25.9 DN** (0M target 1.94 % / −22.3); cornice top-4.8 m strip cover
**15.4 %**, Δ **−8.6 DN** (0M 20.1 % / −5.3; render 18.3 %); plinth bottom
4.8 m strip cover **12.7 %**, Δ ≈ **−7 DN** (0M 11.6 % / −7.4). Values are the
library's own bake; gates in tests: cover ranges 1.3–4.0 % / 12–22 % /
10–15 %, mean Δ ranges.

**Bake order.** 1) `python3 scripts/gen_substrate_tiles.py` (once; writes
`tests/fixtures/substrate/` from sha-pinned CC0 sources; needs Pillow + numpy;
network only at generation). 2) `blood run --release facade.main` (rewrites
fixtures + v0.8 tables/PNGs). 3) `blood run --release facade.main --
--tiles-dir <dir>` (default tile bake; now decodes the committed substrate
fixtures and calls `facade_texture_set_wear_sub`, writing 84 PNGs +
manifest/NOTES). A consumer re-bakes by decoding its copy of the 15 substrate
PNGs with `png.decode`, packing a `Substrate`, and calling
`facade_texture_set_wear_sub` per `(style, variant, wear)`. 4) The app draws
near-band walls with `alpha_test`, relief/units with `cast_shadow=false`, and
never enables alpha_test on mid/far wall draws.

### v0.9.0 kit atlas, recessed kit units, mask split (Wave 14 Phase 2 — spikes 0Q + 0G)

**Kit atlas provenance (courtesy record only).** The 0Q element kit was
generated with `qwen-image-3.0-pro` (9 cells: 3 doors, 3 sign boards, cornice
ornament, shutter leaf, awning fabric) through the DashScope Model Studio
route. Per Wave 14 Decision 8 the app is the owner's **personal Blood-language
testbed**: no commercial or licence gate applies, and the provenance is a
**courtesy record only** (`tests/fixtures/kit/SOURCES.md`, 9 element rows with
model, raw sha256, bytes, cell rect + the four atlas PNG sha256s; no NOTICE
line is required; re-check the account tier only if the kit is ever publicly
distributed). The raw generated PNGs are not committed — the atlas PNGs plus
`kit_atlas.json` are (`tests/fixtures/kit/`, byte-identical to
`wave14-spike-Q/out/atlas/`), and the raw sha256s are pinned in
`kit_source_sha256(kind)`.

```blood
// kits.blood — atlas ids, cells, roles, atlas metadata
ATLAS_KIT_ALBEDO=0  ATLAS_KIT_NORMAL=1  ATLAS_KIT_ORM=2  ATLAS_KIT_EMISSIVE=3  ATLAS_KIT_COUNT=4
KIT_ALBEDO_W=1024 KIT_ALBEDO_H=1024  KIT_NORMAL_W=1024 KIT_NORMAL_H=1024
KIT_ORM_W=512 KIT_ORM_H=512  KIT_EMISSIVE_W=512 KIT_EMISSIVE_H=512
KIT_ATLAS_RAW_BYTES=8912896      // 8.5 MiB raw (RGBA + RGB + RGB + RGB)
KIT_ATLAS_DECODED_BYTES=10485760 // 10.0 MiB decoded RGBA8 base; 13.3 MiB with mips
KIT_DOOR_PANEL6=0 KIT_DOOR_GLAZED=1 KIT_DOOR_DOUBLE=2 KIT_SIGN_BAKERY=3 KIT_SIGN_COFFEE=4 KIT_SIGN_BOOKS=5
KIT_CORNICE_ORNAMENT=6 KIT_SHUTTER_LEAF=7 KIT_AWNING_FABRIC=8 KIT_KIND_COUNT=9
KIT_ROLE_DOOR=0 KIT_ROLE_SIGN=1 KIT_ROLE_CORNICE_BAND=2 KIT_ROLE_SHUTTER=3 KIT_ROLE_AWNING=4 KIT_ROLE_COUNT=5
@derive(Copy, Eq) struct KitRect { kind, role, u0, v0, u1, v1, x, y, w, h, aspect }
@derive(Copy, Eq) struct KitAtlasInfo { albedo_w, albedo_h, normal_w, normal_h, orm_w, orm_h, emissive_w, emissive_h, cells, roles, raw_bytes, decoded_bytes }
kit_atlas_info() -> KitAtlasInfo
kit_atlas_dims(source) -> (u64, u64);  kit_atlas_file(source) -> str;  kit_atlas_sha256(source) -> str
kit_kind_name(kind) -> str;  kit_role_name(role) -> str;  kit_kind_role(kind) -> u64;  kit_source_sha256(kind) -> str
kit_rect(kind) -> KitRect                              // kind 0..8; out-of-range clamps to kind 0
element_for(style, role, seed) -> Option<KitRect>      // STYLE_GLASS / unknown role -> .None
element_kind_for(style, role, seed) -> Option<u64>
KIT_CLASS_RESIDENTIAL=0  KIT_CLASS_COMMERCIAL=1  KIT_CLASS_NONE=2
kit_style_class(style) -> u64                          // brick/render/siding | grid/civic/warehouse | glass
```

`element_for` rule: residential (brick/render/siding) → panel6 base door,
render/civic → double base, grid/warehouse → glazed base; `seed % 3` rotates
through the three door cells; signs rotate over the 3 sign cells (render /
warehouse base 1, grid base 2, else 0); `cornice_band` / `shutter` / `awning`
are single-cell roles. Styles map to atlas rects exactly as in
`tests/fixtures/kit/cells.tsv` and `kit_atlas.json` (unit cells carry
`aspect = w/h`; the awning cell's albedo alpha carries the scallop cutout).
Provenance and atlas limits: `docs/known-issues.md` KI-51 / KI-52.

**Recessed kit unit meshes (`units.blood`).** Every unit is real geometry
sampling the kit atlas through its UV rect, with depth towards/away from the
wall plane and a documented triangle count (never a flat quad):

```blood
UNIT_REVEAL_M=0.30  UNIT_PROUD_M=0.02  DOOR_CASING_W_M=0.08  DOOR_TRANSOM_H_M=0.42
DOOR_TRANSOM_RAIL_H_M=0.06  DOOR_STEP_H_M=0.12  DOOR_STEP_OUT_M=0.16
DOOR_DEFAULT_W_M=1.05  DOOR_DOUBLE_W_M=1.85  DOOR_DEFAULT_H_M=2.15
SIGN_STANDOFF_M=0.08  SIGN_DEPTH_M=0.10  SIGN_BRACKET_W_M=0.06  SIGN_BRACKET_H_M=0.12  SIGN_DEFAULT_W_M=2.00
CORNICE_DEFAULT_H_M=0.42  CORNICE_DEFAULT_OUT_M=0.18  CORNICE_MAX_TILES=24
SHUTTER_HEAD_H_M=0.28  SHUTTER_RAIL_W_M=0.07  SHUTTER_DEFAULT_W_M=1.60  SHUTTER_DEFAULT_H_M=1.95
AWNING_OUT_M=0.95  AWNING_DROP_M=0.42  AWNING_VALANCE_M=0.20  AWNING_DEFAULT_W_M=2.60
KIT_SITE_BUDGET_TRIS=8000  KIT_MIN_EDGE_M=4.0  KIT_CORNICE_MIN_H_M=4.5
DOOR_UNIT_TRIS=32  SIGN_UNIT_TRIS=20  CORNICE_UNIT_TRIS_BASE=8  SHUTTER_UNIT_TRIS=20  AWNING_UNIT_TRIS=12

@derive(Copy, Eq) struct DoorUnit { kind, w, h, reveal_m, transom, leaf_kind, frame_slot, step_count }
door_unit_for(style, bay, variant, seed) -> Option<DoorUnit>   // STYLE_GLASS -> .None
door_unit_tris(unit) -> u64
door_unit_mesh(mut m: MeshBuf, f: EdgeFrame, s, y0, unit) -> u64   // 32 + 6 transom + 8/step
sign_unit_mesh(mut m: MeshBuf, f: EdgeFrame, s, y0, kind, w, h) -> u64        // 20 tris
cornice_unit(mut m: MeshBuf, f: EdgeFrame, s0, s1, y, h, out_m) -> u64         // 8 tris per tile (cap 24)
shutter_unit(mut m: MeshBuf, f: EdgeFrame, s, y0, w, h, reveal_m) -> u64       // 20 tris
awning_unit(mut m: MeshBuf, f: EdgeFrame, s, y_top, w, out_m, drop_m) -> u64   // 12 tris
```

- `door_unit_mesh`: casing ring proud of the wall (0.02 m clearance, leaf at
  +0.02 m), **0.30 m reveal** back to a recessed leaf, threshold steps
  (0.12 m × 0.16 m per step, `step_count` clamped 0..2), optional transom
  rail; leaf UVs sample the door cell (`door_panel6` 32 tris, `door_glazed`
  38 with transom, `door_double` 46 with transom + 2 steps).
- `sign_unit_mesh`: board box (0.08 m standoff + 0.10 m depth) + two mounting
  brackets (0.06 × 0.12 m); sign cells carry the emissive lightbox mask
  (`ATLAS_KIT_EMISSIVE` is non-zero only inside the three sign cells at 512²).
- `cornice_unit`: ornament band 0.18 m deep around the edge, tiled along the
  edge (tile cap 24; longer edges stretch evenly), front + underside/top +
  end caps; 8 tris/tile.
- `shutter_unit`: roller leaf at +0.02 m, head box at 0.30 m reveal (0.28 m
  tall), two guide rails.
- `awning_unit`: sloped sheet (0.95 m out, 0.42 m drop), 0.20 m valance, side
  triangles, two support arms; 12 tris.
- **Draw contract:** `cast_shadow = false` on every kit mesh (same as v0.8
  relief/units); UVs stay inside the cell rects (test `v09_units.tsv` bounds);
  `CityMesh` carries five separate kit buffers (`kit_door`, `kit_sign`,
  `kit_cornice`, `kit_shutter`, `kit_awning`) so the consumer binds
  `ATLAS_KIT_EMISSIVE` on `kit_sign` only (emissive lightbox flag, KI-56);
  `kit_door` etc. draw with the kit albedo/normal/ORM. The awning cell's
  albedo alpha is the scallop cutout — draw `kit_awning` with alpha_test (or
  alpha_to_coverage) and keep the other kit draws opaque.

**Typology placement (`add_building_polygon_kit`, `kit_rule_units`).**

```blood
@derive(Copy, Eq) struct KitUnits { enabled, reveal_m, cornice_h_m, cornice_out_m, sign_w_m, awning_out_m, awning_drop_m }
KitUnits.default() -> KitUnits        // enabled; 0.30 reveal, cornice 0.42×0.18, sign 2.0, awning 0.95×0.42
@derive(Copy, Eq) struct KitStats { doors, signs, cornices, shutters, awnings, tris, applied }
add_building_polygon_kit(mut cm: CityMesh, rings: [Vec<P2>], spec: BuildingSpec, ku: KitUnits) -> KitStats
kit_stats_units(k: KitStats) -> u64
kit_rule_units(style, height_m, bays) -> (doors, signs, cornices, shutters, awnings)
```

Rule (pure, no road data; tests `v09_placements.tsv`): the longest cleaned
ring edge is the frontage (ties: lowest index, ≥ `KIT_MIN_EDGE_M` 4 m).

| Class | Styles | Ground floor | Cornice (`h ≥ 4.5 m`) |
| --- | --- | --- | --- |
| residential | brick, render, siding | door on `door_bay(style)` + one shutter on the next bay (needs ≥ 2 bays) | 1 band at `y = h − 0.52` |
| commercial / civic | grid, warehouse, civic | door + fascia sign centred over the door (bottom `door_top + 0.22`, width `sign_w_m`, height from the cell aspect) + awning (top `door_top + 0.10`) | 1 band |
| none | glass (curtain wall) | — | — |

Gates: `LOD_NEAR` only (`LOD_MID` / `LOD_FAR` add 0 tris); `ku.enabled = false`
adds 0; edges < 4 m add 0; door needs 0.35 m clearance to each frontage end,
shutter ≥ 0.80 m wide, sign/awning ≥ 0.30 m clearance, cornice requires
`y > 2.8` and a band ≥ 1 m; `spec.house` works (low house h 3.2 → door +
shutter only, no cornice). `add_building_polygon_kit` never writes
`upper`/`front`/`roofs`/`pitched`/`gables`/`relief`/`units`/`extras` — it only
appends to the five kit buffers and the kit counters (`kit_tris`,
`kit_*_units`), so a mesh built with `add_building_polygon` + kit keeps its
roofline checker result (995/995).

**Near-band kit budget (≤ +8k tris / site, `v09_sites.tsv`).** Same 80 m dense
cluster camera as `v08_sites.tsv` over `rings_995.txt`:

| Site | rings | near rings | doors | signs | cornices | shutters | awnings | kit tris | budget |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chicago_res | 527 | 57 | 56 | 7 | 37 | 41 | 7 | **4,418** | 8,000 |
| chicago_ind | 26 | 8 | 5 | 4 | 4 | 0 | 4 | **458** | 8,000 |
| golden | 239 | 42 | 41 | 2 | 27 | 32 | 2 | **2,930** | 8,000 |
| loop | 203 | 20 | 18 | 11 | 11 | 4 | 11 | **1,718** | 8,000 |

**Mask split contract (0G findings; `relief.blood`, `facade.blood`).** Two
512² wall ORM uploads share the same RGB and differ only in alpha:

- `orm` (`orm_png` / `orm_sub_png`) — **ORM alpha = pane mask** (0 inside the
  glass sub-panes, 255 on casing / frame / mullions / sill / wall). Upload for
  gpu3d `MeshOpts.pane_sheen` (Fresnel sheen where alpha < 0.5) and the
  `alpha_from_orm` pane discard. `PANE_SHEEN_CUTOFF = 128`,
  `pane_sheen_mask(orm_alpha)` mirrors the shader rule; `orm_pane_texture(orm,
  style, variant)` and `pane_openings_alpha` produce the same bytes.
- `orm_open` (`orm_open_png(style, variant)` / `orm_open_sub_png(style,
  variant, sub)`) — **ORM alpha = outer opening mask** (0 inside each
  window's outer assembly = casing + panes, 255 on the wall). Upload for the
  near-band wall `alpha_test` cut and as the shadow caster's mask with
  `alpha_from_orm` (the consumer forces albedo alpha 255 so straight-alpha
  presentation never composites wall/unit fragments transparent — KI-44).
  Costs +1 MiB per 512² style set when both are uploaded (KI-57).

```blood
PANE_SHEEN_CUTOFF: u8 = 128
pane_sheen_mask(orm_alpha: u8) -> bool
@derive struct WallMasks { orm_pane: TexRgba, orm_open: TexRgba, orm_w, orm_h, pane_zero_px, open_zero_px }
wall_mask_split(orm: TexRgba, style, variant) -> WallMasks     // both masks in one pass
orm_pane_texture(orm, style, variant) -> TexRgba               // alpha = pane mask
orm_open_texture(orm, style, variant) -> TexRgba               // alpha = opening mask
orm_open_png(style, variant) -> Vec<u8>;  orm_open_sub_png(style, variant, sub) -> Vec<u8>
```

RGB is preserved byte-for-byte from the source ORM in both outputs; the wall
albedo alpha stays the outer opening mask (v0.8 contract). `v09_masks.tsv`
pins per style (variant 0): pane-mask zeros (e.g. brick 59,520), opening-mask
zeros (92,400), casing pixels (pane 255 & open 0 = 32,880) and RGBA hashes of
`orm_pane` / `orm_open` / base `orm`; the substrate path
(`facade_texture_set_sub` + `orm_open_sub_png`) is covered by the same test.
Consumer recipe: upload `orm` (pane mask) where gpu3d `pane_sheen` /
`alpha_from_orm` reads the pane mask, and upload `orm_open` for the
shadow-casting near-band wall draw; see KI-57 and `v09_masks.tsv`.

### v0.10.0 native kit + sign atlases, recessed doors, R-DOOR, spill decals (Wave 15 Phase C.1)

**Atlases (`kits.blood`).** The nine raw 0Q generations + `gen_records.json`
are committed under `tests/fixtures/kit/raw/` (sha256-verified 9/9 by
`scripts/gen_kit_atlas.py`). The kit atlas keeps the six non-sign elements at
2048² albedo + 2048² normal + 1024² ORM + 1024² emissive; signs moved out:

```
KIT_ALBEDO_W/H 2048  KIT_NORMAL_W/H 2048  KIT_ORM_W/H 1024  KIT_EMISSIVE_W/H 1024
SIGN_ATLAS_W 2048  SIGN_ATLAS_H 1024  SIGN_ATLAS_NORMAL_W 1024  SIGN_ATLAS_NORMAL_H 512
KIT_SIGN_COUNT 3  ATLAS_SIGN_ALBEDO 4  ATLAS_SIGN_NORMAL 5  ATLAS_SIGN_EMISSIVE 6
KIT_ATLAS_RAW_BYTES 35,651,584  KIT_ATLAS_DECODED_BYTES 41,943,040
SIGN_ATLAS_RAW_BYTES 16,252,928  SIGN_ATLAS_DECODED_BYTES 18,874,368
```

Six kit cells (door_panel6, door_glazed, door_double, cornice_ornament,
shutter_leaf, awning_fabric) and three sign cells (bakery, coffee, books) are
packed from the native isolated (chroma-keyed, rectified, detail-transferred)
images — the kit cells at a uniform 0.91 fit scale (largest that fits 2048²,
no upscale / no regeneration), signs at 1.0. `KitRect` gains `atlas`
(`ATLAS_KIT_ALBEDO` or `ATLAS_SIGN_ALBEDO`) and keeps exact content
`aspect = w/h`; ORM/emissive/normal copies are placed at half coordinates, so
one normalised UV rect addresses every map. `kit_rect` is aspect-locked
(R-SIGN); the kit emissive map is blank (signs left it in v0.10.0).

**Sign atlas + emissive.** `sign_albedo.png` 2048×1024 RGBA,
`sign_emissive.png` 2048×1024 RGB, `sign_normal.png` 1024×512 RGB. The
emissive is a **board-face gradient with edge falloff** derived from the
albedo board region: face p99 150–152 DN (target ≤ 215 at app gain), letters
mean 188–190 DN (brighter than the face), frame mid 63 DN, max channel 228.
`SignFit.{Stretch, LockAspect}` (`SIGN_FIT_STRETCH` 0 legacy default,
`SIGN_FIT_LOCK_ASPECT` 1); `sign_unit_mesh(..., fit)` keeps the caller height
for Stretch and forces `h = w / cell aspect` for LockAspect. `sign_unit_for`
returns a `SignUnit { kind, w, h, spill_quads }`.

**Recessed door opening (`units.blood`).** `DoorUnit` gains `reveal_m 0.20`,
`interior_depth_m 0.40`, `cast_shadow true`. `door_unit_mesh(mut m, mut
recess, f, s, y0, unit)` builds four frame boxes (two jambs, lintel,
threshold; 0.08/0.06 m, 12 tris each) projecting the 0.20 m reveal from the
leaf plane, a leaf inside the reveal (full cell UV, 0.02 m shadow gap, 0.02 m
plane) and a dark tint-only interior recess plane into `CityMesh.kit_recess`
(UV 0; draw with `recess_tint()` linear RGB). Triangle counts:
`door_unit_tris` 60 (residential, 1 step), 66 (commercial, transom + 1 step),
74 (civic, transom + 2 steps) — +28 over v0.9 and well inside +160/door.
`KitStats.tris` includes the recess plane; kit door/recess draw with
`cast_shadow = true`.

**R-DOOR frontage invariant.** A kit door is emitted only when its rect is
fully inside one planar frontage wall quad with `KIT_DOOR_MARGIN_M = 0.60` to
both wall ends **and** inside one fully open ground-floor bay
(`kit_bay_open`, the painted door bay). `kit_door_check(frontage_m, s_center,
w, open_bay) -> KIT_REJECT_NONE | NO_WALL | MARGIN | BAY`;
`kit_rule_units(style, variant, height_m, bays, frontage_m, open_bays) ->
KitRule` applies it; `add_building_polygon_kit` reports
`KitStats.doors_rejected` split into `reject_no_wall` / `reject_margin` /
`reject_bay` and leaves the painted door on rejected faces.
`kit_rule_units_counts(style, height_m, bays)` keeps the legacy v0.9 count
table.

**Sign spill decals.** `sign_spill_quads` emits four quads (wall above the
board, awning underside, two posts) with UVs inside the storefront spill
pool (`SPILL_POOL_U0/V0/U1/V1` = 0.02/0.02/0.98/0.22 of the storefront lights
tile). `KitUnits.spill_on` defaults **false** (no geometry, byte identity);
when true `add_building_polygon_kit` writes into `CityMesh.kit_spill` and
`KitStats.spill_quads` counts 4 per sign (8 tris).

**Cornice / shutter / awning aspect lock.** `cornice_unit` tiles by the cell
aspect, `shutter_unit` locks the leaf height to `w / aspect`,
`awning_unit` locks its u span to `w / (sheet_len * aspect)`; door/shutter
reveal is checked against `UNIT_REVEAL_MIN_M` 0.15 / `UNIT_REVEAL_MAX_M` 0.25.
No new art.

### v0.10.1 sign-cell ink bounds + keyed cell border (Wave 16 Phase 0 KL-f)

**The contract.** Every sign cell's ink (alpha ≥ 128 = the board art) sits at
least `SIGN_CELL_INK_MARGIN_PX` **8 px** inside the cell rect the sign quad
UVs sample (`sign_content_rect(cell, margin)`), so no consumer bilinear/mip
footprint, half-texel inset or aspect-fit UV trim at the cell edge can reach a
glyph or the board border. The v0.10.0 bake packed each sign cell tight to its
ink bounds (0 px margin on all four sides); the v0.10.1 bake carries a 12 px
keyed border (edge-replicated RGB under alpha 0, emissive-dark) and asserts the
invariant at bake time (`scripts/gen_kit_atlas.py` raises otherwise).

```
SIGN_CELL_INK_MARGIN_PX 8
sign_cell_ink_bounds(img: png.Image, cell: KitRect) -> SignInkBounds {x0,y0,x1,y1,pixels}
sign_cell_ink_margins(img, cell) -> (left, right, top, bottom)
sign_cell_ink_ok(img, cell) -> bool            // ink inside the content rect, >= 8 px
sign_cells_valid(img) -> bool                  // 3/3 sign cells
sign_content_rect(cell, margin_px) -> SignContentRect {x0,y0,x1,y1}
sign_cell_face_luma(img, cell) -> f64          // board median (10 % x / 12 % y inset)
sign_cell_glyph_bounds(img, cell) -> SignInkBounds   // lettering ink (|luma - face| > 0.16)
sign_cell_glyph_pixels(img, cell, x0, x1) -> u64     // glyph ink in a column window
```

Regenerated sign cells (v0.10.1 atlas; **superseded by the v0.11.0 15-word
grid above**):

```
sign_bakery  x 982 y   0 956x483   ink 994..1925 x 12..470
sign_coffee  x 982 y 487 941x361   ink 994..1910 x 499..835
sign_books   x   0 y   0 978x555   ink  12..965  x 12..542
```

The four kit maps are **byte-identical** to v0.10.0 (same shas); only the three
sign maps re-bake (`sign_albedo` 1,893,793 B `da799768…`, `sign_normal`
379,069 B `cf6f695f…`, `sign_emissive` 268,743 B `0e7cac4f…`; same raw bytes,
same 2048×1024 / 1024×512 dims). Consumers that pinned the sign atlas bytes
must re-copy the three maps (the app's `data/assets/facade_kits/`), and boards
built with `SignFit.LockAspect` are ~2.6 % taller for the same width because
the cell aspect now includes the border (bakery 2.031 → 1.979, coffee 2.721 →
2.607, books 1.797 → 1.762) — see KI-64.

### v0.11.0 curtain-wall pane fill + 15-word sign atlas (Wave 16; Decision 12 / 18, AC18)

**A — Curtain-wall pane fill (`curtain.blood`).** A `STYLE_GLASS` tower's
open bays (mullions/slabs with sky visible through them) have no pane surface
for a shader to shade; `curtain_wall_fill` emits the glass/spandrel fill
aligned to the facade `wall_fit` bay grid and floor bands:

```
@derive(Copy, Eq) CurtainWallOpts { floor_h: f32, spandrel_h: f32, mullion_m: f32,
                                    glass_inset: f32, color_var: f32 }
curtain_wall_opts() -> CurtainWallOpts      // floor_h 0 (wall_fit bands), spandrel 0.90,
                                            // mullion 0.10, inset 0.06, color_var 0.0
CURTAIN_MAT_GLASS 0  CURTAIN_MAT_SPANDREL 1  CURTAIN_MAT_MULLION 2  CURTAIN_MAT_COUNT 3
CURTAIN_MULLION_PROUD_M 0.020  CURTAIN_TRANSOM_PROUD_M 0.016  CURTAIN_MAX_SPANDREL_FRAC 0.85
curtain_wall_fill_face(len, height, variant, opts) -> FacadeFill   // 1 face, local frame
curtain_wall_fill(spec: BuildingSpec, opts) -> FacadeFill          // 4 box faces; non-glass -> empty
curtain_material_name(mat) -> str; curtain_material_is_spandrel(mat) -> bool
curtain_pane_local(u_m, v_m, bay_w, floor_h) -> (f32, f32)   // metres inside the pane cell
curtain_pane_coords(u_m, v_m, bay_w, floor_h) -> (u64, u64)  // (bay, floor) indices
curtain_pane_variation(fill, face, bay, floor) -> f32        // [-color_var, +color_var]
```

`FacadeFill` returns three `MeshBuf`s (the material-index split: `glass`,
`spandrel`, `mullions`) plus per-face grid/area stats (`faces`, `bays`,
`floors`, `panes`, `glass_quads`, `spandrel_quads`, `mullion_quads`,
`glass_area_m2`, `spandrel_area_m2`, `mullion_area_m2`, `wall_area_m2`,
`glass_fraction`, `spandrel_share`, `mullion_share`, `storefront_h`,
`upper_h`, `floor_h`, `spandrel_h`, `mullion_m`, `glass_inset`, `color_var`,
`tris`), `face_bays` / `face_bay_w` / `face_len` (per face: 1 entry for a
face fill; 4 for a box building in `add_building` face order front, back,
`+X`, `-X`) and `pane_var: Vec<u8>` (one byte per pane, face-major /
floor-major / bay-major; 128 = neutral; `0.5 + 0.5·color_var·(2·hash−1)`).

Contract:
- **Grid**: uses `wall_fit_style_variant(len, height, STYLE_GLASS, variant)`
  for bays/bay width and the storefront/upper split; floors = the fit's
  `upper_floors` when `opts.floor_h <= 0` (aligned to the floor bands), else
  `max(1, round(upper_h / floor_h))`. `spandrel_h` clamps to 0.85 of the
  resolved floor height, `mullion_m` to half a bay, `glass_inset` >= 0,
  `color_var` 0..1. Covers the upper facade `[storefront_h, height]`; the
  storefront band is the facade front strip's (not filled).
- **Geometry**: one **glass** quad per upper floor per face spanning the full
  bay width and the glass band above the spandrel (a few large quads per
  face, not per-pane geometry), at `z = −glass_inset`; one **spandrel** quad
  per floor (`spandrel_h` at the floor line, `z = 0`); **mullions**: a
  vertical strip `mullion_m` wide at every bay boundary incl. both face edges
  (edge strips half-width, `z = +0.020`) and a transom strip `mullion_m` tall
  at each spandrel top edge (`z = +0.016`, 4 mm behind the vertical strips so
  crossings never z-fight). All normals outward (`+Z` in face space); winding
  is oriented by `MeshBuf.quad`.
- **UVs are wall-space metres** `(u, v) = (s_m, y_m)` for every quad (s from
  the face's left edge, y above the face base), so the shader derives per-pane
  coordinates with `curtain_pane_local` (`u mod bay_w`, `(v − storefront_h)
  mod floor_h`) for per-pane Fresnel / tint / reflections.
- **Coverage**: glass + spandrel tile every bay x floor cell exactly — 100 %
  of the upper facade area by construction (`glass_fraction + spandrel_share
  == 1`), asserted by a 5×5-per-cell point-in-triangle coverage test over six
  tower heights (8–120 m) x three wall lengths. Default spandrel share is
  0.252–0.402 on glass walls; mullion strips overlay the boundary lines
  (`mullion_share` ~0.07).
- **Tri budget**: per face `2·(2·floors + (bays+1) + floors)` =
  `6·floors + 2·(bays+1)` tris. Tiny face 12×14 m (5 bays x 3 floors): 15
  panes, 3 glass + 3 spandrel + 9 mullion quads = **30 tris**. Tower
  24×18×60 m (`v11_fill.tsv`): 4 faces, `face_bays` 10,10,8,8, 16 floors, 36
  bays, **576 panes**, 64 glass + 64 spandrel + 104 mullion quads = **464
  tris** (0.81 tris/pane, ≤ 2·panes, well inside the 8k kit budget).

**B — 15-word sign atlas (`kits.blood`, `signs.blood`, `scripts/gen_kit_atlas.py`).**
Decision 12 / Phase D.1: the three baked fallback words stay as cells 0..2 and
twelve cross-site OSM words are added as cells 3..14 (`sign_words.txt`, one
word per line, line index = cell index):

| Cell | Kind | Word | gstyle | palette |
|---:|---:|---|---:|---:|
| 0 | 3 | BAKERY (baked 0Q art) | – | – |
| 1 | 4 | COFFEE (baked 0Q art) | – | – |
| 2 | 5 | BOOKS (baked 0Q art) | – | – |
| 3 | 9 | BRIDGEHOUSE | 2 condensed | 3 |
| 4 | 10 | BANK | 1 drop-shadow | 0 |
| 5 | 11 | MONROE | 3 slab | 1 |
| 6 | 12 | LASALLE | 0 block | 2 |
| 7 | 13 | WACKER | 3 slab | 3 |
| 8 | 14 | COLLEGE | 1 drop-shadow | 0 |
| 9 | 15 | GOLDEN | 0 block | 1 |
| 10 | 16 | WELLS | 3 slab | 2 |
| 11 | 17 | UNIVERSITY | 2 condensed | 3 |
| 12 | 18 | MILLENNIUM | 2 condensed | 0 |
| 13 | 19 | EXCHANGE | 2 condensed | 1 |
| 14 | 20 | FRANKLIN | 2 condensed | 2 |

```
SIGN_ATLAS_V11_W 2048  SIGN_ATLAS_V11_H 4096  SIGN_ATLAS_COLS 2  SIGN_ATLAS_ROWS 8
SIGN_ATLAS_CELL_W 1024  SIGN_ATLAS_CELL_H 512   // cell aspect 2.0, 15 of 16 slots used
SIGN_ATLAS_W/H 2048/4096  SIGN_ATLAS_NORMAL_W/H 1024/2048  SIGN_ATLAS_EMISSIVE_W/H 1024/2048
SIGN_WORD_COUNT 15  KIT_SIGN_COUNT 15  KIT_KIND_COUNT 21
KIT_SIGN_BRIDGEHOUSE..FRANKLIN 9..20
SIGN_ATLAS_RAW_BYTES 46,137,344  SIGN_ATLAS_DECODED_BYTES 50,331,648
SIGN_WORD_BOARD_W 1000  SIGN_WORD_BOARD_H 488
sign_cell_word(i) -> str        sign_cell_for_word(word) -> i64 (-1 when absent)
sign_cell_kind(i) -> u64        sign_kind_cell(kind) -> Option<u64>
sign_cell_rect(i) -> KitRect    sign_cell_name(i) -> str (sign_cell_*)
sign_atlas_cells_v11() -> Vec<KitRect>   // 15 rects in cell order
sign_cell_gstyle(i)  sign_cell_palette(i)  sign_word_board(word, gstyle, palette, w, h) -> TexRgba
sign_word_board_png(word, gstyle, palette, w, h) -> Vec<u8>
```

- **Grid layout**: cell `i` sits at `x = (i % 2)·1024`, `y = (i // 2)·512`,
  `1024x512` (aspect exactly 2.0; `KitRect.aspect == 2.0`; UV rect
  `u0 = col·0.5, v0 = row·0.125, u1 = u0+0.5, v1 = v0+0.125`). Slot 15
  (col 1, row 7) is unused and empty. Each cell holds a 1000x488 content box
  padded by the 12 px keyed border (`SIGN_CELL_INK_MARGIN_PX` 8 contract:
  15/15 cells validated; new cells 12/12/12/12, the three fitted old cells
  12–74 px).
- **Old cells moved**: `sign_bakery` (982,0,956×483) → (0,0,1024×512),
  `sign_coffee` (982,487,941×361) → (1024,0,1024×512), `sign_books`
  (0,0,978×555) → (0,512,1024×512); their 0Q art is aspect-fitted into the
  1000x488 content box (bakery 966×488, coffee 1000×384, books 860×488).
  `SignFit.LockAspect` on a 2.0 m board is now 1.00 m tall for every word (was
  0.77–1.14 m across the old cell aspects).
- **New word boards**: `sign_word_board` draws a framed palette board (0
  bottle-green/cream, 1 black/gold, 2 cream/black, 3 slate/brass; bevel rows
  and frame inset 24 px outside the probe window) with the library's 5×7 pixel
  font fitted into the interior probe box (10..90 % x, 12..88 % y minus 4 px);
  the atlas baker masks the emissive dark on the keyed border. Committed raw
  outputs: `tests/fixtures/kit/words/<WORD>.png` (1000×488 opaque RGBA) +
  `manifest.tsv`; `kit_source_sha256(kind)` pins those bytes for kinds 9..20.
- **Glyph-size / word-completeness probe** (`v11_sign_cells.tsv`, 15 rows):
  `sign_cell_glyph_bounds` (lettering-only on the new boards because the frame
  sits outside the probe window). Cell-relative glyph bounds, heights, pixels,
  band count = word length and min per-glyph band ink are pinned:
  BAKERY 819×336 / 108102 px / 6 bands / min 15105; COFFEE 819×367 / 88648 /
  6 / 12367; BOOKS 819×389 / 74539 / 5 / 12268; BRIDGEHOUSE 792×126 / 54756 /
  11 / 3564; BANK 759×231 / 75141 / 4 / 15246; MONROE 770×154 / 54208 / 6 /
  8228; LASALLE 770×154 / 49368 / 7 / 5324; WACKER 770×154 / 51304 / 6 /
  6768; COLLEGE 738×126 / 34020 / 7 / 3564; GOLDEN 780×182 / 66248 / 6 /
  7436; WELLS 783×189 / 56133 / 5 / 8748; UNIVERSITY 760×133 / 47291 / 10 /
  3610; MILLENNIUM 760×133 / 49818 / 10 / 3610; EXCHANGE 768×168 / 70848 /
  8 / 7488; FRANKLIN 768×168 / 63936 / 8 / 5760. Minimum lettering height
  **126 px** (24.6 % of the cell; width-limited 10–11-letter condensed words)
  and old-cell non-face bounds 336–389 px (the v0.10.1 probe was 278/274/325
  px incl. frames); every word passes glyph bands inside the content rect
  (min band ink 3564 px, 0 ink beyond the run) — KI-66.
- **Cost** (stated): albedo 2048×4096 RGBA8 = **32.0 MiB** base (33,554,432
  B) + half-res normal 1024×2048 RGB 6.0 MiB raw / 8.0 MiB RGBA8 + half-res
  emissive 1024×2048 RGB 6.0 MiB raw / 8.0 MiB RGBA8 = **44.0 MiB raw /
  48.0 MiB decoded RGBA8 base** (64.0 MiB with mips; v0.10.1 was 15.5 MiB raw
  / 18.0 MiB decoded / 24.0 MiB mips; +29.4 MiB base). PNG twins in
  `tests/fixtures/kit/` (albedo 2,021,567 B, normal 520,455 B, emissive
  621,411 B), sha pins in `kit_atlas_sha256`; BCn bake stays app-side (texbake).
- **Bake order**: `blood run --release facade.main` writes the word boards ->
  `python3 scripts/gen_kit_atlas.py` bakes the three sign atlases (plus the
  unchanged four kit maps) -> `blood run --release facade.main` again writes
  the probes that read the baked atlas (`v11_sign_cells.tsv`, NOTES).
- **Fallback rotation unchanged**: `element_for(..., KIT_ROLE_SIGN, seed)`
  still rotates the 3 baked cells; word cells are addressed through
  `sign_cell_kind(i)` / `sign_cell_word(i)` / `sign_cell_rect(i)`.

### v0.13.0 dome + onion roof forms and hero extras (Wave 17 P4 T4.2)

**Roof forms (`styles.blood`, `poly.blood`).** `ROOF_DOME = 13`,
`ROOF_ONION = 14`, `ROOF_COUNT = 15`; `roof_id("dome") == ROOF_DOME`,
`roof_id("onion") == ROOF_ONION`, `roof_name` inverse. Both are
**explicit-tag forms only** — `default_roof_form` never returns them and
`ROOF_AUTO` resolves exactly as in v0.12.0. Polygon dispatch
(`add_building_polygon`, near/mid bands): both emit a lathe into
`cm.pitched[style]` with `pitched_tris` = 208 (dome) / 240 (onion) and
`roof_used` = the form (`fallback = false`); a complex footprint
(`fill < 0.90`) routes like the other OBB forms (brick/render/siding/house
→ DF hip, others → flat + `fallback = true`), and far LOD keeps the existing
gable/hip prism. The **box path (`add_building`) has no roof-form dispatch**
(`spec.roof` is ignored there, pre-existing — KI-69), so dome/onion apply to
polygon buildings only.

```
ROOF_DOME_RADIUS_FRAC = 0.42   ROOF_DOME_DRUM_M = 1.2
ROOF_DOME_SEGS = 16            ROOF_DOME_RINGS = 6
ROOF_ONION_RADIUS_FRAC = 0.36  ROOF_ONION_HEIGHT_RATIO = 1.6
ROOF_ONION_SEGS = 16           ROOF_ONION_RINGS = 8
dome_radius_for(o: Obb) -> f64      // min(w, d) * 0.42, capped at half-min
dome_height_for(r) -> f64           // 1.2 + r (drum + hemisphere)
onion_radius_for(o: Obb) -> f64     // min(w, d) * 0.36
onion_height_for(r) -> f64          // 1.6 * r
dome_lathe(cx, cz, y0, r, drum_h, dome_h, segs, rings) -> Vec<LatheTri>
onion_lathe(cx, cz, y0, r, height, segs, rings) -> Vec<LatheTri>
push_lathe_tris(mut mb: MeshBuf, tris: [LatheTri]) -> u64
obb_dome(o: Obb, y_eave, mut tris: Vec<Tri3>) -> ()
obb_onion(o: Obb, y_eave, mut tris: Vec<Tri3>) -> ()
```

- **dome**: hemispherical dome of radius `r` on a 1.2 m cylindrical drum,
  centre at the OBB centre, base at the roof height; total height `1.2 + r`;
  **208 tris** (16 segments, 6 hemisphere rings + apex fan, 1 drum band).
- **onion**: lathe profile bulbous base → widest at 25 % → waist → pointed
  tip, radius `r`, height `1.6·r`; **240 tris** (16 segments, 8 rings + apex
  fan).
- Winding: every triangle is oriented outward (radial `desired` per segment);
  UVs are **u around** (`u = (i / segs) * round(2πr / 4)` repeats) and
  **v up** (`v = (y - eave) / 4`, the pitched-roof metre scale). Both forms
  stay inside the inscribed circle (`max radius = r ≤ 0.42·min(w, d) ≤
  0.5·min(w, d)`), min y = eave, max y = eave + height; deterministic.
  No flat cap under them (they sit on the roof plane).

**Hero extras (`hero.blood`, namespace `facade`).** Append-only extras for
the landmark / hero-building tier, drawn into the existing extras tint slots
(no new slots; `EXTRA_SLOTS` stays 17):

```
HeroExtras { spire, spire_height_m, colonnade, colonnade_cols,
             colonnade_height_m, dome, dome_radius_m, dome_height_m,
             onion, onion_radius_m, onion_height_m }
HeroExtras.none() -> HeroExtras                      // all false / 0
hero_extras_for(words: [str]) -> HeroExtras          // "spire" | "colonnade" | "dome" | "onion"
add_hero_extras(mut cm: CityMesh, spec: BuildingSpec, hx: HeroExtras) -> u64
BespokePart { slot: u64, mb: MeshBuf }
BespokeApplied { tris: u64, applied: u64, rejected: u64 }
add_bespoke_parts(mut cm: CityMesh, parts: [BespokePart]) -> BespokeApplied
```

- **spire** → `SLOT_COPPER` (`HERO_SLOT_SPIRE`): tapered octagonal spire on
  the roof centre `(spec.x, spec.z)` from `spec.h`, base radius
  `min(w, d) * 0.25` (`HERO_SPIRE_RADIUS_FRAC`), height `spire_height_m`
  (0 → `min(w, d) * 1.6`, capped 40 m), rings at 0 / 35 % / 70 % + apex,
  **40 tris** (`HERO_SPIRE_SEGS = 8`). Yaw frame: the spire axis is the
  building centre.
- **colonnade** → `SLOT_STONE_MID` (`HERO_SLOT_COLONNADE`): `colonnade_cols`
  columns per side (0 → 6) on the 4 sides of the inset rectangle
  (`inset = min(w, d) * 0.08`), each an 8-gon prism from `spec.h` to
  `+colonnade_height_m` (0 → `min(6.0, spec.h * 0.18)`), plus an entablature
  band on top (`+0.36` m up, 0.24 m out, 16 tris). **`4*cols*16 + 16` tris**
  (≤ `cols*4*24` for every `cols ≥ 1`); deterministic spacing
  `t = (k + 0.5) / cols`.
- **dome** → `SLOT_COPPER` (`HERO_SLOT_DOME`): reuses `dome_lathe` at
  `spec.h` centred on `(spec.x, spec.z)`, radius `dome_radius_m` (0 →
  `min(w, d) * 0.30`), height `dome_height_m` (0 → `radius * 0.9`; drum =
  `min(1.2, height * 0.25)`, cap = the rest), **208 tris**; ignores
  `spec.roof`.
- **onion** → `SLOT_SLATE` (`HERO_SLOT_ONION`): reuses `onion_lathe`,
  radius `onion_radius_m` (0 → `min(w, d) * 0.26`), height `onion_height_m`
  (0 → `radius * 1.6`), **240 tris**; ignores `spec.roof`.
- `HeroExtras.none()` or every flag false → **0 tris**, no buffer touched.
  `add_hero_extras` returns the tris added and adds them to `cm.extra_tris`
  (so `city_mesh_tris` stays consistent). Deterministic from `spec` + `hx`
  (no RNG).
- **Bespoke massing hook**: `add_bespoke_parts` validates each
  `BespokePart` — `slot < EXTRA_SLOTS`, `positions.len() % 3 == 0`,
  `normals.len() == positions.len()`, `uvs.len() == vertex_count * 2`,
  `indices.len() % 3 == 0`, every index `< vertex_count`, and every
  position / normal / uv finite (NaN and ±inf rejected). Valid parts are
  appended into `cm.extras[slot]` (indices re-based by the destination
  vertex count) and counted into `cm.extra_tris`; invalid parts are dropped.
  Returns `BespokeApplied { tris, applied, rejected }` (pure data, no
  closures).

### Textures (`textures.blood`, `storefront.blood`, `facade.blood`)

Tile layout constants: `TILE_W = TILE_H = 1024`, `WALL_CELL = 256`,
`TILE_COLS = TILE_ROWS = 4` (wall albedo, one cell = bay × upper floor);
`LIGHT_W = LIGHT_H = 512`, `CELL = 128` (emissive/probe logical cell); `STRIP_W = 256`,
`STRIP_H = 128`, `STRIP_BAYS = 4` (one bay × ground floor); `ROOF_W = ROOF_H
= 256`.

- `TexRgba { w, h, rgba: Vec<u8> }` — row-major RGBA8, row 0 = top of image.
  Accessors: `rgba_len(t)`, `rgba_at(t, x, y) -> [u8; 4]` (out-of-bounds →
  `[0,0,0,255]`), `rgba_view(t) -> [u8]` (read-only slice of the pixels),
  `tex_get(t, x, y) -> [u8; 3]`, `tex_set(mut t, x, y, c)`, `tex_new(w, h)`.
  Drawing helpers: `fill_rect`, `fill_rect_mul`, `fill_glass_v`, `blend_rect`.
- `facade_wall_texture(style, variant)` / `facade_wall_texture_wear(style, variant, wear)` -> `TexRgba` —
  1024² wall albedo (4×4 cells of 256 px): hi-res base (variant palette) restored
  in wall fields over a 2x upscaled logical stage plus crisp 1024² overlays.
  Brick 160 courses × 56 bricks (6.4/18.29 px = ~0.075/0.21 m at 3.0/3.6 m per
  256 px), running bond with half-brick (9.14 px) offset, ~1 px grey-tan mortar
  (`(130,123,110)`, low-contrast, periodic variation), per-brick tone ±6% and
  occasional dark brick (<1.1%; total dark <2.5%), fine grain/mottle, dressed
  stone lintel+keystone or soldier course, 6-over-6 sash, weathering overlay
  (short rain streaks under some sills, corner soot, occasional efflorescence,
  bottom-row grime) faded back to the periodic base at the tile border. Quoins
  and downpipes are **geometry extras** (not painted). Render shutters, dressed
  lintel, 1-over-1/casement sash; glass variant-tinted panes with
  reflections/spandrel/transom/blinds/curtains; grid 256 px precast panels with
  bevels/pores/tie holes/2x2 muntins; warehouse 16 px corrugation/seams/bolts/
  rust; civic ashlar, pilasters, entablature, keystone, stone muntins, plus
  per-cell tinted reflective glazing in the window frame. `wear` (`WEAR_CLEAN`/
  `WEAR_WEATHERED`) scales rain/soot/efflorescence/bottom-row grime. Tile edges
  are strictly seamless: the outer 12 px fade to `wall_base_pixel` so border
  columns/rows equal the periodic base (edge-diff <= base edge-diff + 1).
- `facade_wall_lights(style, variant) -> TexRgba` — 512² emissive tile on a
  strict 4×4 logical grid sharing the wall cells' UVs (`CELL = 128`, wall cell
  = 256). Lit windows are grouped into horizontal room runs (2–3 bays; masonry
  styles may reach 4; glass/grid never light a full 4-bay row), upper rows are
  sparser, room kind/tier follow cumulative cyclic schedules balanced across
  all 16 variants (cool ~30%, dim/normal/hot ~55/35/10), v0.4.0 interior depth:
  bright ceiling light line (offset off blind panes), wall-lamp radial glow +
  main lamp glow, darker top/bottom edges and corner vignette, stronger
  window-sill floor shadow on masked panes; blinds at 1/4, 1/2, 3/4 cover
  (gradient slats; hem), side curtains with width fractions + sheer, lowered
  louvre blades, varied furniture silhouettes, clear glass ceiling line;
  mullion/frame dark cuts match the wall pane pattern per variant and stay
  clear of the probe/sample columns. Channels clamped ≤ 246 (fixtures max R
  231–238, clipped fraction 0.0000 for every style). Helpers unchanged:
  `glass_panes`, `window_probe`, `cell_lit`, `cell_level`, `lit_mask_probe`.
- `facade_storefront_texture(style, variant) -> TexRgba` — 256×128 albedo
  strip, 4 bays × 1 ground floor: one continuous framed fascia band with one
  background colour per style and a legible tenant name in the variant's glyph
  style on **every** bay (curated 16-name pool permuted per building seed, so
  the four bays of a strip are distinct; no blank/patchwork panels; warehouse
  gets a compact top fascia strip above its shutters/doors; v0.4.1 margins >= 4
  px and occluder clearance). Daytime display
  glass now carries a sky-gradient reflection (cool top → lighter horizon band
  → darker street-level bottom), mullion/transom frames, door push bars and
  kickplates, subtle interior shelf/counter/poster silhouettes and per-bay
  variation (no dead-black panes). Doors rotate with `door_bay_variant`;
  warehouse bays follow `warehouse_form`. Variant 0 matches the v0.3.1 door
  bay. Component helpers: `draw_storefront_bay`, `draw_storefront_bay_variant`.
- `facade_storefront_lights(style, variant) -> TexRgba` — 256×128 emissive
  strip: shop-window panes with silhouette, door/fanlight, warehouse wall
  lamps and a warm **sign lightbox** per lit bay (dim panel backlight + lit
  tenant lettering + accent underline matching the albedo tenant/glyph style
  and sharing `storefront_sign_panel` + `sign_layout`, so the night glow is a
  glyph-shaped mask rather than a blank pale square); pair-correlated lit gate
  so runs vary bay to bay; every channel clamped ≤ 236 (fixtures max R 236,
  clip 0.0000). Component helpers: `draw_storefront_lights_bay`,
  `draw_storefront_lights_bay_variant`.
- `roof_texture(variant) -> TexRgba` — 256² flat-roof gravel/tar luminance map
  (seamless 128 px seams, patches, pebbles); multiply by `StyleSpec.roof_tone`.
- `roof_pitched_texture(style, variant) -> TexRgba` — 256² pitched-roof
  luminance map: terracotta shingle (brick), grey shingle (render), slate
  (civic), tar membrane (glass, grid), galvanised standing-seam metal mode 4
  (warehouse, v0.4.1: mid-grey 64 px vertical seams + 128 px laps, calm
  ~434 mean luma, contrast ≤ 150); 16 px courses, 32 px tabs staggered half a
  tab, shadow lines, per-tab tone (non-warehouse modes); multiply by
  `StyleSpec.roof_tone`.
- `wall_base_pixel(style, x, y, seed)` / `wall_base_pixel_variant(style, x, y, seed, variant)`
  and `fill_wall_base` / `fill_wall_base_variant` — per-pixel wall base pattern,
  periodic over 1024 px (variant 0..3 selects colour scheme).
- `gable_texture(style, variant) -> TexRgba` — 512×256 plain-masonry gable-end
  tile (v0.3.1): a 512×256 crop of `wall_base_pixel_variant` at the wall's
  native px/m scale (2 bays wide × 1 floor tall, same seed as the wall tile),
  wrapped on pitched-roof gable triangles (`MeshOpts` tint 1, repeat sampler).
  Brick bond tiles seamlessly (2 bays = 28 bricks of the 56-brick period, 1
  floor = 40 courses of 6.4 px); no windows/sills/overlays, no wear overlay.
- `facade_texture_set(style, variant)` -> weathered `TexSet`;
  `facade_texture_set_wear(style, variant, wear)` -> `{ style, variant, wear,
  wall, wall_lights, storefront, storefront_lights, roof, roof_pitched, gable,
  wall_normal, orm, storefront_orm, roof_orm, sizes }`. `pick_variant_wear(style, seed)` -> `(variant, wear)`
  picks per building; `default_variant_wear(style)` -> the shipped baked
  default per style (brick 0 clean, render 1 weathered, glass 0 clean, grid 1
  clean, warehouse 3 weathered, civic 3 weathered) for consumers that
  bake/cache one tile set per style (`blood run --release facade.main --
  --tiles-dir <dir>` writes the 84 default PNGs + `manifest.tsv` = 12 per
  style for 7 styles, 19.02 MiB total PNG bytes (4.9 MiB raster), plus
  NOTES.md: wall, lights, storefront, storefront lights, roof, pitched, gable,
  wall_normal, orm, storefront_orm, roof_orm, detail_normal).
- Memory (base level, v0.6.0): one `TexSet` = `texset_bytes_per_style() =
  9,043,968` B (8.625 MiB: 1024² wall 4 MiB + 512² lights 1 MiB + two 256×128
  strips + two 256² roofs + 512×256 gable 0.5 MiB + 512² wall normal 1 MiB +
  512² wall ORM 1 MiB + 256×128 storefront ORM 0.125 MiB + 256² roof ORM
  0.25 MiB); per-style detail tile 4,194,304 B (4 MiB, 1024² normal + alpha
  height); one style incl. detail = `texture_bytes_per_style() =
  13,238,272` B (12.625 MiB); all 7 styles one variant each =
  `texture_bytes_all_styles() = 92,667,904` B (88.38 MiB); all 4 variants × 7
  styles = `texture_bytes_all_variants() = 282,591,232` B (269.5 MiB; upload
  only needed variants); an app upload set of 12 TexSets + 7 detail tiles =
  `12 × 9,043,968 + 7 × 4,194,304 = 137,887,744` B (**131.5 MiB**, mips
  ×1.33 ≈ 175 MiB; versus 109.5 MiB base in v0.5.0; well under the Wave 11
  500 MiB ceiling); `texset_bytes(ts)` sums an actual set's 11 buffers.
- PNG helpers: `to_png(t) -> Vec<u8>` (deterministic via `png.encode`),
  `wall_png`, `wall_png_wear`, `wall_lights_png`, `storefront_png`,
  `storefront_lights_png`, `roof_png(variant)`, `roof_pitched_png(style,
  variant)`, `gable_png(style, variant)`, `wall_normal_png(style, variant)`,
  `orm_png(style, variant)`, `storefront_orm_png(style, variant)`,
  `roof_orm_png(style, variant)`, `detail_png(style)`;
  `sign_panel_png(style, seed)`, `hanging_sign_png(style, seed)`,
  `address_plaque_png(style, seed)`.

### Wall fit and UV mapping (`geometry.blood`)

```
WallFit { bays, floors, upper_floors, bay_w, floor_h, storefront_h, upper_h, u0, v0, u1, v1 }
WallUv  { u, v, storefront }
```

- `wall_fit(wall_len, height, spec) -> WallFit` (and `wall_fit_style(
  wall_len, height, style)`): `wall_len` clamped to ≥ 0.5 m, `height` to ≥ 2.0
  m; `bays = max(1, round(wall_len / bay_m))`, `floors = max(2, round(height /
  floor_m))`, `floor_h = height / floors`, `storefront_h = min(floor_h *
  ground_scale, 0.72 * height)`, `upper_h = height - storefront_h`,
  `upper_floors = floors - 1`, `bay_w = wall_len / bays`, `u0 = v0 = 0`,
  `u1 = bays / TILE_COLS` (u span of the upper band and both storefront
  strips), `v1 = -upper_floors / TILE_ROWS` (v at the roof; v grows downward
  in the tile image, row 0 at the storefront top, so negatives wrap upward).
- `upper_uv(wall_len, fit, s, y) -> [f32; 2]`, `storefront_uv(fit, s, y) ->
  [f32; 2]` (v = 1 at the pavement, 0 at the storefront top),
  `wall_uv_for_wall(wall_len, fit, s, y) -> WallUv` (picks the storefront
  band when `y < storefront_h`, else the upper band).

### Geometry builder (`geometry.blood`)

```
BuildingSpec { x, z, w, d, h, yaw, style, variant, seed, pitched, balconies, awning }
BuildingStats { wall_tris, roof_tris, pitched_tris, gable_tris, extra_tris,
                total_tris, bays, floors, balconies, roof_units, dormers }
CityMesh { upper: Vec<MeshBuf>, front: Vec<MeshBuf>, roofs: Vec<MeshBuf>,
           pitched: Vec<MeshBuf>, gables: Vec<MeshBuf>, extras: Vec<MeshBuf>,
           n_buildings, wall_tris, roof_tris, pitched_tris, gable_tris,
           extra_tris }
```

- `building_spec(x, z, w, d, h, style, variant, seed) -> BuildingSpec` —
  `yaw = 0`, pitched/balconies/awning requested true (the style spec gates
  them).
- `city_mesh_new() -> CityMesh` — allocates 6 meshes per per-style group
  (`upper`, `front`, `roofs`, `pitched`, `gables`) and `EXTRA_SLOTS` extras
  meshes. Consumer batching: draw `upper[s]` with `TexSet.wall` of style `s`,
  `front[s]` with `TexSet.storefront`, `roofs[s]` with `TexSet.roof`,
  `pitched[s]` with `TexSet.roof_pitched` (tinted by `StyleSpec.roof_tone`),
  `gables[s]` with `TexSet.gable` (tint 1, repeat), and `extras[k]` tint-only
  with `extra_tint(k)`. `city_mesh_tris(cm)` totals all counters.
- `add_building(mut cm, spec) -> BuildingStats` — adds four wall faces
  (upper + storefront quads, each face fitted to its own length/height so
  front w and side d get separate bay counts), flat roof quad or pitched
  gabled roof (shingle/slate slopes into `pitched[style]` with meter-scaled
  UVs; gable ends into `gables[style]` with UVs in the 512×256 wall-base tile's
  metres — u = wall offset / (2 bay_m), v = height above eave / floor_m; ridge
  cap/chimneys into extras), and style-gated extras (v0.4.0 structural variant
  families):
  - pavement plinth (concrete grey `SLOT_PLINTH`) **plus continuous rain
    gutter attached under the eave/cornice** (one wall-backed prism spanning
    the front, plus a pitched-roof eave variant) **and two corner downpipes**
    at ±(hw−0.10), sitting proud of the quoins (`hd+0.18`) on wall brackets
    with hopper heads, collars and base shoes — never inside the shopfront bay
    span; every style;
  - brick: continuous full-height alternating long/short quoin chain at both
    front corners (from plinth to roof, one course every 0.32 m, half-brick
    projection over a thin shadow-gap backing); per-window sills by
    `sill_family` (0 flat projecting, 1 corbel-bracket pair, 2 deep drip-nosed
    with metal drip strip) and lintels by `lintel_family` (0 one-piece + cream
    keystone, 1 two-piece split + metal key, 2 monolithic); projecting glazed
    bay windows `BAY_DEPTH = 0.72` m (see below); chimney stacks, dormers with
    framed glazing, eave fascia;
  - render: per-window sills + jamb strips (same sill/lintel family schedule),
    same glazed bay windows, entrance canopy, parapet + cap band, roof units;
  - glass: full-height corner fins, mullion fins at bay boundaries, floor
    spandrel ring bands, roof edge trim, lobby door frame, copper canopy;
  - grid: bay-boundary precast fins, floor reveal bands, single-band cornice
    with dentil row, awning, parapet + cap, roof units;
  - warehouse: front structural columns at bay boundaries (sparser double
    spacing on `warehouse_form == 1`), loading dock platform + yellow bollards,
    dock canopy width/glazed girts varying by `warehouse_form` (0..3), pitched
    roof with ridge cap, eave fascia;
  - civic: full-height corner pilasters + entrance flanks, stone base course,
    3-band stepped cornice + dentil row, per-window sills + jamb surrounds,
    string course, 4 entrance steps, copper canopy on columns with entablature
    + pediment, parapet balustrade blocks, roof units;
  - all flat-roof styles: **five** distinct roof-unit forms chosen by seed
    (`roof_unit_kinds(seed)` bitmask, ≥2 per building, stair bulkhead always):
    stair bulkhead with framed door (bit 2), louvered AC box with slat blades
    (bit 0), cylindrical tank on four legs + conical cap (bit 1), vent pipes +
    low skylight (bit 3), condenser/chiller unit with twin fan grilles +
    refrigerant pipe (bit 4); plus an occasional secondary slate box and a
    penthouse setback in a rear roof corner for ~45% of seeds
    (`roof_has_penthouse`);
  - residential: rebuilt balconies on the +Z front face — 0.90 m projecting,
    0.18 m concrete slab (`SLOT_STONE_MID`) + trim nosing, two metal corbel
    brackets under the slab, framed balcony door (trim frame, wood panel,
    dark-glazed upper pane, threshold), 2 posts, top handrail, mid rail,
    7 balusters (≥ 0.04 m bars) and 2 side rails = **23 boxes = 276 tris**
    (`BALCONY_BOXES`, `BALCONY_TRIS`); placed on upper floors starting
    0.20 m above the storefront band so the slab clears the fascia;
  - projecting bay windows (brick/render, variant-selected bay + floor span):
    0.72 m deep prism with 45° side cheeks (two-band glazing upper glass /
    lower spandrel), shaped 6-face tapered corbel pair (0.15 m wall plate ->
    0.084 m front), 15 boxes + 4 cheek quads + 4 corbel quads = **192 tris**
    (`BAY_TRIS`): overhanging cap, sill slab, shadow reveals, two corbel
    brackets, framed front panel, 3 glazed front lites (centre + sides), two
    mullions + transom + corner posts, outward normals, angled cheek
    frame/glazing quads;
  - every style: lettered hanging blade sign at a bay edge (metal arm + two
    hangers + framed warm perpendicular board + 3-glyph code bars through both
    faces) + door push bars; storefront door/fascia geometry follows
    `door_bay_variant`;
  Extras attach to the +Z face (front) only; the box is four plain walls.
  `spec.pitched` / `.balconies` / `.awning` are ANDed with the style flags.
- `door_bay(style) -> u64` — baseline storefront bay holding the entrance
  (1 brick, 2 render, 0 glass, 3 grid, 1 warehouse, 1 civic);
  `door_bay_variant(style, variant)` rotates it per building variant
  (variant 0 equals `door_bay`); steps/canopy are centred on that bay.
- `MeshBuf { positions, normals, uvs, indices }` — flat-shaded geometry:
  `mesh_new()`, `mesh_tris(m)`, `MeshBuf.vertex`, `MeshBuf.flat_tri`,
  `MeshBuf.oriented_tri` (winding forced to agree with a desired normal),
  `MeshBuf.quad`, `MeshBuf.quad_uv0`, `MeshBuf.box_tint` (12-tri box with
  UV 0). Every triangle has a unit vertex normal pointing outward
  (`mesh validity` test asserts dot > 0.98 with the winding cross product).

### Low-level helpers (`util.blood`)

Math: `clamp`, `clamp01`, `clampi`, `fmax`, `fmin`, `mixf`, `smoothstep`,
`TAU`, `PI`. Colour: `srgb_to_linear`, `linear_to_srgb`, `byte_from_unit`,
`hex_rgb`, `hex_linear`, `hex3_f32`, `rgb_u8`. RNG/noise: `Rng`, `rng_new`,
`rng_next`, `rng_unit`, `rng_range`, `hash_u`, `hash_unit`, `value_noise2`,
`periodic_noise2`, `periodic_noise_xy`. Transforms: `Xf`, `xf_new`, `Xf.pt`,
`Xf.dir`. Texture primitives: `TexRgba`, `TexSizes`, `tex_new`, drawing
helpers above. Mesh primitives: `MeshBuf` and methods above.

## Guarantees and limits

- Deterministic: texture bytes, mesh buffers, tri/vertex counts, bounds and
  stats depend only on the arguments (pinned by SHA-256 fixture tables and
  mesh-case tables).
- Wall base patterns are periodic over 1024 px in both axes; wall tile edges
  fade to the periodic base (exact wrap: border pixels equal
  `wall_base_pixel`, edge-diff ≤ base edge-diff + 1); storefront/roof tiles
  are designed to wrap.
- Every emitted triangle has finite positions/UVs and a unit normal; no
  degenerate triangles; indices stay in range (`mesh validity` test).
- `add_building` clamps `w`, `d` to ≥ 1 m and `h` to ≥ 2 m so degenerate
  footprints still produce valid geometry.
- Memory: **88.38 MiB** of RGBA8 tiles for all seven styles at one variant each
  including the per-style 4 MiB detail tiles (`92,667,904` B; no mipmaps
  generated here; uploader may add ~33% for mips). An app upload set of 12
  TexSets + 6 detail tiles is 131.5 MiB base. All four variants of all six
  styles would be 213 MiB (217.0 MiB TexSets + 6 MiB detail) — upload one
  variant per style per scene (pick variant + wear with `pick_variant_wear`,
  or cycle block variants with `pick_variant_for_building`; batch only one
  texture variant per style per `CityMesh` draw group).
- Roof textures are luminance-detail maps: multiply them by
  `StyleSpec.roof_tone` (roof albedo colours live in the style palette, not
  the tile). Prefer sRGB upload + `MeshOpts.tint = roof_tone` (linear).
- Texture-first: windows are painted (albedo + emissive) on flat wall faces;
  depth comes from extras only (sills, lintels, cornice, balconies, bay
  windows, canopies, steps, quoins, pilasters, roof units) plus the normal map
  when the renderer applies `MeshOpts.normal_texture`/`normal_strength`.
  There are no recessed window reveals or true parallax interior mapping
  (Phase 0 spike math worked — parallax MAD 46.9 — but the quality gate
  failed: abstract flat cutouts, no glass cue; deferred out of v0.4 — see
  KI-24; no rooms / interior mapping in v0.5.0 per Wave 10 Decision 4 0b
  NO-GO — KI-28). Daytime glass relies on painted sky gradients + the linear
  ORM roughness/metalness + gpu3d v0.13 analytic env / captured env face-set
  (`StyleMaterial` + `set_env`/`capture_env_faces` + `orm_texture`).
  v0.6.0 adds day-interior layering (`day.blood`: day emissive dimmed by
  `day_lights_scale = 0.14`, painted pane gradient, reveal shadow ring) —
  still no interior mapping.
- **gpu3d v0.13/v0.14 recipe** (facade v0.6.0; v0.5.0 recipe plus detail
  height parallax + optional detail layer B): upload `wall`, `storefront`,
  `roof`, `gable`, `wall_lights`, `storefront_lights` as sRGB; upload
  `wall_normal`, `orm`, `storefront_orm`, `roof_orm`, `detail_normal` as
  **linear** (`srgb = false`). Per draw group set `MeshOpts.orm_texture` to
  the matching ORM (wall upper group -> `ts.orm`; front/storefront group ->
  `ts.storefront_orm`; pitched and flat roof group -> `ts.roof_orm`) with
  `roughness = 1.0`, `metallic = 0.0`, `specular = 1.0` so the map drives
  roughness/metalness; `normal_texture = ts.wall_normal` with
  `normal_strength ≈ 0.9–1.35`. **Env reflect boost:** ORM glass metalness
  0.50–0.70 with dark cool glass albedo gives a dark F0 (metallic uses albedo
  as F0), so set `env_reflect ≈ 2.6–3.2` on ORM-bound wall/front groups (and
  keep `StyleMaterial.glass_env` as the unbound fallback) for sky
  reflections to read; a grazing side face can clip near-white at 3.2 (see
  scratch `closeup_glass.png`). Feed the analytic env or captured
  `EnvFaceSet` (`set_env` with a real sky gradient — zenith/horizon/ground,
  not hemisphere/sun colours; `capture_env_faces(ctx, zen, hor, grd, sun,
  64)` + `set_env_faces`); leave masonry metal 0 (AO 0.6–1.0 darkens mortar
  joints/reveals). **Detail tile:** the slot-9 `detail_texture` overlay
  (luma detail, `detail_scale = 1/2.4` with mesh-UV walls — world-XZ UV only
  works on horizontal surfaces) proved visually indistinguishable at
  `detail_strength 0.9–1.0` in scratch (`brick_detail_raking.png` panels
  1 vs 2) because the encoded normal luma is near-neutral; the tile's real
  payoff is as a **normal map** (bind `detail_normal_texture(style)` as
  `normal_texture` on world-UV 2.4 m wall quads/passes, or keep the 1024²
  wall normal and use the detail tile only for close decals; see KI-30).
  `room_luma_std` / `pane_std` fixtures verify deeper emissive room structure
  for the app's per-pane lit mask.
- gpu3d v0.12 had scalar roughness only; v0.13 samples the ORM map (R AO /
  G roughness / B metalness) and the slot-9 detail overlay. Normal maps are
  encoded for derivative tangent frames (`+X=+u`, `+Y=+v`, `+Z` out); flat
  glass pane interiors are `(128,128,255)`.
- Signs are **pseudo-lettering** (5×7 pixel font, readable generic tenant
  names, four glyph styles) on the 256×128 storefront strip — legible at
  close/medium range but plainly bitmap/jagged up close; no kerning beyond
  fixed advance, only A–Z/0–9/`&`/`-`/`.`/space. Hanging blade signs carry a
  3-glyph code in 3D bar lettering on both faces of the warm board (fixture
  64×40 `hanging_sign`), readable in closeups but small in the city lineup.
  Normal-map relief at very narrow camera views is attenuated by the gpu3d
  derivative TBN epsilon (see known-issues KI-27); the brick-scale sheet
  compensates with normal_strength.
- Lit-window density is stylistic and seeded per (style, variant); it is not
  an occupancy simulation. Wall lights are clamped ≤ 246 (max R 231–238),
  storefront lights ≤ 236 (fixtures max R 236): clipped fraction (R ≥ 250) is
  0.0000 for every style.
- Extras are front-face (+Z) features; side and back walls are plain fitted
  walls (roofs/parapets/cornice wrap all four faces). Downpipes sit proud of
  the corner at z = hd+0.18; gutters are wall-backed under the eave. Box
  buildings still use OBB-local extras; polygon buildings (v0.7.0) use
  ring-conformant offset bands / edge-anchored boxes / interior points, so
  every extras vertex stays within 2.6 m of the footprint ring over the 995
  real rings (max 2.28 m). Saw-tooth roof risers/side profiles use a 0.6 m
  edge tolerance and glazing a 0.8 m tolerance to accommodate OBB-vs-ring
  boundary differences (~0.3–0.4 m on real footprints); the glazing quads
  offset 0.05 m outward of the riser.
- `roof_check`/`meshbuf_roof_check` boundary tolerance scales with f32 ulp at
  the coordinate magnitude (`max(1e-5, 4·ulp)`), so flat caps on buildings at
  256–700 m from the origin pass the strict f32-mesh check; structural checks
  (area, inside, crossings, shared-edge height, non-manifold) and the boundary
  length criterion stay tight and unchanged.
- Glass style constants changed in v0.7.0 (KI-43): `glass_roughness` 0.08 and
  the painted glazing gradient is ×0.56 darker; consumers that baked glass
  wall tile bytes must re-run their bake (`wall_glass.png` / all glass
  variants) and refresh any pinned material tables.
- v0.11.0 sign atlas + curtain fill (KI-65..67): the three sign maps change
  bytes and dimensions — `sign_albedo` 2048×4096 (32.0 MiB RGBA8 base; PNG
  2,021,567 B), `sign_normal` 1024×2048 RGB (6.0 MiB raw; 520,455 B),
  `sign_emissive` 1024×2048 RGB half-res (6.0 MiB raw; 621,411 B) — 44.0 MiB
  raw / 48.0 MiB decoded base (64.0 MiB with mips, +29.4 MiB base over
  v0.10.1); the four kit maps are **byte-identical**. All 15 sign cells are
  fixed 1024x512 grid slots (aspect 2.0, `LockAspect` board height 1.00 m at
  2.0 m wide); the three old cells moved to (0,0)/(1024,0)/(0,512). Consumers
  must re-copy the three sign maps and refresh pinned sign rect tables, and
  re-run the word-board bake order (generator -> `scripts/gen_kit_atlas.py`
  -> generator). Long words (10–11 chars) are width-limited to 126–140 px
  lettering on the 2:1 cell (KI-66); the `color_var` per-pane tint travels as
  the `pane_var` byte grid (not vertex colours) and mullion strips overlay
  the glass/spandrel quads in front of the glass inset (KI-65); curtain fill
  covers the upper facade only (storefront band untouched) and box buildings
  only via `curtain_wall_fill` (ring consumers call the face API per edge).
- v0.10.1 sign atlas re-bake (KL-f, KI-64): the three sign maps changed bytes
  (albedo 1,893,793 B, normal 379,069 B, emissive 268,743 B; the four kit maps
  are byte-identical to v0.10.0). Every sign cell now carries a 12 px keyed
  border (edge-replicated RGB under alpha 0, emissive-dark) and satisfies
  `SIGN_CELL_INK_MARGIN_PX` 8; the v0.10.0 bake packed cells tight to the ink
  (0 px). `SignFit.LockAspect` heights grow ~2.6 % for the same board width
  (the cell aspect includes the border), and a sign board's outer 12/956 of
  the cell is a transparent rim — consumers that blend sign alpha see a
  hairline board edge, consumers that ignore it see the edge-bled board colour.
- v0.10.0 kit + sign atlases (0Q raws committed, `tests/fixtures/kit/`):
  kit **35.65 MB raw / 41.94 MB decoded RGBA8 base** (53.4 MiB with mips) +
  sign **16.25 MB raw / 18.87 MB base** (24.0 MiB with mips) — 60.8 MB base /
  ~77 MiB with mips total. Provenance is a **courtesy record only** (personal
  Blood-language testbed, Wave 14 D8; KI-51) —
  `tests/fixtures/kit/SOURCES.md` carries the 9 raw sha256s, the 7 atlas PNG
  sha256s and the raw fixture record. Kit units are near-band (`LOD_NEAR`)
  geometry only; `LOD_MID`/`LOD_FAR` and `STYLE_GLASS` add nothing. Kit doors
  and recess planes draw with `cast_shadow = true` (v0.10 DoorUnit contract,
  KI-58); the near-band kit budget is ≤ **8,000 tris/site**
  (`v10_sites.tsv`: 5,986 / 598 / 4,078 / 2,222, 0 R-DOOR rejections on the
  near clusters; `v09_sites.tsv` carries the same counts).
- v0.9.0 kit geometry sits **in front of** the painted wall: the wall albedo
  alpha has no door-opening cutout, so the casing/head box stands `0.02 + 0.30
  m` proud of the wall plane and the 0.30 m reveal is measured from that front
  face (max offset 0.32 m for door/shutter, 0.18 m sign/cornice, 0.95 m
  awning; `v09_units.tsv`; KI-53). The awning cell is the only cell whose
  albedo alpha is a cutout (scalloped edge); sign boards are lit by the kit
  emissive map bound on the separate `kit_sign` buffer (KI-56).

## Non-goals

- No rendering, GPU calls, file I/O, services or failures.
- No OSM/geodata parsing, building style *picking* policy from tags, city
  layout generation, ground planes, vegetation, sky, lighting rigs, bloom or
  camera code — the app decides styles/placement and draws the buffers.
- No LOD meshes, collision, interiors, rooftops you can walk on, true
  parallax interior mapping, or real (proportional/kerning) font rendering —
  signage is a deterministic 5×7 pixel pseudo-font.
- No PNG decoding inside the library API (fixtures use the `png` dependency
  only to encode committed tiles and tests decode them to verify; the
  `--tiles-dir` example decodes the 15 committed substrate PNGs with
  `png.decode` and packs `Substrate`, keeping the library pure).
- Window relief is **near-band (80 m) only**, masonry only (brick, render,
  civic, grid), reveals + recessed painted unit; **no rooms, no bay-grid**
  (spike 0F rooms NO-GO 5.7–7.2 % parallax vs 30 % gate; bay-grid +25 % tris
  no read gain). Wear masks and substrate tiles are bake-time only — no new
  runtime texture upload (148.75 MiB stays neutral).
- Kit elements are **not flat overlay quads**: 0Q's flat-quad prototype read
  pasted-on (2 m 2/5 vs baseline 2/5), so v0.9.0 ships recessed/recess-like
  unit meshes instead (casing + reveal, standoff boards, layered cornice
  band, shutter head box, sloped awning) and no billboarded element cards.
  No door/window opening is cut into the painted wall for doors (KI-53); no
  kit units on glass curtain walls; no road/frontage data in the library —
  the longest ring edge is the frontage (KI-55).

## Named second consumers

- Any other 3D city/map view (a second map app, a terrain/trail viewer, an
  urban-planning dashboard) can depend on `facade` directly: call
  `facade_texture_set(style, variant)` for tiles, `wall_fit`/`wall_uv_for_wall`
  for custom walls, and `city_mesh_new`/`add_building` for batched geometry —
  no `skiesabove`-specific vocabulary is used (`BuildingSpec`,
  `CityMesh`, `StyleSpec` are generic).
- The 25-building deterministic test city in `tests/facade_tests.blood`
  (`t_test_city_specs`) is a template for a synthetic city fixture in any
  consumer (styles cycling, mixed footprints/heights, totals verified against
  `tests/fixtures/city_totals.tsv`).

## Example

The repository ships a runnable fixture generator as the package entry
(`examples/gen_fixtures.blood`, `entry: "facade.main"`):

```sh
blood run --release facade.main     # rewrites tests/fixtures/* (PNGs, TSVs, NOTES.md)
```

Minimal consumer sketch (pseudo-host):

```blood
// build a 3D batch for one building
let mut_cm = facade.city_mesh_new()
let st = facade.add_building(mut mut_cm, facade.building_spec(-6.0, 0.0, 12.0, 10.0, 15.0, facade.STYLE_BRICK, 0u64, 1001u64))
// st.total_tris == 6024; st.pitched_tris == 4 (slopes into cm.pitched[0]); st.balconies == 5

// upload tiles once per style/variant
let set = facade.facade_texture_set(facade.STYLE_BRICK, 0u64)
let wall_rgba = facade.rgba_view(set.wall)          // 1024*1024*4 bytes, RGBA8 sRGB albedo
let lights_png = facade.to_png(set.wall_lights)     // or upload set.wall_lights.rgba directly

// UVs for a custom wall face 12 m wide x 18 m tall:
let fit = facade.wall_fit_style(12.0, 18.0, facade.STYLE_BRICK)   // bays=3, floors=6, u1=0.75, v1=-1.25
let uv = facade.wall_uv_for_wall(12.0, fit, 6.0, 9.0)              // { u: 0.375, v: <upper band>, storefront: false }
```

Batch/draw mapping: `upper[style]` + `TexSet.wall`; `front[style]` +
`TexSet.storefront`; `roofs[style]` + `TexSet.roof` (tint `roof_tone`);
`pitched[style]` + `TexSet.roof_pitched` (tint `roof_tone`); `gables[style]` +
`TexSet.gable` (tint 1, repeat); `extras[k]` on a
white 1×1 texture tinted with `extra_tint(k)` (17 slots). Wall/lights tiles upload as
wrapped sRGB textures; emissive maps multiply by the renderer's window
emissive strength (bloom threshold ~0.85 luma: hot windows reach it, dim/normal
tiers stay below).

Kit units (v0.9.0, near band only):

```blood
// near-band wall draw: upload both ORM masks when the consumer splits them
let orm_pane_png = facade.orm_png(s, v)          // alpha = pane mask (sheen / alpha_from_orm)
let orm_open_png = facade.orm_open_png(s, v)     // alpha = outer opening mask (alpha_test / shadow caster)
// build near-band wall first, then append kit units on the same mesh
let kit_st = facade.add_building_polygon_kit(mut cm, rings, spec, facade.KitUnits.default())
// kit_st.doors/signs/cornices/shutters/awnings/tris
// draw cm.kit_door / kit_cornice / kit_shutter / kit_awning with kit albedo+normal+ORM (cast_shadow=false);
// bind ATLAS_KIT_EMISSIVE on cm.kit_sign only; alpha_test on cm.kit_awning (scallop cutout)
let split = facade.wall_mask_split(facade.orm_texture(s, v), s, v)   // orm_pane + orm_open together
```

## Testing

```
blood check . && BLOOD_NO_VERDICT_CACHE=1 blood test .
```

Run from the **package root** (this repo): the fixture tests read
`tests/fixtures/...` relative to the package root, so `blood test .` from
inside `tests/` fails 54 fixture tests with `IoError` (pre-existing, KI-68).

149 tests: 11 v0.13.0 tests in `tests/facade_v013_tests.blood` (version
0.13.0 / `package.blood` / `ROOF_COUNT` 15 / dome+onion name round-trip and
never auto-assigned; dome 208 tris and onion 240 tris — inscribed-circle
radius, bounds inside the footprint radius, min y >= eave, max y = eave +
expected height, outward winding, determinism; polygon dispatch with
u-around / v-up UVs and radial normals; hero extras `none()` no-op, flag
gating, `hero_extras_for` word mapping, spire 40 tris to eave + height on
the roof centre (auto + explicit), colonnade `4*cols*16+16` tris with
`4*cols` columns on the inset perimeter + entablature and budget, hero dome
208 / onion 240 slots `SLOT_COPPER` / `SLOT_SLATE` with explicit overrides,
all four together on a yawed building; bespoke parts valid append with
re-based indices and slot / index / NaN / uv-length rejection + totals;
regression: zero `HeroExtras` leaves the polygon building unchanged and
`default_roof_form` never returns dome/onion) + 109 pre-v0.9.0 (103 in
`tests/facade_tests.blood` + 6 v0.8.0
tests in `tests/facade_v08_tests.blood`) + 6 v0.9.0 tests in
`tests/facade_v09_tests.blood` (kit atlas fixtures: 4 map dims/sha256, 21
cells JSON/TSV, emissive sign cells, SOURCES; kit rect table +
`element_for`/`element_kind_for`/`kit_rule_units`; recessed unit meshes tri
counts, 0.30 m reveal, real depth, atlas UV rects, valid mesh; mask split
contract: ORM alpha = pane mask, `orm_open` alpha = opening mask, RGB
preserved; typology placement rules incl. LOD/disabled/width/height/house
gates; near-band kit budget ≤ +8k/site over `rings_995.txt` and roofline
checker 995/995 kept) + 8 v0.10.0 tests in `tests/facade_v10_tests.blood` (raw raws 9/9 sha +
gen_records; atlas dims/bytes/sha pins + native aspect lock + signs in the
sign atlas; sign board-gradient emissive face p99/letters/frame across 15
cells; recessed door
reveal/interior/cast_shadow/tri pins; R-DOOR invariant 0 invalid doors over
the 995-ring fixture + rule table; near-band site budgets `v10_sites.tsv` +
spill default off; spill quads/UV pool/opt-in; cornice/shutter/awning aspect +
reveal + `SignFit` lock) + 4 v0.10.1 tests in
`tests/facade_v10x_tests.blood` (sign-cell ink bounds 15/15 inside the content
rect with ≥ 8 px margin, 12 px pad baked, `sign_ink.tsv` agreement + the
v0.10.0 ink-tight crop refused as a negative control; BAKERY word completeness
— six glyph ink bands and the Y inside the content rect; sign atlas sha pins
with the four kit maps byte-identical to v0.10.0 + `cells.tsv` agreement;
keyed cell border — alpha-0 rim, edge-bled RGB, dark half-res rim) + 10
v0.11.0 tests in `tests/facade_v11_tests.blood` (sign word list —
`sign_words.txt` 15 words, cell order, old indices 0..2, kind mapping;
`sign_atlas_cells_v11` 2×8 grid of 1024×512 rects, aspect 2.0, old rects
moved, unused slot 15 empty, `LockAspect` 1.00 m board; 15/15 ink bounds +
dims/bytes/sha pins + half-res normal/emissive; word completeness 15/15 —
glyph bounds/height/pixels, one band per letter > 3000 px, min height 126 px,
pinned extremes + `v11_sign_cells.tsv` agreement; word board generator —
deterministic, equals the committed `kit/words/*.png`, sha = source pin;
curtain face fill — bays × floors panes, quads/tris, metre UVs = (x, y),
glass/spandrel/mullion planes and material split, glass inset, spandrel
share, explicit `floor_h`, spandrel clamp; coverage — 5×5 point-in-triangle
per bay × floor cell 100 % glass-or-spandrel over 6 heights × 3 lengths,
storefront open; box tower — 4 faces `face_bays 10,10,8,8`, 36 bays, 576
panes, 464 tris ≤ budget, non-glass empty, determinism; pane UV helpers +
`color_var` pane grid bounds; pinned tiny fixture `v11_fill.tsv` — stats,
hex digests, 48×28 ASCII pane map with pinned structure). The v0.9.0/v0.10.0
fixture rows for the two sign cells (`v09_units.tsv` max_y, `v10_units.tsv`
sign heights) moved with the v0.11.0 2.0 cell aspect (board height 1.00 m;
`v11_sign_cells.tsv` and `v11_fill.tsv` are new). v0.8.0 additions (the 109 pre-v0.9.0 set): 103 in
`tests/facade_tests.blood` + 6 v0.8.0 tests in `tests/facade_v08_tests.blood`
(substrate fixtures, tiles + alpha contracts, WindowRelief geometry, wear
rules + masks, extras/relief builder, site
budgets + roofline 995/995). v0.8.0 additions: scanned CC0 substrate fixtures
(15 PNGs, sha-pinned manifest + SOURCES.md; albedo luma calibration, normal
unit length / mean z, ORM AO/rough/metal/alpha ranges, PNG decode
round-trip); every wall/roof `*_sub` tile re-bakes (v08_tiles.tsv sha256 +
change flags vs v0.7.0), upload bytes neutral, wall albedo alpha = outer
opening mask, ORM alpha = pane-only mask (scalar and mask helpers agree, PNG
fixtures match), empty-substrate fallback, variant sensitivity; WindowRelief
geometry (20 tris/window, reveal offsets −0.30..+0.08, unit at depth with
metric UVs, jamb/head constants, opt-in room box, window cell table per
style × edge length, house cells); add_building_polygon_relief stats/gating
(LOD_NEAR, masonry only, reveal_depth 0 disables, AC boxes into extras, cm
counters/mesh buffers, determinism); extras_density_for table; wear_for rule
table + mask channel layout, determinism, coverage/delta gates vs 0M probes;
near-band site budgets (1,349/152/877/2,435 windows → 26,980/3,040/17,540/
48,700 tris ≤ 150,000 each) and 995/995 flat-roof checker with relief added
on the same mesh. v0.7.0 additions: boundary
tolerance unit cases (10/300/700 m, 300 m shifted flat cap ok); saw-tooth
teeth/rise table + ring-clipped roof on rectangle/L rings + glazing into
`upper[STYLE_GLASS]`; ring-conformant extras primitives (offset ring, bands,
nearest edge, edge box, interior point C-ring fallback, family builders and
overhang ≤ 2.6 m); far-LOD prism form mapping/ridge/far flat cap/0 front
tris; glass constants (roughness 0.08, scheme ×0.56, other styles unchanged);
the 995 real-ring suite (0 extras > 2.6 m, max ≤ 2.3 m, `roof_check.ok`
995/995, structural fields clean, extras 125,784 / total 174,263 tris).
v0.6.0 additions: style/roof/family
constants vs typology names; siding style (2 cladding families, distinct
variants/normal/ORM/detail); metric UV fit + pinned detail_scale/density
ratio 1.0; polygon flat roofs exact-ring + hole triangulation + checker;
polygon roofs gable/hip overhangs closed/ring-clipped saw-tooth 28/mansard 10/fixture;
DF hip complex footprints + fallback + determinism/watertight; no mirrored
lettering (`u_orientation_probe` all faces ok for 7 styles × 3 rings); day
interior fixture (14 rows) + all probes ok; LOD bands 527-ring budgets +
nine archetypes + box band shortcut; geometry families extras; siding house
roof policy & storey quantisation. v0.5.0 additions:
v0.5.0 additions: ORM maps per style × variant (all 24 sets scanned: glass
tower panes rough 0.06–0.16 / metal 0.50–0.70 / AO 1, other panes 0.05–0.12 /
0.35–0.50, masonry AO 0.60–1.0 / rough 0.62–0.86 / metal 0, glass frames
rougher, storefront ORM glass 0.05–0.12 / 0.40–0.60 + rougher frames, roof ORM
0.80–0.92 + warehouse steel metal 0.28–0.38; determinism; TexSet carries ORM
bytes; `orm_png`/`storefront_orm_png`/`roof_orm_png` + `detail_png` decode
round-trip; `orm_stats.tsv` + `orm_reflection.tsv` fixture agreement and
glass-tower highest expected env reflection); detail-normal tiles (512²
per style, unit-length decode, mean z > 0.88, seam ≤ worst interior joint
column, brick relief energy > 0.20 and per-metre 2× wall normal, PNG
round-trip, `detail_normal.tsv`); storefront daylight glass sheen
(`storefront_glass.tsv` all 24 rows ok, monotonic cool gradient, no flat
cream face ≤ 198, dark cool brick bay); lights depth (`emissive_probes.tsv`
room_luma_std and variant-0 probe beat v0.4.1 baselines, clip ≤ 1.5% / max R
200–250, storefront `pane_std` ≥ 32 + `storefront_light_std_probe` ≥ 30,
warm ≥ 0.70); roof-unit polish (tank grounded foot pads + lid apex 2.26 m,
louver lid in slate slot, chiller pipe); clean `NO. N` address plaque
(72×24, ink contrast, `address_plaque_number` 1..9, PNG roundtrip,
`plaque_<style>.png` fixtures).

- style table: metrics/palette sanity, pairwise distinctness, flag policy,
  name/id mapping, 17 tint slots, `style_table.tsv` agreement;
- wall fit/UV: fixture table (7 sizes × 7 styles), invariants (whole
  bays/floors, tiny/odd/tall/degenerate clamps), storefront/upper UV bands,
  endpoints and monotonicity; wall-face UV spans per face and bounds;
- textures: sizes + memory accounting (TexSet 9,043,968 B; style+detail
  13,238,272 B; 7 styles 92,667,904 B), determinism and variant sensitivity,
  `hashes.tsv` for all 24 style×variant sets (11 components each: wall,
  wall_lights, storefront, storefront_lights, roof, roof_pitched, gable,
  wall_normal, orm, storefront_orm, roof_orm), committed PNG fixtures (66
  style/roof rows + 6 sign panels + 6 plaques, file SHA-256 + `png.decode`
  RGBA vs `hashes.tsv` / detail tile / plaque helper), `probes.tsv` pixel
  probes;
- v0.4.0 normal maps: 512² per style, deterministic, decode unit-length within
  0.985–1.015, mean z > 0.78, sloped fraction 15–95%, flat panes at
  (128,128,255), brick mortar recess G sign reversal, glass mullion relief,
  warehouse ribs, PNG round-trip; style materials parameter bands + glass
  reflectivity ordering + `materials.tsv`; signs: 39-glyph coverage/ink/distinct
  hashes, advances and widths, sign panel deterministic/contrast/tenant variety,
  every storefront bay non-blank lettering on one palette with ≤14 flat colours,
  warehouse fascia strip;
- storefront daylight glass: sky-gradient horizon band brighter than top and
  bottom rows, no dead-black panes (min channel ≥ 14), per-bay luma variation,
  brick display-window range checks; storefront sign lightboxes glow warm at
  night and every channel ≤ 236;
- lights depth: ceiling line + corner/bottom falloff probe on clear panes,
  compact light tests for blinds/curtains/furniture/clear, all wall lights
  ≤ 246; emissive probe aggregates (runs 2–4, cool share 27–32%, dim cool,
  blind 1/4, 1/2, 3/4 present, blind_other 0, curtain/furniture/clear present,
  clip 0.0000), tier ratios (~55/35/10), grid mapping, per-cell glass
  uniqueness, soft radial glow;
- v0.3.1: gable tile is an exact 512×256 crop of the periodic wall base at the
  wall's px/m (brick tone spread sd > 4, ≥ 12 distinct sampled tones, warm
  brick mean), gable tris live in `CityMesh.gables[style]` with metre-scaled
  UVs (u = offset / (2·bay_m), v = height / floor_m) and outward face
  normals, flat roofs have none, plinth slab uses concrete `SLOT_PLINTH`
  (`#6b6a66` linear luma 0.12–0.17, < 0.35× trim beige), and
  `default_variant_wear` pins the shipped baked default per style;
- albedo details: brick bond/mortar/tone/stone-lintel vs soldier course,
  6-over-6 muntins/no painted quoins or downpipe (geometry extras instead),
  glass gradient/spandrel/mullion shadow/interior hints, render
  shutters/lintel/meeting-rail, civic pilaster/keystone/tinted glass/sill/
  ashlar joints, grid joints/bevel/spandrel, warehouse ribs 16 px/seams/
  fasteners/rust/roller slats/hazard strip/lamp, storefront coherent fascia
  (same bg across bays) + dark shop glass, style distinctness, 4-variant
  palettes, clean/weathered wear, deep-detail presence probes, strict tile
  wrap probe (border pixels equal periodic base, edge diff ≤ base + 1);
- roof tiles: shingle course shadow, half-tab stagger, per-tab tone, slate/
  tar/gravel differences, seams, periodic noise;
- lit-window / emissive probes: aggregate density bands, room runs (2–3
  bays; glass/grid never full-width 4), cool share 25–35% (28.5–32.2%),
  per-column spread, dim cool > 0, blind 1/4 1/2 3/4, curtains/furniture/
  clear present, clip_frac ≤ 1.5% and max R ≤ 250 (measured 0.0000 / 226–232),
  lights-grid 4×4 mapping test (lights cells share wall cell rects; wall
  probe inside glass/not black; lit probe implies `cell_lit`), per-cell glass
  uniqueness (16 distinct reflection signatures per style), radial lamp
  glow softness (monotonic multi-level falloff + many luma levels in a pane),
  dim/normal/hot tier ratio test (~55/35/10, clear separation), storefront
  emissive stats (no clipping, max channel ≤ 245, recomputed totals);
- v0.4.1 fix-round tests: sign tenant permutation (24 seeds/style),
  `sign_probes.tsv` (every style/variant/bay: margins >= 4 px, scale >= 1, no
  downpipe/portal/canopy/bracket hit, rendered fg columns inside layout box,
  `STUDIO 9` full glyphs including final `9`); `hanging_signs.tsv` + 3D blade
  glyph bars on both ±X faces; `lit_sign_probes.tsv` (96 rows: glyph mask
  precision/recall 1.000, contrast >= 311, max channel 236, >= 3 luminance
  levels in lit panel); corbel taper (front narrower & higher underside than
  wall plate), bay cheek two-band glazing, balcony slab meets wall plane;
  render/grid/glass variant structural metrics + render v1 raised parapet
  block vertex probe; `glass_reflections.tsv` probe per variant (monotonic
  top→bottom, max adjacent pane delta < 10, phase <= 0.0151) + rendered pane
  adjacency smoothness; `roof_luma.tsv` (warehouse mean 330–520, contrast <=
  150, sd < 25, subtle seam, all rows ok); layout_variants variant metrics;
- geometry: `mesh_cases.tsv` (tri/vertex counts, bounds, slot usage,
  balconies/units/dormers) for 10 cases, full mesh validity (finite buffers,
  unit normals, winding/normal agreement, no degenerate tris, index range,
  counter agreement), 25-building city totals vs `city_totals.tsv` + budget
  (75,370 tris ≤ 150,000; all 17 extras slots used), balcony rebuild (slab
  0.90 m, wood door, dark glass, toggling balconies removes exactly 276 tris
  each), bay windows (0.72 m projection, two-band glazed cheeks, tapered
  corbels, headers, 192 tris),
  quoins covering every floor from <0.45 m to near roof, corner downpipes at
  the corners with shoe/hopper and no shopfront-bay intrusion, wall-backed
  continuous gutter span, roof units (5 forms incl. chiller fan slab and
  penthouse door probe), per-building variant cycling and families
  (`layout_variants.tsv`), determinism + seed sensitivity, flag gating
  (pitched vs flat, balcony `BALCONY_TRIS` delta, awning 6-tri delta, style
  overrides), yaw rotation bounds, pane layout vs `win_w`/`win_h`, PNG helper
  round-trip, tiny/degenerate specs.

Fixture provenance: everything under `tests/fixtures/` is produced by running
`blood run --release facade.main` (see `tests/fixtures/NOTES.md` for the file
list, SHA-256 digests, memory and lit-window tables) — **except**
`tests/fixtures/rings_995.txt`, which is copied verbatim from the Wave 11
spike 0b footprint extract (`~/.hermes/cache/scratch/wave11-spike-0b/out/
footprints/rings.txt`, same file as wave12-spike-0F `out/footprints/
rings.txt`, sha256 `bb754a8c…`): 995 real OSM footprints (527 chicago_res, 26
chicago_ind, 239 golden, 203 loop, full 4-decimal metre coordinates kept,
189,257 B) in the `site id levels height roof material n x z …` line format
used by the 995-ring suite test. `lit_stats.tsv` /
`storefront_stats.tsv` / `emissive_probes.tsv` / `orm_stats.tsv` /
`orm_reflection.tsv` / `detail_normal.tsv` / `storefront_glass.tsv` /
`mesh_cases.tsv` / `city_totals.tsv` / `materials.tsv` /
`layout_variants.tsv` record actual generated values; tests regenerate and
compare.

Measured fixture numbers (v0.6.0): 25-building test city **76,255 tris** (7 styles)
(walls 400, flat roofs 32, pitched 36, extras 74,884, gables 18; 99.4%
extras share; ≤ 150k budget; +1,020 tris over v0.4.1 from roof-unit lids,
tank legs/collar, chiller pipe runs). Lit fractions over 16 variants: brick
32.8%, render 39.1%, glass 44.9%, grid 40.6%, warehouse 19.9%, civic 30.1%;
runs 2–4; cool share 27.2–32.4%; dim cool 9–27 cells/style; blind 1/4, 1/2,
3/4 present; blind_other 0; curtains/furniture/clear present; clipped
(R ≥ 250) fraction 0.0000, max R 246. Room luma std (16-variant means):
brick 27.55, render 25.91, glass 24.59, grid 26.27, warehouse 20.05, civic
25.16; variant-0 vs v0.4.1: 24.74 vs 24.02, 27.19 vs 22.54, 22.42 vs 19.74,
20.89 vs 20.18, 23.71 vs 21.92, 26.43 vs 24.70 (all higher). Storefront
emissive: pane_std 36.5–48.6 (v0.4.1: 33.7–45.6), warm fraction 1.0, max R 236,
clip 0. Sign clearance: all 96 sign probes ok, min left/right ink margin
4 px, max fit scale 2, zero occluder hit. Lit-sign mask: 96/96 ok,
precision/recall 1.000, min contrast 311.6, max channel 236. Curtain-wall
reflections: all 4 variants monotonic, adjacent pane delta 6.5–9.5 luma
units (≤ 10), |phase| ≤ 0.015. Roof luma: warehouse pitched mean 433.9,
contrast 109.0 (calm band), flat roof contrast ≤ 300. Storefront glass
sheen: all 24 rows ok, horizon 142–185 vs top < 130 / bottom < 110,
cool_ratio 1.34–1.45, max pane luma ≤ 198. ORM reflection: glass tower
0.52–0.56, brick 0.38–0.40, masonry walls dielectric; ORM wall AO mean
0.80–0.91, pane metal 0.60/0.43, storefront glass 0.05–0.12 / 0.40–0.60.
Detail tile: brick relief energy 0.278 (0.116/m vs wall 0.041/m = 2.8×),
seam 0.409 ≤ worst interior joint column 0.593; mean nz 0.901.
Texture memory per style **TexSet 9,043,968 B (8.625 MiB)**, incl. detail
tile **13,238,272 B (12.625 MiB)**; seven styles one variant **92,667,904 B
(88.38 MiB, ≤ 64 MiB ceiling)**; all variants 223,346,688 B (213 MiB); app
upload set 12 TexSets + 6 detail tiles = **137,887,744 B (131.5 MiB base;
145.6 MiB with mips)**. Scratch gpu3d v0.13.0 renders (ORM slot 5, detail slot
9, env face-set, StyleMaterial; 24-sample mip textures; shot member source
`shot/src/main.blood` in the `wave10-facade-v050` scratch workspace, sheets
in `~/.hermes/cache/scratch/wave10-facade-v050/out/`, 2026-12-27):

- `closeup_brick_orm.png` (day brick upper wall, env face-set + ORM +
  wall_normal 0.92 + detail slot 9): vision **PASS (moderate)** — brick relief
  now reads as beveled/chipped masonry with joints/trim crevice darkening
  ("clearly improved over plain painted brick, ~6–7/10"); glass panes
  soft blue env reflection; limits: embossed/pillowed look, soft mortar,
  no parallax, weak contact shadows; env_reflect boosted 3.2×.
- `closeup_glass.png` (glass tower, env face-set + ORM + env boost 3.2):
  vision **PARTIAL** — visible blue sky sheen, per-pane variation and a bright
  grazing side face; not crisp mirror reflection (uniform sky env, dark
  metallic F0 from albedo, side face near-clipped); per-pane square pattern
  from albedo interior hints repeats visibly.
- `closeup_brick_detail.png` (2-panel sheet: balcony/bay corbels; entrance):
  vision **PASS** — corbels read as attached supports under slabs/bays, no
  floating or misaligned pieces; plaque clean and legible as **NO. 9**
  (pixel font), no garbled letters.
- `brick_detail_raking.png` (3 panels: facade raking, detail overlay on,
  detail tile bound as normal map on a 5 m grey test wall at 2.4 m): vision
  **FAIL on slot 9 overlay, PASS on tile-as-normal** — panels 1 vs 2 are
  effectively indistinguishable (slot-9 luma overlay does nothing visible);
  panel 3 now reads as natural chipped/uneven brick relief under raking
  light after irregular chip/height variation (mean |nx| 0.067, |ny| 0.203,
  nz 0.915, relief energy 0.258, 0.107/m vs wall 0.041/m = 2.6×).
- `city_dusk_lights.png` (all 6 styles, dusk, emissive wall+storefront):
  vision **PARTIAL** — six lit styles, warm/cool mix, signs and shop shelf
  silhouettes; upper windows still read mostly as flat glowing panes at
  lineup scale. Close dusk view `dusk_lights_close.png` (render/glass/grid):
  storefront shelf/bottle rows and some blind/curtain bands + cool TV/office
  panes read; lamp cores, furniture silhouettes and counters are not legible
  at this scale — the 2D-mask limit recorded in KI-28 (interior mapping
  0b NO-GO).
- `lineup_day.png` (6 styles, day): vision **PASS** — all six fully in
  frame including glass tower cap; distinct archetypes, coherent palette,
  "strong stylized city set (B+/A- for mid/background use)"; limits: flat
  daylight (no cast shadows), tiny pseudo-text signs, subtle glass
  reflections on non-tower styles.
Overall architectural asset realism remains ~6–7/10 (stylised texture
detail, no SSR or baked shadows), not photoreal by design.

Known limits and accepted issues are tracked in `docs/known-issues.md`.
