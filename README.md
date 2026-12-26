# facade

Use when a 3D city/map view needs procedural building facades — six building
styles with fitted window grids, storefront strips, roof materials, room-based
lit-window emissive tiles, and batched geometry extras (cornice, parapet,
balconies, entrance steps/canopy, roof units, pitched roofs) — without any
model files or textures shipped with the app.

Status: **v0.3.1** (Blood 0.0.19). Pure library: no services (`grep -n
"needs\s*{" src/` is empty), deterministic, no rendering/GPU types, no sky or
app vocabulary. Depends on `geom` (`Vec3`) and `png` (`png.encode` /
`png.Image` for PNG helpers and fixtures).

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
STYLE_BRICK=0  STYLE_RENDER=1  STYLE_GLASS=2  STYLE_GRID=3  STYLE_WAREHOUSE=4  STYLE_CIVIC=5
STYLE_COUNT=6  VARIANTS=4
```

style table: `style_id(name) -> u64` (names `brick`/`render`/`glass`/`grid`/
`warehouse`/`civic`; unknown → brick), `style_name(style) -> str` (unknown ids
clamp to `civic`), `style_spec(style) -> StyleSpec`:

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

Window proportions (`win_w`×`win_h`): brick 0.50×0.516, render 0.438×0.50,
glass 0.938×0.656, grid 0.563×0.469, warehouse 0.531×0.281, civic 0.438×0.50.
Base lit fractions: brick 0.46, render 0.48, glass 0.58, grid 0.42, warehouse
0.16, civic 0.38 (measured aggregate densities over 16 variants: see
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
  all 16 variants (cool ~30%, dim/normal/hot 55/35/10), blinds at 1/4, 1/2,
  3/4 cover (gradient slats; hem), side curtains with width fractions + sheer,
  lowered louvre blades, varied furniture silhouettes (desk+chair, plant,
  picture frame, sofa), clear glass ceiling line; double radial lamp glow (soft
  core + wide dim halo), mullion/frame dark cuts matching wall panes. Hot tier
  caps R ≤ 250 (fixtures max 226–232, clipped fraction 0.0000 for every style).
  Helpers: `glass_panes(style) -> Panes` (glass sub-pane rectangles in cell
  coordinates), `window_probe(style) -> (u64, u64)` (upper-left sub-lite pixel
  inside the first pane, clear of cuts), `radial_falloff(d, r)`, `lit_base(kind)`,
  `lit_colour(kind, level)`, `cell_lit(lights, style, col, row)`,
  `cell_level(lights, style, col, row)` (peak over top/mid/bottom centre samples).
- `facade_storefront_texture(style, variant) -> TexRgba` — 256×128 albedo
  strip, 4 bays × 1 ground floor: one continuous framed fascia band (single
  background colour per style, full 64 px per bay, light top reveal, dark
  underside, slim 2 px bay dividers; one repeated abstract logo/word-bar motif
  per style; palette: glass graphite/cyan, grid charcoal/amber, warehouse
  ochre/black, civic stone/brown, render teal/cream, brick forest green/cream),
  doors (brick panel door, render teal panel door, grid glass door, warehouse
  roller shutters + slatted personnel door + strip window, glass lobby door +
  sidelights, civic portal with columns/fanlight/double doors), display windows
  as dark glass with subtle reflection bands (no painted shelves/product
  blocks; interior content lives in emissive), plinth/stone base. Component
  helper: `draw_storefront_bay(mut t, style, bay, seed)`.
- `facade_storefront_lights(style, variant) -> TexRgba` — 256×128 emissive
  strip (moderate glow: shop-window panes with silhouette, door/fanlight,
  sign motif glow, warehouse wall lamps), pair-correlated lit gate so lit runs
  vary bay to bay; no channel reaches 250 (fixtures max 183–239), so storefront
  glow stays below the bloom threshold while wall lights supply the halos.
  Component helper: `draw_storefront_lights_bay(mut t, style, bay, seed)`.
- `roof_texture(variant) -> TexRgba` — 256² flat-roof gravel/tar luminance map
  (seamless 128 px seams, patches, pebbles); multiply by `StyleSpec.roof_tone`.
- `roof_pitched_texture(style, variant) -> TexRgba` — 256² pitched-roof
  luminance map: terracotta shingle (brick), grey shingle (render), slate
  (warehouse, civic), tar membrane (glass, grid); 16 px courses, 32 px tabs
  staggered half a tab, shadow lines, per-tab tone; multiply by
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
  sizes }`. `pick_variant_wear(style, seed)` -> `(variant, wear)` picks per
  building; `default_variant_wear(style)` -> the shipped baked default per
  style (brick 0 clean, render 1 weathered, glass 0 clean, grid 1 clean,
  warehouse 3 weathered, civic 3 weathered) for consumers that bake/cache one
  tile set per style (`blood run --release facade.main -- --tiles-dir <dir>`
  writes the 42 default PNGs + `manifest.tsv`).
