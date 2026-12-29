#!/usr/bin/env python3
"""Bake the facade v0.8.0 scanned CC0 substrate + roof tiles (dev-only).

Sources are pinned in ``scripts/material_sources.json`` (five CC0 1.0 sets
chosen by Wave 13 spike 0M; licences re-read 2026-12-28).  This script:

  1. Locates each 1K JPG locally (``--cache`` or the 0M spike cache) or
     downloads it, verifying the pinned sha256 every time.
  2. Rasterises each map to a seamless 512 x 512 tile (2 x 2 tiled source ->
     Lanczos -> centre crop, so the filter wraps across the seam).
  3. Calibrates albedo to a target mean luma / saturation per role, converts
     the OpenGL normal map to the library's +v-down convention (green
     inverted, XY scaled, renormalised, alpha = displacement height
     p1..p99), and derives ORM: R = height-cavity AO, G = source roughness,
     B = 0 (dielectric), A = 255.
  4. Writes ``tests/fixtures/substrate/<set>_{albedo,normal,orm}.png``,
     ``manifest.tsv`` (file bytes + sha256) and ``SOURCES.md``.

The library itself stays pure (no file I/O): the generator entry decodes the
committed fixture PNGs with ``png.decode`` and calls
``facade.facade_texture_set_wear_sub``.

Usage:
  python3 scripts/gen_substrate_tiles.py
  python3 scripts/gen_substrate_tiles.py --sheet out.png   # contact sheet
"""
import argparse
import hashlib
import json
import os
import urllib.request

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT_DIR = os.path.join(REPO, "tests", "fixtures", "substrate")
TILE_N = 512
SRC_N = 1024

