# facade

Use when a 3D city/map view needs procedural building facades — six building
styles with fitted window grids, storefront strips, roof materials, room-based
lit-window emissive tiles, and batched geometry extras (cornice, parapet,
balconies, entrance steps/canopy, roof units, pitched roofs) — without any
model files or textures shipped with the app.

Status: **v0.2.0** (Blood 0.0.19). Pure library: no services (`grep -n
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
| brick | 3.6 | 3.0 | 1.05 | 0 | — | quoins, sills, lintels, balconies, pitched, dormers, 2 steps |
| render | 3.4 | 3.0 | 1.05 | 0.90 | — | sills, balconies, 2 steps, canopy |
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

`EXTRA_SLOTS = 16`; out-of-range slots wrap modulo 16. Extras are tint-only
meshes (`MeshBuf`, UV `[0,0]`) batched per slot; draw with a white 1×1 albedo
and `extra_tint(slot)` as the tint multiplier.

| Slot | Constant | Hex (sRGB) | Used for |
| --- | --- | --- | --- |
| 0 | `SLOT_TRIM` | `#b4ada0` | parapet + cap, cornice bands/dentils, plinth, bulkhead, canopy slab, steps, sills/lintels (brick), sills/jambs (civic is cream), eave fascia, roof vent caps, dormer body |
| 1 | `SLOT_METAL` | `#3e434a` | balcony railings/posts, AC boxes, louver stack + slats, vent pipes, gutters/downspouts, downspout, floor bands + mullion fins (glass), structural columns + dock canopy (warehouse) |
| 2 | `SLOT_TERRACOTTA` | `#94482f` | ridge caps + chimney caps on brick pitched roofs |
| 3 | `SLOT_SLATE` | `#434a54` | ridge caps (warehouse), secondary roof boxes |
| 4 | `SLOT_AWNING` | `#8a2a22` | storefront awning (grid) |
| 5 | `SLOT_CREAM` | `#d6cbb4` | civic pilasters, sills, base course, steps, canopy columns, entablature, pediment, parapet balustrade blocks |
| 6 | `SLOT_BRICK_DARK` | `#7c4536` | brick quoins, gable ends, chimney stacks |
| 7 | `SLOT_WOOD` | `#5c4630` | balcony door panels |
| 8 | `SLOT_GLASS_DARK` | `#1a2026` | dormer window insets |
| 9 | `SLOT_COPPER` | `#3f6b5e` | glass + civic entrance canopy / fascia |
| 10 | `SLOT_STONE_MID` | `#8f8672` | render window sills |
| 11 | `SLOT_SAFETY_YELLOW` | `#c9a227` | warehouse dock bollards |
| 12 | `SLOT_SIGN_WARM` | `#f1d9a8` | storefront sign band + hanging sign |
| 13 | `SLOT_PLANT_GREEN` | `#4e6b3a` | window-box planters + foliage |
| 14 | `SLOT_BAY_FRAME` | `#5b5145` | 3D bay-window frames/caps (brick/render) |
| 15 | `SLOT_SHUTTER_BLUE` | `#3c5568` | open shutters on selected brick/render windows |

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
  Brick 48 courses × 20 bricks (21.33/51.2 px), running bond, ~3 px mortar,
  per-brick tone/bevel/grain, odd bricks, stone lintel+keystone or soldier
  course, 6-over-6 sash, alternate-size quoins, single downpipe; render
  shutters, dressed lintel, 1-over-1/casement sash, quoins, downpipe; glass
  variant-tinted panes with reflections/spandrel/transom/blinds/curtains;
  grid 256 px precast panels with bevels/pores/tie holes/2x2 muntins; warehouse
  16 px corrugation/seams/bolts/rust; civic ashlar, pilasters, entablature,
  keystone, stone muntins, quoins. `wear` (`WEAR_CLEAN`/`WEAR_WEATHERED`)
  scales rain/soot/efflorescence/bottom-row grime.
- `facade_wall_lights(style, variant) -> TexRgba` — 512² emissive tile aligned
  to the glass panes of the wall albedo. Lit windows are grouped into
  horizontal room runs per floor row, upper rows are sparser, brightness is
  drawn from dim/normal/hot tiers with blinds at 1/4, 1/2, 3/4 cover
  (gradient slats), curtains/sheer, furniture/ceiling/plant silhouettes, radial
  lamp glow, ceiling-light line and rare TV-flicker tint; warm/pale/cool mix
  with a dim cool tier; clipping is controlled (fixtures 0.74–1.47% of lit
  pixels R ≥ 250, documented threshold 5%). Helpers: `glass_panes(style) -> Panes`
  (glass sub-pane rectangles in cell coordinates), `window_probe(style) ->
  (u64, u64)` (pixel offset sampled by `cell_lit`), `lit_base(kind)`,
  `lit_colour(kind, level)`, `cell_lit(lights, style, col, row)`,
  `cell_level(lights, style, col, row)`.
- `facade_storefront_texture(style, variant) -> TexRgba` — 256×128 albedo
  strip, 4 bays × 1 ground floor: clean sign fascia with flat motif blocks
  (logo square + 1–2 word bars, palette per style), doors (brick panel door,
  render teal panel door, grid glass door, warehouse roller shutters + slatted
  personnel door + strip window, glass lobby door + sidelights, civic portal
  with columns/fanlight/double doors), display windows with shelves and
  product blocks, plinth/stone base. Component helper: `draw_storefront_bay(mut
  t, style, bay, seed)`.
- `facade_storefront_lights(style, variant) -> TexRgba` — 256×128 emissive
  strip (moderate glow: shop-window panes with silhouette, door/fanlight,
  sign motif glow, warehouse wall lamps); no channel reaches 250 (max 245), so
  storefront glow stays below the bloom threshold while wall lights supply the
  halos. Component helper: `draw_storefront_lights_bay(mut t, style, bay,
  seed)`.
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
- `facade_texture_set(style, variant)` -> weathered `TexSet`;
  `facade_texture_set_wear(style, variant, wear)` -> `{ style, variant, wear,
  wall, wall_lights, storefront, storefront_lights, roof, roof_pitched, sizes }`.
  `pick_variant_wear(style, seed)` -> `(variant, wear)` picks per building.
- Memory: `texture_bytes_per_style() = 6,029,312` B (5.75 MiB; 1024² wall 4 MiB +
  512² lights 1 MiB + two 256×128 strips + two 256² roofs); all 6 styles at one
  variant = `texture_bytes_all_styles() = 36,175,872` B (34.5 MiB, inside the
  48 MB ceiling); all 4 variants × 6 styles = 138 MiB (upload only needed
  variants); `texset_bytes(ts)` sums an actual set's buffers.
- PNG helpers: `to_png(t) -> Vec<u8>` (deterministic via `png.encode`),
  `wall_png`, `wall_lights_png`, `storefront_png`, `storefront_lights_png`,
  `roof_png(variant)`, `roof_pitched_png(style, variant)`.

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
BuildingStats { wall_tris, roof_tris, pitched_tris, extra_tris, total_tris,
                bays, floors, balconies, roof_units, dormers }
CityMesh { upper: Vec<MeshBuf>, front: Vec<MeshBuf>, roofs: Vec<MeshBuf>,
           pitched: Vec<MeshBuf>, extras: Vec<MeshBuf>,
           n_buildings, wall_tris, roof_tris, pitched_tris, extra_tris }
```

- `building_spec(x, z, w, d, h, style, variant, seed) -> BuildingSpec` —
  `yaw = 0`, pitched/balconies/awning requested true (the style spec gates
  them).
- `city_mesh_new() -> CityMesh` — allocates 6 meshes per per-style group
  (`upper`, `front`, `roofs`, `pitched`) and `EXTRA_SLOTS` extras meshes.
  Consumer batching: draw `upper[s]` with `TexSet.wall` of style `s`, `front[s]`
  with `TexSet.storefront`, `roofs[s]` with `TexSet.roof`, `pitched[s]` with
  `TexSet.roof_pitched` (tinted by `StyleSpec.roof_tone`), and `extras[k]`
  tint-only with `extra_tint(k)`. `city_mesh_tris(cm)` totals all counters.
- `add_building(mut cm, spec) -> BuildingStats` — adds four wall faces
  (upper + storefront quads, each face fitted to its own length/height so
  front w and side d get separate bay counts), flat roof quad or pitched
  gabled roof (shingle/slate slopes into `pitched[style]` with meter-scaled
  UVs, gables/ridge cap into extras), and style-gated extras:
  - pavement plinth, rain gutter + two downspouts (all styles);
  - brick: toothed corner quoins (2 blocks per corner per floor), per-window
    sills + lintels, chimney stacks, dormers with dark windows, eave fascia;
  - render: per-window sills (stone-mid) + stone jamb strips, entrance
    canopy, parapet + cap band, roof units;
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
  - all flat-roof styles: stair bulkhead, 2–3 AC boxes, louver stack with 3
    slat stripes, 1–2 vent pipes with caps, secondary slate box;
  - residential: balconies on the +Z front face (slab, framed balcony door
    with wood panel, 2 posts, top + mid rails, 4 balusters, 2 side rails =
    13 boxes = 156 tris each) placed deterministically per upper floor.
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
- Wall base patterns are periodic over 1024 px in both axes; tile edges are
  near-seamless (hi-res overlays fade before edges; wrap probe allows edge <= internal + 24); and the
  storefront/roof tiles are designed to wrap.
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
  an occupancy simulation. Clipped fraction (R ≥ 250) stays ≤ 0.5% of lit
  pixels in the fixtures; the documented threshold is 5%.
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
// st.total_tris == 1548; st.pitched_tris == 4 (slopes into cm.pitched[0]); st.balconies == 5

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
`pitched[style]` + `TexSet.roof_pitched` (tint `roof_tone`); `extras[k]` on a
white 1×1 texture tinted with `extra_tint(k)`. Wall/lights tiles upload as
wrapped sRGB textures; emissive maps multiply by the renderer's window
emissive strength (bloom threshold ~0.85 luma: hot windows reach it, dim/normal
tiers stay below).

## Testing

```
blood check . && BLOOD_NO_VERDICT_CACHE=1 blood test .
```

46 tests in `tests/facade_tests.blood` (v0.2.0):

- style table: metrics/palette sanity, pairwise distinctness, flag policy,
  name/id mapping, 16 tint slots, `style_table.tsv` agreement;
- wall fit/UV: fixture table (7 sizes × 6 styles), invariants (whole
  bays/floors, tiny/odd/tall/degenerate clamps), storefront/upper UV bands,
  endpoints and monotonicity; wall-face UV spans per face and bounds;
- textures: sizes + memory accounting, determinism and variant sensitivity,
  `hashes.tsv` for all 24 style×variant sets (6 components each), committed
  PNG fixtures (file SHA-256 + `png.decode` RGBA vs `hashes.tsv`),
  `probes.tsv` pixel probes;
- albedo details: 1024 brick bond/mortar/tone/bevel/stone-lintel vs soldier
  course/6-over-6 muntins/quoins/downpipe, glass gradient/spandrel/mullion
  shadow/interior hints/per-cell variation, render shutters/lintel/meeting-rail,
  civic pilaster/keystone/sill/ashlar joints, grid joints/bevel/spandrel,
  warehouse ribs 16 px/seams/fasteners/rust/roller slats/hazard strip/lamp,
  storefront clean sign blocks, style distinctness, 4-variant palettes,
  clean/weathered wear, deep-detail presence probes, tile wrap edge probe;
- roof tiles: shingle course shadow, half-tab stagger, per-tab tone, slate/
  tar/gravel differences, seams, periodic noise;
- lit windows: aggregate density ranges per style, room-run contiguity, upper
  rows sparser than lower, dim/hot spread, warm palette, `clip_frac ≤ 0.05`
  and clipped > 0, fresh-tile clipping probe (≤ 5%, warm-dominant), emission
  confined to glass panes, `cell_lit`/`cell_level` agreement, partial masks
  present; storefront emissive stats (no clipping, warm, max channel ≤ 245,
  recomputed totals);
- geometry: `mesh_cases.tsv` (tri/vertex counts, bounds, slot usage,
  balconies/units/dormers) for 10 cases, full mesh validity (finite buffers,
  unit normals, winding/normal agreement, no degenerate tris, index range,
  counter agreement), 25-building city totals vs `city_totals.tsv` + budget
  (29,330 tris ≤ 120,000; all 16 extras slots used; bay windows/signs/props tested), determinism + seed
  sensitivity, flag gating (pitched vs flat, balcony 156-tri delta, awning
  6-tri delta, style overrides), yaw rotation bounds, pane layout vs
  `win_w`/`win_h`, PNG helper round-trip, tiny/degenerate specs.

Fixture provenance: everything under `tests/fixtures/` is produced by running
`blood run --release facade.main` (see `tests/fixtures/NOTES.md` for the file
list, SHA-256 digests, memory and lit-window tables). `lit_stats.tsv` /
`storefront_stats.tsv` / `mesh_cases.tsv` / `city_totals.tsv` record actual
generated values; tests regenerate and compare.

Measured fixture numbers (v0.2.0): 25-building test city **29,330 tris**
(walls 400, flat roofs 32, pitched 36, extras 28,862; scratch dusk layout
34,895 with ground; below 80–120k ceiling). Wall lighting aggregate over 16
variants per style (256 cells): lit fractions brick 33.2%, render 39.5%,
glass 48.4%, grid 44.5%, warehouse 19.9%, civic 30.5%; runs 2–4 with no
singletons; cool pixel share 27.1–29.0% (per-column 17.4–37.5%); dim cool
12–23 cells/style; blind 1/4, 1/2, 3/4 classes all present; clipped (R ≥ 250)
fraction 0.74–1.47% (<5%). Texture memory 5.75 MiB/style, 34.5 MiB for six
styles at one variant each (<= 48 MB). Scratch render verdicts: closeups
remain stylized low-to-moderate (flat shading, repeated modules, diorama
context); dusk city grouping strong (7.5/10), warm/cool good (7/10),
interiors limited (4–5/10), facade variety strong (8/10) — see KI-16.

Known limits and accepted issues are tracked in `docs/known-issues.md`.