- Memory: `texture_bytes_per_style() = 6,553,600` B (6.25 MiB; 1024² wall 4 MiB
  + 512² lights 1 MiB + two 256×128 strips + two 256² roofs + 512×256 gable
  0.5 MiB); all 6 styles at one variant = `texture_bytes_all_styles() =
  39,321,600` B (37.5 MiB, inside the 48 MB ceiling); all 4 variants × 6
  styles = 150 MiB (upload only needed variants); `texset_bytes(ts)` sums an
  actual set's buffers.
- PNG helpers: `to_png(t) -> Vec<u8>` (deterministic via `png.encode`),
  `wall_png`, `wall_lights_png`, `storefront_png`, `storefront_lights_png`,
  `roof_png(variant)`, `roof_pitched_png(style, variant)`, `gable_png(style,
  variant)`.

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
  cap/chimneys into extras), and style-gated extras:
  - pavement plinth (concrete grey `SLOT_PLINTH`, v0.3.1), rain gutter + two
    downspouts (all styles);
  - brick: continuous alternating long/short quoin chain up both front
    corners (half-brick projection over a thin dark shadow-gap backing),
    per-window sills + lintels, two projecting glazed bay windows on one
    upper bay (angled side cheeks + three framed glass lites/mullions/transom
    + corner posts + cap/sill + shadow reveals + corbel brackets, aligned to
    the first two floors' window rects), bay-edge downpipe with hopper head
    and wall brackets, chimney stacks, dormers with framed glazing, eave
    fascia;
  - render: per-window sills (stone-mid) + stone jamb strips, same glazed bay
    windows + bay-edge downpipe, entrance canopy, parapet + cap band, roof
    units;
  - glass: full-height corner fins, mullion fins at bay boundaries, floor
    spandrel ring bands, roof edge trim, lobby door frame, copper canopy;
  - grid: bay-boundary precast fins, floor reveal bands, single-band cornice
    with dentil row, awning, parapet + cap, roof units;
  - warehouse: front structural columns at bay boundaries, loading dock
    platform + yellow bollards, dock canopy on posts, pitched roof with
    ridge cap, eave fascia;
  - civic: full-height corner pilasters + entrance flanks, stone base course,
    3-band stepped cornice + dentil row, per-window sills + jamb surrounds,
    string course, 4 entrance steps, copper canopy on columns with
    entablature + pediment, parapet balustrade blocks, roof units;
  - all flat-roof styles: roof units chosen by seed from four distinct forms
    (`roof_unit_kinds(seed)` bitmask, at least two per building): stair
    bulkhead with framed door (always), louvered box with slat blades,
    cylindrical tank on four legs + conical cap (8-sided prism), vent pipes +
    low skylight frame/glass, plus an occasional secondary slate box;
  - residential: balconies on the +Z front face (mid-tone stone slab + trim
    lip, glazed balcony door over wood panel, 2 posts, top + mid rails,
    4 balusters, 2 side rails = 17 boxes = 204 tris each) placed
    deterministically per upper floor;
  - every style: clean hanging blade sign at a bay edge (metal arm + two
    hangers + warm sign board, no slab over the fascia) + door push bars;
  Extras attach to the +Z face (front) only; the box is four plain walls.
  `spec.pitched` / `.balconies` / `.awning` are ANDed with the style flags.
- `door_bay(style) -> u64` — storefront strip bay holding the entrance (1
  brick, 2 render, 0 glass, 3 grid, 1 warehouse, 1 civic); steps/canopy are
  centred on that bay.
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
- Memory: 34.5 MiB of RGBA8 tiles for all six styles at one variant each (no
  mipmaps generated here; uploader may add ~33% for mips). All four variants
  of all six styles would be 138 MiB — upload one variant per style per scene
  (pick variant + wear with `pick_variant_wear`).
- Roof textures are luminance-detail maps: multiply them by
  `StyleSpec.roof_tone` (roof albedo colours live in the style palette, not
  the tile).
- Texture-first: windows are painted (albedo + emissive) on flat wall faces;
  depth comes from extras only (sills, lintels, cornice, balconies, canopies,
  steps, quoins, pilasters, roof units). There are no recessed window reveals
  or interior rooms.
- Lit-window density is stylistic and seeded per (style, variant); it is not
  an occupancy simulation. Hot-tier peak caps R at ~226–232 (< 250): measured
  clipped fraction (R ≥ 250) is 0.0000 for every style; documented threshold
  ≤ 1.5%.
- Extras are front-face (+Z) features; side and back walls are plain fitted
  walls (roofs/parapets/cornice wrap all four faces).
- Sign motifs are non-readable block shapes (logo square + word bars); no
  font rendering.

## Non-goals

- No rendering, GPU calls, file I/O, services or failures.
- No OSM/geodata parsing, building style *picking* policy from tags, city
  layout generation, ground planes, vegetation, sky, lighting rigs, bloom or
  camera code — the app decides styles/placement and draws the buffers.
- No LOD meshes, collision, interiors, rooftops you can walk on, or text
  signage.
- No PNG decoding inside the library API (fixtures use the `png` dependency
  only to encode committed tiles and tests decode them to verify).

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
// st.total_tris == 4480; st.pitched_tris == 4 (slopes into cm.pitched[0]); st.balconies == 5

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

## Testing

```
blood check . && BLOOD_NO_VERDICT_CACHE=1 blood test .
```

57 tests in `tests/facade_tests.blood` (v0.3.1):

- style table: metrics/palette sanity, pairwise distinctness, flag policy,
  name/id mapping, 17 tint slots, `style_table.tsv` agreement;
- wall fit/UV: fixture table (7 sizes × 6 styles), invariants (whole
  bays/floors, tiny/odd/tall/degenerate clamps), storefront/upper UV bands,
  endpoints and monotonicity; wall-face UV spans per face and bounds;
- textures: sizes + memory accounting, determinism and variant sensitivity,
  `hashes.tsv` for all 24 style×variant sets (7 components each: wall,
  wall_lights, storefront, storefront_lights, roof, roof_pitched, gable),
  committed PNG fixtures (file SHA-256 + `png.decode` RGBA vs `hashes.tsv`),
  `probes.tsv` pixel probes;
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
- geometry: `mesh_cases.tsv` (tri/vertex counts, bounds, slot usage,
  balconies/units/dormers) for 10 cases, full mesh validity (finite buffers,
  unit normals, winding/normal agreement, no degenerate tris, index range,
  counter agreement), 25-building city totals vs `city_totals.tsv` + budget
  (46,714 tris ≤ 120,000; all 17 extras slots used; bay-window glazing/
  projection, roof-unit forms, thin quoins/downpipe, planters tested),
  determinism + seed sensitivity, flag gating (pitched vs flat, balcony
  204-tri delta, awning 6-tri delta, style overrides), yaw rotation bounds,
  pane layout vs `win_w`/`win_h`, PNG helper round-trip, tiny/degenerate specs.

Fixture provenance: everything under `tests/fixtures/` is produced by running
`blood run --release facade.main` (see `tests/fixtures/NOTES.md` for the file
list, SHA-256 digests, memory and lit-window tables). `lit_stats.tsv` /
`storefront_stats.tsv` / `mesh_cases.tsv` / `city_totals.tsv` record actual
generated values; tests regenerate and compare.

Measured fixture numbers (v0.3.0): 25-building test city **46,714 tris**
(walls 400, flat roofs 32, pitched 36, extras 46,246; scratch dusk layout
49,011 with ground; below the 120k ceiling). Wall lighting aggregate over 16
variants per style (256 cells): lit fractions brick 32.8%, render 39.1%,
glass 44.9%, grid 40.6%, warehouse 19.9%, civic 30.1%; runs 2–3 for glass and
grid (no full-width 4-bay rows), occasional 4 for masonry/warehouse; cool
pixel share 28.5–32.2% (per-column 19.9–38.5%); dim cool 9–27 cells/style;
blind 1/4, 1/2, 3/4 classes all present; clipped (R ≥ 250) fraction 0.0000
(max R 226–232). Texture memory 5.75 MiB/style, 34.5 MiB for six styles at
one variant each (<= 48 MB). Scratch render verdicts: bays now read as
projecting glazed oriels (6.5–7/10), brick realism 6/10 (stylized, noisy at
close range), storefront fascia coherent single-bg band (5–5.5/10, dark glass
still flat at day), extras 5–6/10; dusk city lit-window variety 7–8/10,
emissive softness 6–6.5/10, dusk realism 6/10 — see KI-16.

Known limits and accepted issues are tracked in `docs/known-issues.md`.