# role -> (mean luma 0..1, mean saturation, normal XY scale)
CALIB = {
    "brick":    (0.420, 0.340, 1.20),
    "stone":    (0.660, 0.180, 1.10),
    "plaster":  (0.720, 0.100, 1.50),
    "shingle":  (0.700, 0.100, 1.20),
    "membrane": (0.620, 0.060, 1.20),
}
# fixture file prefix per role
PREFIX = {
    "brick": "wall_brick", "stone": "wall_stone", "plaster": "wall_plaster",
    "shingle": "roof_slate", "membrane": "roof_bitumen",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 16), b""):
            h.update(b)
    return h.hexdigest()


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def fetch(url, dest, expected_sha):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest) and sha256(dest) == expected_sha:
        return
    if os.path.exists(dest):
        os.remove(dest)
    req = urllib.request.Request(url, headers={"User-Agent": "facade-substrate-gen/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        f.write(r.read())
    got = sha256(dest)
    if got != expected_sha:
        os.remove(dest)
        raise RuntimeError(f"sha256 mismatch for {url}: got {got}, want {expected_sha}")


def locate(role, key, rec, cache_dirs):
    f = rec["files"][key]
    cands = [f.get("local"), f.get("member"), f.get("url", "").split("/")[-1]]
    for d in cache_dirs:
        for nm in cands:
            if not nm:
                continue
            cand = os.path.join(d, nm)
            if os.path.exists(cand) and sha256(cand) == f["sha256"]:
                return cand
    dest = os.path.join(cache_dirs[0], f.get("local") or f.get("member") or f["url"].split("/")[-1])
    if f.get("member"):
        import zipfile
        zpath = dest + ".zip"
        if not os.path.exists(zpath):
            req = urllib.request.Request(f["url"], headers={"User-Agent": "facade-substrate-gen/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r, open(zpath, "wb") as fh:
                fh.write(r.read())
        with zipfile.ZipFile(zpath) as zf:
            with zf.open(f["member"]) as r, open(dest, "wb") as fh:
                fh.write(r.read())
        if sha256(dest) != f["sha256"]:
            os.remove(dest)
            raise RuntimeError(f"sha256 mismatch for {f['member']}")
        return dest
    fetch(f["url"], dest, f["sha256"])
    return dest


def load_rgb(p, heal_rows=0, heal_shift=0):
    img = Image.open(p).convert("RGB")
    if heal_rows > 0:
        # roof_slates_03's top 70 px are a bright capping/trim strip (one
        # source tile edge only): replace with field rows shifted a whole
        # number of 35 px slate courses so the tile has no trim ribbon.
        ar = np.asarray(img).copy()
        ar[:heal_rows] = ar[heal_shift:heal_shift + heal_rows]
        img = Image.fromarray(ar)
    im2 = Image.new("RGB", (SRC_N * 2, SRC_N * 2))
    for ty in range(2):
        for tx in range(2):
            im2.paste(img, (tx * SRC_N, ty * SRC_N))
    big = im2.resize((2 * TILE_N, 2 * TILE_N), Image.LANCZOS)
    return np.asarray(big.crop((TILE_N // 2, TILE_N // 2, TILE_N // 2 + TILE_N, TILE_N // 2 + TILE_N)), np.float32) / 255.0


def load_gray(p):
    img = Image.open(p).convert("L")
    im2 = Image.new("L", (SRC_N * 2, SRC_N * 2))
    for ty in range(2):
        for tx in range(2):
            im2.paste(img, (tx * SRC_N, ty * SRC_N))
    big = im2.resize((2 * TILE_N, 2 * TILE_N), Image.LANCZOS)
    return np.asarray(big.crop((TILE_N // 2, TILE_N // 2, TILE_N // 2 + TILE_N, TILE_N // 2 + TILE_N)), np.float32) / 255.0


def box_wrap(a, r):
    o = np.zeros_like(a)
    for d in range(-r, r + 1):
        o += np.roll(a, d, 0)
    o /= 2 * r + 1
    o2 = np.zeros_like(a)
    for d in range(-r, r + 1):
        o2 += np.roll(o, d, 1)
    return o2 / (2 * r + 1)


def luma_sat(rgb):
    l = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    mx, mn = rgb.max(2), rgb.min(2)
    return l, np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0)


def median_wrap(a, r):
    n = a.shape[0]
    buf = np.empty(n, dtype=np.float32)
    for i in range(n):
        buf[i] = np.median(np.take(a, np.arange(i - r, i + r + 1), mode="wrap"))
    return buf


def smoothstep01(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def flatten_lowfreq(rgb):
    """Remove baked lighting artifacts in the 1K Poly Haven JPGs so tiles
    wrap without bright seam ribbons: roof_slates_03 has a ~45 px bright top
    band (0.69 vs 0.44 bulk) and dark bottom rows (0.26). A robust periodic
    median row profile (window 121) is compared with each row's mean; rows
    that deviate strongly (ratio outside ~0.82..1.18, smoothstepped to full
    correction at 0.65..1.35) are scaled back to the median brightness.
    Normal course-to-course shading (<18 %) and local detail are untouched."""
    l = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    mean = float(l.mean())
    rows = l.mean(1)
    med = median_wrap(rows, 60)
    med = med * (mean / max(float(med.mean()), 1e-6))
    ratio = rows / np.maximum(med, 1e-4)
    excess = smoothstep01((np.abs(ratio - 1.0) - 0.18) / 0.17)
    gain_row = 1.0 + (ratio - 1.0) * excess
    out = rgb / gain_row[:, None, None]
    out *= mean / max(float((0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]).mean()), 1e-6)
    return np.clip(out, 0, 1).astype(np.float32)


def calib(rgb, tl, ts):
    l, s = luma_sat(rgb)
    k = float(np.clip(ts / max(float(s.mean()), 1e-4), 0.15, 3.0))
    rgb = np.clip(l[..., None] + (rgb - l[..., None]) * k, 0, 1)
    l, _ = luma_sat(rgb)
    return np.clip(rgb * (tl / max(float(l.mean()), 1e-4)), 0, 1).astype(np.float32)


def bake_set(role, rec, cache_dirs):
    paths = {k: locate(role, k, rec, cache_dirs) for k in ("diff", "nor_gl", "rough", "disp")}
    tm, tl, ts, ns = (rec["tile_m"],) + CALIB[role]
    alb = calib(flatten_lowfreq(load_rgb(paths["diff"], 70 if role == "shingle" else 0, 350)), tl, ts)
    nor = load_rgb(paths["nor_gl"])
    rough = load_gray(paths["rough"])
    disp = load_gray(paths["disp"])
    lo, hi = np.percentile(disp, 1), np.percentile(disp, 99)
    h = np.clip((disp - lo) / max(hi - lo, 1e-6), 0, 1).astype(np.float32)
    # library convention: +X=+u, +Y=+v (rows), +Z out; invert GL green
    nx = nor[..., 0] * 2 - 1
    ny = -(nor[..., 1] * 2 - 1)
    nz = np.maximum(nor[..., 2] * 2 - 1, 0.05)
    nx *= ns
    ny *= ns
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    cav = np.clip((box_wrap(h, 8) - h) / 0.22, 0, 1)
    ao = np.clip(1 - 0.70 * cav, 0.35, 1.0)
    a8 = np.stack([alb[..., 0], alb[..., 1], alb[..., 2], np.ones_like(alb[..., 0])], -1)
    a8 = (a8 * 255 + 0.5).round().clip(0, 255).astype(np.uint8)
    n8 = np.stack([(nx * 0.5 + 0.5) * 255, (ny * 0.5 + 0.5) * 255,
                   (nz * 0.5 + 0.5) * 255, h * 255], -1).round().clip(0, 255).astype(np.uint8)
    o8 = np.stack([ao * 255, rough * 255, np.zeros_like(ao), np.full_like(ao, 255)], -1).round().clip(0, 255).astype(np.uint8)
    os.makedirs(OUT_DIR, exist_ok=True)
    pref = PREFIX[role]
    res = {}
    for nm, arr in (("albedo", a8), ("normal", n8), ("orm", o8)):
        fn = f"{pref}_{nm}.png"
        path = os.path.join(OUT_DIR, fn)
        Image.fromarray(arr).save(path, optimize=False)
        b = open(path, "rb").read()
        res[nm] = {"file": fn, "bytes": len(b), "sha256": sha_bytes(b)}
    l, s = luma_sat(alb)
    res["mean_rgb"] = [round(float(alb[..., i].mean() * 255), 2) for i in range(3)]
    res["luma"] = round(float(l.mean()), 4)
    res["sat"] = round(float(s.mean()), 4)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=os.path.expanduser("~/.hermes/cache/facade-substrate-src"))
    ap.add_argument("--sheet", default="")
    args = ap.parse_args()
    manifest = json.load(open(os.path.join(HERE, "material_sources.json")))
    cache_dirs = [args.cache, os.path.expanduser("~/.hermes/cache/scratch/wave13-spike-0M/out/sources")]
    os.makedirs(args.cache, exist_ok=True)
    rows = []
    for role in ("brick", "stone", "plaster", "shingle", "membrane"):
        rec = manifest["sets"][role]
        res = bake_set(role, rec, cache_dirs)
        rows.append((role, rec, res))
        print(f"{role:9s} {rec['asset']:28s} tile_m={rec['tile_m']:.1f} luma={res['luma']:.3f} sat={res['sat']:.3f} "
              f"albedo={res['albedo']['bytes']}B sha={res['albedo']['sha256'][:12]}")
    # manifest.tsv + SOURCES.md
    lines = ["role\tasset\tsource\tlicence\ttile_m\tmap\tfile\tbytes\tsha256\n"]
    for role, rec, res in rows:
        for m in ("albedo", "normal", "orm"):
            e = res[m]
            lines.append(f"{role}\t{rec['asset']}\t{rec['source']}\t{rec['licence']}\t{rec['tile_m']:.1f}\t{m}\t{e['file']}\t{e['bytes']}\t{e['sha256']}\n")
    open(os.path.join(OUT_DIR, "manifest.tsv"), "w").writelines(lines)
    md = ["# Scanned CC0 substrate + roof tiles (`facade` v0.8.0)\n\n",
          "Generated by `scripts/gen_substrate_tiles.py` from `scripts/material_sources.json`.\n",
          "Wave 13 spike 0M selected the sets (`out/chosen_sources.json`); this is the full\n",
          "re-bake at the library's tile sizes. Licences read 2026-12-28: Poly Haven CC0 1.0\n",
          "(https://polyhaven.com/license), ambientCG CC0 1.0 (https://docs.ambientcg.com/license/).\n\n",
          "| Role | Asset | Source | Licence | Tile | File sha256 (first 12) |\n",
          "|---|---|---|---|---|---|\n"]
    for role, rec, res in rows:
        f = rec["files"]
        md.append(f"| {role} | `{rec['asset']}` | {rec['source']} | {rec['licence']} | {rec['tile_m']:.1f} m | "
                  f"diff `{f['diff']['sha256'][:12]}` nor_gl `{f['nor_gl']['sha256'][:12]}` rough `{f['rough']['sha256'][:12]}` disp `{f['disp']['sha256'][:12]}` |\n")
    md.append("\n## Bake derivation\n\n")
    md.append("- Trim heal: `roof_slates_03` top 70 px (bright capping/trim strip at one source edge)\n"
              "  replaced by field rows 350..420 (10 × 35 px slate courses, phase-matched) before tiling.\n")
    md.append("- Light flattening: robust periodic median row profile (window 121) scales rows that\n"
              "  deviate strongly (ratio outside ~0.82..1.18, full at 0.65..1.35) back to median\n"
              "  brightness — removes roof_slates_03's ~45 px bright top band (0.69 vs 0.44 bulk) and\n"
              "  dark bottom rows (0.26) so tiles wrap without a seam ribbon; normal course shading kept.\n")
    md.append("- 1K JPG map -> 2x2 tiled -> Lanczos -> centre crop 512² (seamless wrap).\n")
    md.append("- Albedo: chroma scaled to target mean saturation, gain to target mean luma "
              "(brick 0.420/0.34, stone 0.660/0.18, plaster 0.720/0.10, slate 0.700/0.10, bitumen 0.620/0.06).\n")
    md.append("- Normal: OpenGL (+Y up) green inverted to the library's +v-down rows, XY scaled per role "
              "(1.2 / 1.1 / 1.5 / 1.2 / 1.2), renormalised; alpha = displacement p1..p99 height.\n")
    md.append("- ORM: R = height-cavity AO (periodic box blur r=8 px, 1 - 0.70*clamp(cav/0.22)), "
              "G = source roughness, B = 0, A = 255 (the library overwrites A with the pane mask in "
              "`orm_texture_sub`).\n\n")
    md.append("## Output tiles\n\n| File | Bytes | sha256 |\n|---|---|---|\n")
    for role, rec, res in rows:
        for m in ("albedo", "normal", "orm"):
            e = res[m]
            md.append(f"| `{e['file']}` | {e['bytes']} | `{e['sha256']}` |\n")
    md.append("\n## Output stats\n\n| Role | mean RGB | luma | sat |\n|---|---|---|---|\n")
    for role, rec, res in rows:
        md.append(f"| {role} | {res['mean_rgb']} | {res['luma']} | {res['sat']} |\n")
    open(os.path.join(OUT_DIR, "SOURCES.md"), "w").write("".join(md))
    if args.sheet:
        tiles = []
        for role, rec, res in rows:
            a = Image.open(os.path.join(OUT_DIR, res["albedo"]["file"])).convert("RGB")
            tiles.append(a)
        sheet = Image.new("RGB", (TILE_N * 5, TILE_N))
        for i, t in enumerate(tiles):
            sheet.paste(t, (i * TILE_N, 0))
        sheet.save(args.sheet)
    print("wrote", OUT_DIR)


if __name__ == "__main__":
    main()
