#!/usr/bin/env python3
"""facade v0.11.0 kit + sign atlas bake (Wave 16 facade v0.11.0).

Derives the element atlases from the retained 0Q raw generations at their
native isolated (rectified, chroma-keyed, detail-transferred) resolution:

  tests/fixtures/kit/raw/*.png           9 committed raw PNGs + gen_records.json
    -> normalise (chroma key -> rectify -> detail-transfer -> normal/ORM)
    -> kit atlas  2048x2048 albedo RGBA + 2048x2048 normal RGB +
                  1024x1024 ORM RGB + 1024x1024 emissive RGB
       (6 cells: door_panel6, door_glazed, door_double, cornice_ornament,
        shutter_leaf, awning_fabric; signs leave the kit atlas)

  sign atlas v0.11.0 (Wave 16 Phase D.1, Decision 12): 15-word expansion
    -> fixed 2-column x 8-row grid of 1024x512 cells in a 2048x4096 atlas
       (aspect 2.0; slot 15 unused):
       cells 0..2  = baked BAKERY / COFFEE / BOOKS (0Q raw art, aspect-fitted
                     into the 1000x488 content box)
       cells 3..14 = BRIDGEHOUSE BANK MONROE LASALLE WACKER COLLEGE GOLDEN
                     WELLS UNIVERSITY MILLENNIUM EXCHANGE FRANKLIN, drawn by
                     the library's own `sign_word_board` pixel-font generator
                     (tests/fixtures/kit/words/<WORD>.png, 1000x488 opaque)
    -> albedo 2048x4096 RGBA (32 MiB base), emissive 1024x2048 RGB (half res,
       6 MiB raw), normal 1024x2048 RGB (half res, 6 MiB raw); every cell
       carries a 12 px keyed border (>= SIGN_CELL_INK_MARGIN_PX 8 px),
       asserted at bake time and written to sign_ink.tsv; the keyed border
       stays emissive-dark.

Cells are packed at native isolated resolution (no upscale, no regeneration)
with a deterministic skyline packer and a 4 px gutter; every cell keeps its
content w/h (aspect-locked). ORM/emissive are exactly half-resolution copies
placed at half coordinates, so one normalised UV rect addresses all maps of an
atlas.

Dev-only script (Pillow + numpy + OpenCV + scipy, network never); committed
outputs (PNG atlases, cells.tsv, atlas_manifest.tsv, JSON manifests) are the
runtime fixtures the Blood library and tests read. Run from the repo root
(after `blood run --release facade.main` wrote the word boards):

    python3 scripts/gen_kit_atlas.py
"""
import hashlib
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

KIT_DIR = os.path.join("tests", "fixtures", "kit")
RAW_DIR = os.path.join(KIT_DIR, "raw")

KIT_CELLS = ["door_panel6", "door_glazed", "door_double",
             "cornice_ornament", "shutter_leaf", "awning_fabric"]
SIGN_CELLS = ["sign_bakery", "sign_coffee", "sign_books"]
KIND = {"door_panel6": 0, "door_glazed": 1, "door_double": 2,
        "sign_bakery": 3, "sign_coffee": 4, "sign_books": 5,
        "cornice_ornament": 6, "shutter_leaf": 7, "awning_fabric": 8}
# v0.11.0 sign atlas: 15-word grid (2 cols x 8 rows of 1024x512 cells).
SIGN_GRID_W, SIGN_GRID_H = 2048, 4096
SIGN_CELL_W, SIGN_CELL_H = 1024, 512
SIGN_CONTENT_W, SIGN_CONTENT_H = 1000, 488
SIGN_WORDS_FILE = os.path.join("tests", "fixtures", "sign_words.txt")
SIGN_WORDS_DIR = os.path.join(KIT_DIR, "words")
WORD_KINDS = list(range(9, 21))  # cells 3..14 -> kinds 9..20
ROLE = {"door_panel6": "door", "door_glazed": "door", "door_double": "door",
        "sign_bakery": "sign", "sign_coffee": "sign", "sign_books": "sign",
        "cornice_ornament": "cornice_band", "shutter_leaf": "shutter",
        "awning_fabric": "awning"}
ROLE_CFG = {
    "door_panel6": {"rough": 0.70, "emissive": False, "glass": False},
    "door_glazed": {"rough": 0.72, "emissive": False, "glass": True},
    "door_double": {"rough": 0.62, "emissive": False, "glass": False},
    "sign_bakery": {"rough": 0.52, "emissive": True, "glass": False},
    "sign_coffee": {"rough": 0.50, "emissive": True, "glass": False},
    "sign_books": {"rough": 0.58, "emissive": True, "glass": False},
    "cornice_ornament": {"rough": 0.86, "emissive": False, "glass": False},
    "shutter_leaf": {"rough": 0.48, "emissive": False, "glass": False},
    "awning_fabric": {"rough": 0.88, "emissive": False, "glass": False},
}
RESID_TARGET_DN = 16.0
GLASS_RGB = np.array([34.0, 48.0, 56.0], np.float32)
GUTTER = 4
# Largest uniform fit scale for the six kit cells inside 2048^2 (a 9 % fit
# reduction from the native isolated crop; no upscale, no regeneration).
KIT_SCALE = 0.91
# v0.10.1 (KL-f): every sign cell keeps >= SIGN_CELL_INK_MARGIN_PX of keyed
# margin between its ink and the cell edge the sign quad UVs sample, so no
# consumer filter/footprint can reach a glyph or the board edge. SIGN_CELL_PAD
# is the keyed border baked into each cell (12 px: the 8 px contract plus
# filter headroom).
SIGN_CELL_INK_MARGIN_PX = 8
SIGN_CELL_PAD = 12


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def blur(x, sigma):
    if sigma < 0.3:
        return x.copy()
    return cv2.GaussianBlur(x.astype(np.float32), (0, 0), sigmaX=float(sigma),
                            sigmaY=float(sigma), borderType=cv2.BORDER_REFLECT)


def key_alpha(rgb):
    h, w, _ = rgb.shape
    b = 6
    border = np.concatenate([rgb[:b].reshape(-1, 3), rgb[-b:].reshape(-1, 3),
                             rgb[:, :b].reshape(-1, 3), rgb[:, -b:].reshape(-1, 3)])
    bg = np.median(border, 0).astype(np.float32)
    mag = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]
    bg_mag = float(np.median(np.minimum(border[:, 0], border[:, 2]) - border[:, 1]))
    lo = bg_mag * 0.30
    hi = bg_mag * 0.62
    a_mag = np.clip((hi - mag) / max(hi - lo, 1.0), 0.0, 1.0)
    d = np.max(np.abs(rgb - bg), axis=2)
    bg_like = (mag > hi * 0.85) & (d < 0.22 * 255.0)
    alpha = np.where(bg_like, 0.0, a_mag).astype(np.float32)
    alpha = np.where((mag < hi * 0.55) | (d > 0.30 * 255.0), 1.0, alpha).astype(np.float32)
    cand = (mag > hi * 0.80).astype(np.uint8)
    n, labels = cv2.connectedComponents(cand, connectivity=4)
    border_labels = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]])))
    border_labels.discard(0)
    outer = np.isin(labels, list(border_labels)) & (cand > 0)
    alpha[outer] = 0.0
    holes = (cand > 0) & (~outer) & (mag > hi * 0.85)
    a_bin = (alpha > 0.5).astype(np.uint8)
    cnts, _ = cv2.findContours(a_bin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(a_bin)
    cv2.drawContours(filled, cnts, -1, 1, thickness=cv2.FILLED)
    holes = holes & (filled > 0)
    hole_mask = np.zeros(rgb.shape[:2], np.uint8)
    nh, gl = cv2.connectedComponents(holes.astype(np.uint8), connectivity=4)
    if nh > 1:
        for k in range(1, nh):
            m = gl == k
            if m.sum() > 0.0008 * h * w:
                hole_mask[m] = 1
    out = rgb.copy()
    a = alpha[..., None]
    soft = (alpha > 0.04) & (alpha < 0.98)
    if soft.any():
        F = (rgb - (1.0 - a) * bg[None, None, :]) / np.maximum(a, 0.05)
        out = np.where(soft[..., None], np.clip(F, 0, 255), out)
    mag2 = np.minimum(out[..., 0], out[..., 2]) - out[..., 1]
    spill = np.clip((mag2 - 18.0) / 60.0, 0.0, 1.0) * (alpha > 0.2)
    g_fix = np.minimum(out[..., 0], out[..., 2]) * 0.80
    out[..., 1] = np.where(spill > 0, out[..., 1] + (g_fix - out[..., 1]) * spill, out[..., 1])
    out = np.clip(out, 0, 255)
    return alpha, bg, hole_mask.astype(bool), out


def rectify(rgb, alpha, hole_mask):
    m = (alpha > 0.5).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n <= 1:
        raise RuntimeError("no subject component")
    k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    comp = (lab == k).astype(np.uint8)
    cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnt = max(cnts, key=cv2.contourArea)
    peri = cv2.arcLength(cnt, True)
    approx = cv2.approxPolyDP(cnt, 0.02 * peri, True).reshape(-1, 2)
    quad = None
    kind = "minarea"
    if len(approx) == 4 and cv2.isContourConvex(approx.astype(np.float32)):
        x, y, w, h = cv2.boundingRect(approx)
        if cv2.contourArea(approx.astype(np.float32)) > 0.62 * w * h:
            quad = approx.astype(np.float32)
            kind = "quad"
    if quad is None:
        rect = cv2.minAreaRect(cnt)
        quad = cv2.boxPoints(rect).astype(np.float32)
    c = quad.mean(0)
    ang = np.arctan2(quad[:, 1] - c[1], quad[:, 0] - c[0])
    pts = quad[np.argsort(ang)]
    src = pts.astype(np.float32)
    w1 = np.linalg.norm(src[1] - src[0]); w2 = np.linalg.norm(src[2] - src[3])
    h1 = np.linalg.norm(src[3] - src[0]); h2 = np.linalg.norm(src[2] - src[1])
    W = max(int(round(max(w1, w2))), 16); H = max(int(round(max(h1, h2))), 16)
    dst = np.array([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]], np.float32)
    M = cv2.getPerspectiveTransform(src, dst)
    rgb_w = cv2.warpPerspective(rgb, M, (W, H), flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    a_w = cv2.warpPerspective(alpha, M, (W, H), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    h_w = cv2.warpPerspective(hole_mask.astype(np.uint8), M, (W, H), flags=cv2.INTER_NEAREST,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=0).astype(bool)
    return rgb_w, a_w, h_w, {"kind": kind, "w": W, "h": H}


def detail_transfer(rgb, alpha, hole_mask, role):
    H, W, _ = rgb.shape
    rgb_use = rgb.copy()
    if role["glass"] and hole_mask.any():
        rgb_use[hole_mask] = GLASS_RGB
        alpha = alpha.copy()
        alpha[hole_mask] = 1.0
    l = luma(rgb_use)
    subj = (alpha > 0.85) & (~hole_mask)
    er = cv2.erode(subj.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    if er.sum() < 50:
        er = subj
    r_big = max(8.0, 0.25 * min(H, W))
    illum = blur(l, r_big)
    mean_illum = float(l[er].mean())
    c_ratio = rgb_use * (mean_illum / np.maximum(illum, 1.0))[..., None]
    lc = luma(c_ratio)
    r_low = max(16.0, max(H, W) / 8.0)
    lf = blur(lc, r_low)

    def make(s):
        return lc / np.power(np.maximum(lf, 1e-3), s)

    target = float(l[er].mean())

    def residual(s):
        g = make(s)
        gs = g * (target / max(float(g[er].mean()), 1e-6))
        b = blur(gs, r_low)[er]
        return float(np.percentile(b, 95) - np.percentile(b, 5))

    r0 = residual(0.0); r1 = residual(1.0)
    s = 0.0
    if r0 > RESID_TARGET_DN:
        if r1 >= RESID_TARGET_DN:
            s = 1.0
        else:
            lo, hi = 0.0, 1.0
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                if residual(mid) > RESID_TARGET_DN:
                    lo = mid
                else:
                    hi = mid
            s = hi
    g = make(s)
    fac = g / np.maximum(lc, 1e-3)
    alb = c_ratio * fac[..., None]

    def hue_safe(a, scale):
        a = a * scale
        mx = np.max(a, axis=2, keepdims=True)
        sc = np.where(mx > 255.0, 255.0 / np.maximum(mx, 1e-3), 1.0)
        return np.clip(a * sc, 0.0, 255.0)

    target = float(l[er].mean())
    cur = float(luma(alb)[er].mean())
    alb = hue_safe(alb, target / max(cur, 1e-3))
    if role["glass"] and hole_mask.any():
        alb[hole_mask] = GLASS_RGB
    alb = np.clip(alb, 0, 255).astype(np.float32)
    la = luma(alb)
    height = la / max(float(la[er].mean()), 1.0)
    dsig = max(1.1, min(2.0, 0.0025 * max(H, W)))
    hs = blur(height, dsig)
    gx = cv2.Sobel(hs, cv2.CV_32F, 1, 0, ksize=3) / 8.0
    gy = cv2.Sobel(hs, cv2.CV_32F, 0, 1, ksize=3) / 8.0
    strength = 7.0
    nx = -gx * strength
    ny = gy * strength
    r2 = np.sqrt(nx * nx + ny * ny)
    cap = 1.5
    sc = np.where(r2 > cap, cap / np.maximum(r2, 1e-6), 1.0)
    nx, ny = nx * sc, ny * sc
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    nrm = np.stack([(nx * 0.5 + 0.5) * 255, (ny * 0.5 + 0.5) * 255, (nz * 0.5 + 0.5) * 255], -1)
    hf = np.abs(la - blur(la, 2.0))
    rf = float(hf[er].mean())
    rough = np.clip(role["rough"] + (hf - rf) / 255.0 * 0.35, 0.2, 0.97)
    if role["glass"] and hole_mask.any():
        rough[hole_mask] = 0.12
    orm = np.stack([np.full_like(la, 255.0), rough * 255.0, np.zeros_like(la)], -1)
    return alb, nrm, orm, alpha


def sign_emissive(alb):
    """Board-face gradient with edge falloff for a fascia sign.

    Face = interior minus letter/panel detail; letters = luma contrast against
    the board median. Face gradient 0.30..0.70 (p99 <= 215 DN), letters
    0.76..0.90 (brighter than the face), frame ring mid (0.30..0.50).
    """
    h, w, _ = alb.shape
    L = luma(alb) / 255.0
    inset = 0.07
    y0, y1 = int(h * inset), int(np.ceil(h * (1.0 - inset)))
    x0, x1 = int(w * inset), int(np.ceil(w * (1.0 - inset)))
    interior = np.zeros((h, w), bool)
    interior[y0:y1, x0:x1] = True
    faceval = float(np.median(L[interior]))
    diff = np.abs(L - faceval)
    letters = interior & (diff > 0.16)
    face = interior & ~letters
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) * 0.5, (h - 1) * 0.5
    r = np.sqrt(((xx - cx) / max(cx, 1.0)) ** 2 + ((yy - cy) / max(cy, 1.0)) ** 2) / np.sqrt(2.0)
    g = np.clip(1.0 - r, 0.0, 1.0) ** 1.4
    em = np.where(face, 0.30 + 0.40 * g,
                  np.where(letters, 0.76 + 0.14 * g, 0.34 + 0.16 * g))
    # edge falloff towards the frame ring (no hot border on the board)
    edge = np.clip(np.minimum.reduce([
        xx / max(w * inset, 1.0), (w - 1 - xx) / max(w * inset, 1.0),
        yy / max(h * inset, 1.0), (h - 1 - yy) / max(h * inset, 1.0)]), 0.0, 1.0)
    em = np.clip(em * (0.55 + 0.45 * edge), 0.0, 0.94)
    rgb = np.stack([em * 255.0, em * 225.0, em * 185.0], -1)
    return rgb.astype(np.uint8), face, letters, faceval


def pack(items, W, H, pad=GUTTER):
    """Deterministic skyline bottom-left packer; items [(name,w,h)]."""
    order = sorted(items, key=lambda it: (-it[2], -it[1], it[0]))
    sky = [(0, W, 0)]
    placed = {}
    for name, w0, h0 in order:
        w, h = w0 + pad, h0 + pad
        best = None
        for i, (x, sw, y) in enumerate(sky):
            if x + w > W:
                continue
            yy = y; xx = x; ok = True; j = i
            while xx < x + w:
                if j >= len(sky):
                    ok = False
                    break
                sx, sww, sy = sky[j]
                if sx > xx:
                    ok = False
                    break
                yy = max(yy, sy)
                xx = sx + sww
                j += 1
            if not ok:
                continue
            cand = (yy + h, x, yy, w, h)
            if best is None or cand < best:
                best = cand
        if best is None:
            raise RuntimeError("pack failed: " + name)
        top, x, y, w, h = best
        if top > H:
            raise RuntimeError("pack over height: " + name)
        placed[name] = (x, y, w0, h0)
        ns = []
        x2 = x + w
        for (sx, sww, sy) in sky:
            if sx + sww <= x or sx >= x2:
                ns.append((sx, sww, sy))
            else:
                if sx < x:
                    ns.append((sx, x - sx, sy))
                if sx + sww > x2:
                    ns.append((x2, sx + sww - x2, sy))
        ns.append((x, w, top))
        ns.sort()
        merged = []
        for seg in ns:
            if merged and merged[-1][2] == seg[2] and merged[-1][0] + merged[-1][1] == seg[0]:
                merged[-1] = (merged[-1][0], merged[-1][1] + seg[1], seg[2])
            else:
                merged.append(seg)
        sky = merged
    return placed


def load_elements():
    recs = {r["name"]: r for r in json.load(open(os.path.join(RAW_DIR, "gen_records.json")))}
    out = {}
    for name in KIT_CELLS + SIGN_CELLS:
        p = os.path.join(RAW_DIR, name + ".png")
        raw = open(p, "rb").read()
        sha = hashlib.sha256(raw).hexdigest()
        if sha != recs[name]["sha256"]:
            raise RuntimeError("raw sha mismatch: " + name)
        rgb = np.asarray(Image.open(p).convert("RGB"), np.float32)
        alpha, bg, hole, desp = key_alpha(rgb)
        rgb_w, a_w, h_w, rect = rectify(desp, alpha, hole)
        ys, xs = np.where(a_w > 0.5)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        rgb_w = rgb_w[y0:y1, x0:x1]
        a_w = a_w[y0:y1, x0:x1]
        h_w = h_w[y0:y1, x0:x1]
        alb, nrm, orm, a_out = detail_transfer(rgb_w, a_w, h_w, ROLE_CFG[name])
        from scipy import ndimage
        # RGB bleed under every non-opaque texel (soft chroma-key edges too) so
        # no key-magenta survives filtering/mips.
        opaque = a_out >= (250.0 / 255.0)
        if opaque.any() and not opaque.all():
            ind = ndimage.distance_transform_edt(~opaque, return_distances=False, return_indices=True)
            alb = alb[ind[0], ind[1]]
        a8 = (np.clip(a_out, 0, 1) * 255).astype(np.uint8)
        rgba = np.dstack([np.clip(alb, 0, 255).astype(np.uint8), a8])
        out[name] = {
            "albedo": rgba,
            "normal": np.clip(nrm, 0, 255).astype(np.uint8),
            "orm": np.clip(orm, 0, 255).astype(np.uint8),
            "w": rgba.shape[1], "h": rgba.shape[0],
            "source_sha256": sha,
        }
    return out


def half(img):
    return np.asarray(Image.fromarray(img).resize((img.shape[1] // 2, img.shape[0] // 2),
                                                  Image.LANCZOS))


def resize_rgba(img, w, h):
    """Premultiplied Lanczos resize (clean chroma-key edges)."""
    a = np.asarray(img, np.float32)
    al = a[..., 3:4] / 255.0
    pm = np.concatenate([a[..., :3] * al, a[..., 3:4]], -1)
    pm_im = Image.fromarray(np.clip(pm, 0, 255).astype(np.uint8), "RGBA").resize((w, h), Image.LANCZOS)
    p = np.asarray(pm_im, np.float32)
    out_a = p[..., 3:4]
    out_rgb = np.where(out_a > 1.0, p[..., :3] * 255.0 / np.maximum(out_a, 1.0), 0.0)
    out = np.concatenate([np.clip(out_rgb, 0, 255), np.clip(out_a, 0, 255)], -1)
    return out.astype(np.uint8)


def resize_rgb(img, w, h):
    return np.asarray(Image.fromarray(img).resize((w, h), Image.LANCZOS))


def bleed_low_alpha(rgba, thresh=128):
    """Replace RGB below `thresh` alpha with the nearest opaque texel colour
    (un-premultiplying tiny alphas can quantise to saturated key colours)."""
    from scipy import ndimage
    opaque = rgba[..., 3] >= thresh
    if opaque.any() and not opaque.all():
        ind = ndimage.distance_transform_edt(~opaque, return_distances=False, return_indices=True)
        rgba[..., :3] = rgba[..., :3][ind[0], ind[1]]
    return rgba


def write_png(path, arr, mode):
    Image.fromarray(arr, mode).save(path)


def pad_rgba(img, pad):
    """Keyed border: edge-replicated RGB under alpha 0 (no key colour survives
    filtering; the cell keeps a >= `pad` px transparent margin around its ink
    while the sign quad still samples the full cell)."""
    h, w = img.shape[:2]
    out = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    ys = np.clip(np.arange(-pad, h + pad), 0, h - 1)
    xs = np.clip(np.arange(-pad, w + pad), 0, w - 1)
    src = img[ys[:, None], xs[None, :]]
    out[..., :3] = src[..., :3]
    out[pad:pad + h, pad:pad + w] = img
    return out


def pad_rgb(img, pad):
    """Edge-replicated RGB border (normal / emissive copies)."""
    h, w = img.shape[:2]
    out = np.zeros((h + 2 * pad, w + 2 * pad, 3), np.uint8)
    ys = np.clip(np.arange(-pad, h + pad), 0, h - 1)
    xs = np.clip(np.arange(-pad, w + pad), 0, w - 1)
    out[...] = img[ys[:, None], xs[None, :]]
    return out


def ink_bounds(alpha):
    """Inclusive (x0, y0, x1, y1) of alpha >= 128 ink, or None."""
    ys, xs = np.where(alpha >= 128)
    if xs.size == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def blit_padded(dst, arr, x, y, w, h, pad):
    """Copy `arr` into `dst` at (x, y) replicating its edge texels `pad` px
    into the gutter so bilinear/mip filtering never samples the empty atlas."""
    hh, ww = dst.shape[:2]
    x0, y0 = max(x - pad, 0), max(y - pad, 0)
    x1, y1 = min(x + w + pad, ww), min(y + h + pad, hh)
    sx0, sy0 = x0 - (x - pad), y0 - (y - pad)
    sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)
    src = arr[max(sy0, 0):min(sy1, arr.shape[0]), max(sx0, 0):min(sx1, arr.shape[1])]
    # index arrays clamped to the cell rect (edge replication)
    iy = np.clip(np.arange(y0, y1) - y, 0, h - 1)
    ix = np.clip(np.arange(x0, x1) - x, 0, w - 1)
    dst[y0:y1, x0:x1] = arr[iy[:, None], ix[None, :]]


def fit_content(art, cw=SIGN_CONTENT_W, ch=SIGN_CONTENT_H):
    """Aspect-fit a tight RGBA art crop into the cw x ch content box, centred;
    outside the placed art the RGB edge-replicates under alpha 0 so no key
    colour survives filtering and the cell keeps a keyed border."""
    h, w = art.shape[:2]
    scale = min(cw / float(w), ch / float(h))
    nw = max(1, min(int(round(w * scale)), cw))
    nh = max(1, min(int(round(h * scale)), ch))
    res = resize_rgba(art, nw, nh)
    x0 = (cw - nw) // 2
    y0 = (ch - nh) // 2
    iy = np.clip(np.arange(ch) - y0, 0, nh - 1)
    ix = np.clip(np.arange(cw) - x0, 0, nw - 1)
    out = res[iy[:, None], ix[None, :]].copy()
    out[..., 3] = 0
    out[y0:y0 + nh, x0:x0 + nw] = res
    return out


def normal_from_cell(cell):
    """Tangent-space normal derived from the baked cell albedo luma (same
    sobel/height rule as the kit detail_transfer), at cell resolution."""
    rgb = cell[..., :3].astype(np.float32)
    alpha = cell[..., 3]
    l = luma(rgb)
    a = alpha >= 128
    if not a.any():
        a = np.ones(alpha.shape, bool)
    height = l / max(float(l[a].mean()), 1.0)
    H, W = l.shape
    dsig = max(1.1, min(2.0, 0.0025 * max(H, W)))
    hs = blur(height, dsig)
    gx = cv2.Sobel(hs, cv2.CV_32F, 1, 0, ksize=3) / 8.0
    gy = cv2.Sobel(hs, cv2.CV_32F, 0, 1, ksize=3) / 8.0
    nx = -gx * 7.0
    ny = gy * 7.0
    r2 = np.sqrt(nx * nx + ny * ny)
    sc = np.where(r2 > 1.5, 1.5 / np.maximum(r2, 1e-6), 1.0)
    nx, ny = nx * sc, ny * sc
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    return np.stack([(nx * 0.5 + 0.5) * 255, (ny * 0.5 + 0.5) * 255,
                     (nz * 0.5 + 0.5) * 255], -1).astype(np.uint8)


def renorm_rgb8(nrm):
    """Renormalise an 8-bit tangent normal map after downsampling."""
    v = nrm.astype(np.float32) / 255.0 * 2.0 - 1.0
    ln = np.sqrt((v * v).sum(-1, keepdims=True))
    v = v / np.maximum(ln, 1e-6)
    return np.clip((v * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)


def main():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    el = load_elements()
    kit_pos = pack([(n, max(8, int(round(el[n]["w"] * KIT_SCALE))),
                     max(8, int(round(el[n]["h"] * KIT_SCALE)))) for n in KIT_CELLS], 2048, 2048)

    words = [l.strip() for l in open(SIGN_WORDS_FILE) if l.strip()]
    if len(words) != 15:
        raise RuntimeError("sign_words.txt: expected 15 words, got %d" % len(words))
    if words[:3] != ["BAKERY", "COFFEE", "BOOKS"]:
        raise RuntimeError("sign_words.txt cells 0..2 must be BAKERY/COFFEE/BOOKS")
    cell_names = ["sign_bakery", "sign_coffee", "sign_books"] + [("sign_" + w.lower()) for w in words[3:]]

    kit_alb = np.zeros((2048, 2048, 4), np.uint8)
    kit_nrm = np.zeros((2048, 2048, 3), np.uint8)
    kit_orm = np.zeros((1024, 1024, 3), np.uint8)
    kit_em = np.zeros((1024, 1024, 3), np.uint8)
    sign_alb = np.zeros((SIGN_GRID_H, SIGN_GRID_W, 4), np.uint8)
    sign_em = np.zeros((SIGN_GRID_H // 2, SIGN_GRID_W // 2, 3), np.uint8)
    sign_nrm = np.zeros((SIGN_GRID_H // 2, SIGN_GRID_W // 2, 3), np.uint8)
    metrics = {}

    for name in KIT_CELLS:
        x, y, w, h = kit_pos[name]
        alb = bleed_low_alpha(resize_rgba(el[name]["albedo"], w, h))
        nrm = resize_rgb(el[name]["normal"], w, h)
        orm = resize_rgb(el[name]["orm"], w, h)
        blit_padded(kit_alb, alb, x, y, w, h, 2)
        blit_padded(kit_nrm, nrm, x, y, w, h, 2)
        oh, ow = h // 2, w // 2
        blit_padded(kit_orm, resize_rgb(orm, ow, oh), x // 2, y // 2, ow, oh, 1)
        # kit emissive is blank (signs left the kit atlas in v0.10.0)
    sign_ink = {}
    sign_meta = {}
    for i, name in enumerate(cell_names):
        col = i % 2
        row = i // 2
        x = col * SIGN_CELL_W
        y = row * SIGN_CELL_H
        if i < 3:
            content = fit_content(el[SIGN_CELLS[i]]["albedo"])
            src_sha = el[SIGN_CELLS[i]]["source_sha256"]
        else:
            p = os.path.join(SIGN_WORDS_DIR, words[i] + ".png")
            raw = open(p, "rb").read()
            src_sha = hashlib.sha256(raw).hexdigest()
            wm = np.asarray(Image.open(p).convert("RGBA"))
            if wm.shape[:2] != (SIGN_CONTENT_H, SIGN_CONTENT_W):
                raise RuntimeError("word board size mismatch: " + words[i])
            if int(wm[..., 3].min()) != 255:
                raise RuntimeError("word board not opaque: " + words[i])
            content = wm
        cell = pad_rgba(content, SIGN_CELL_PAD)
        if cell.shape[:2] != (SIGN_CELL_H, SIGN_CELL_W):
            raise RuntimeError("cell size: " + name)
        sign_alb[y:y + SIGN_CELL_H, x:x + SIGN_CELL_W] = cell
        # emissive (half res): board gradient on the cell, keyed border dark
        em_art, face, letters, faceval = sign_emissive(cell[..., :3])
        em_full = em_art.copy()
        em_full[cell[..., 3] < 128] = 0
        em_h = resize_rgb(em_full, SIGN_CELL_W // 2, SIGN_CELL_H // 2).copy()
        am = cell[..., 3].reshape(SIGN_CELL_H // 2, 2, SIGN_CELL_W // 2, 2).min(axis=(1, 3))
        em_h[am < 128] = 0
        sign_em[y // 2:(y + SIGN_CELL_H) // 2, x // 2:(x + SIGN_CELL_W) // 2] = em_h
        # normal (half res): sobel from the baked cell albedo
        nr_full = normal_from_cell(cell)
        nr_h = renorm_rgb8(resize_rgb(nr_full, SIGN_CELL_W // 2, SIGN_CELL_H // 2))
        sign_nrm[y // 2:(y + SIGN_CELL_H) // 2, x // 2:(x + SIGN_CELL_W) // 2] = nr_h
        # ink-bounds invariant: ink inside the cell with >= 8 px on every side
        b = ink_bounds(cell[..., 3])
        if b is None:
            raise RuntimeError("sign cell has no ink: " + name)
        bx0, by0, bx1, by1 = b
        w, h = SIGN_CELL_W, SIGN_CELL_H
        ml, mt, mr, mb = bx0, by0, w - 1 - bx1, h - 1 - by1
        if min(ml, mr, mt, mb) < SIGN_CELL_INK_MARGIN_PX:
            raise RuntimeError("sign cell ink margin %s: L%d R%d T%d B%d < %d"
                               % (name, ml, mr, mt, mb, SIGN_CELL_INK_MARGIN_PX))
        sign_ink[name] = {"ink_x0": bx0, "ink_y0": by0, "ink_x1": bx1, "ink_y1": by1,
                          "margin_left": ml, "margin_right": mr,
                          "margin_top": mt, "margin_bottom": mb}
        em_l = luma(em_full.astype(np.float32)) / 255.0
        metrics[name] = {
            "face_p99": float(np.percentile(em_l[face] * 255.0, 99)),
            "face_mean": float(em_l[face].mean() * 255.0),
            "letters_mean": float(em_l[letters].mean() * 255.0),
            "frame_mean": float(em_l[~(face | letters)].mean() * 255.0),
            "face_luma_median": faceval,
            "emissive_max": int(em_full.max()),
        }
        sign_meta[name] = {"cell": i, "kind": (3 + i) if i < 3 else (6 + i),
                           "word": words[i], "source_sha256": src_sha,
                           "x": x, "y": y, "w": SIGN_CELL_W, "h": SIGN_CELL_H}

    write_png(os.path.join(KIT_DIR, "kit_albedo.png"), kit_alb, "RGBA")
    write_png(os.path.join(KIT_DIR, "kit_normal.png"), kit_nrm, "RGB")
    write_png(os.path.join(KIT_DIR, "kit_orm.png"), kit_orm, "RGB")
    write_png(os.path.join(KIT_DIR, "kit_emissive.png"), kit_em, "RGB")
    write_png(os.path.join(KIT_DIR, "sign_albedo.png"), sign_alb, "RGBA")
    write_png(os.path.join(KIT_DIR, "sign_emissive.png"), sign_em, "RGB")
    write_png(os.path.join(KIT_DIR, "sign_normal.png"), sign_nrm, "RGB")

    cells = []
    for name in KIT_CELLS:
        x, y, w, h = kit_pos[name]
        cells.append({
            "kind": KIND[name], "name": name, "role": ROLE[name], "atlas": "KIT",
            "x": x, "y": y, "w": w, "h": h,
            "u0": round(x / 2048, 5), "v0": round(y / 2048, 5),
            "u1": round((x + w) / 2048, 5), "v1": round((y + h) / 2048, 5),
            "aspect": round(w / h, 6),
            "source_sha256": el[name]["source_sha256"],
        })
    for name in cell_names:
        m = sign_meta[name]
        x, y, w, h = m["x"], m["y"], m["w"], m["h"]
        cells.append({
            "kind": m["kind"], "name": name, "role": "sign", "atlas": "SIGN",
            "x": x, "y": y, "w": w, "h": h,
            "u0": round(x / SIGN_GRID_W, 5), "v0": round(y / SIGN_GRID_H, 5),
            "u1": round((x + w) / SIGN_GRID_W, 5), "v1": round((y + h) / SIGN_GRID_H, 5),
            "aspect": round(w / h, 6),
            "source_sha256": m["source_sha256"],
        })

    # cells.tsv (kind order, one row per cell)
    cells = sorted(cells, key=lambda c: c["kind"])
    lines = ["kind\tname\trole\tatlas\tx\ty\tw\th\tu0\tv0\tu1\tv1\taspect\tsource_sha256"]
    for c in cells:
        lines.append("{kind}\t{name}\t{role}\t{atlas}\t{x}\t{y}\t{w}\t{h}\t{u0:.5f}\t{v0:.5f}\t{u1:.5f}\t{v1:.5f}\t{aspect:.6f}\t{source_sha256}".format(**c))
    open(os.path.join(KIT_DIR, "cells.tsv"), "w").write("\n".join(lines) + "\n")

    # sign cell ink bounds + margins (KL-f invariant, kept for all 15 cells)
    ik = ["kind\tname\tx\ty\tw\th\tink_x0\tink_y0\tink_x1\tink_y1\tmargin_left\tmargin_right\tmargin_top\tmargin_bottom\tmargin_px"]
    for name in cell_names:
        m = sign_meta[name]
        x, y, w, h = m["x"], m["y"], m["w"], m["h"]
        b = sign_ink[name]
        ik.append("%d\t%s\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d" % (
            m["kind"], name, x, y, w, h,
            x + b["ink_x0"], y + b["ink_y0"], x + b["ink_x1"], y + b["ink_y1"],
            b["margin_left"], b["margin_right"], b["margin_top"], b["margin_bottom"],
            SIGN_CELL_INK_MARGIN_PX))
    open(os.path.join(KIT_DIR, "sign_ink.tsv"), "w").write("\n".join(ik) + "\n")

    # atlas manifest
    rows = []
    for map_name, file, w, h in [
        ("ATLAS_KIT_ALBEDO", "kit_albedo.png", 2048, 2048),
        ("ATLAS_KIT_NORMAL", "kit_normal.png", 2048, 2048),
        ("ATLAS_KIT_ORM", "kit_orm.png", 1024, 1024),
        ("ATLAS_KIT_EMISSIVE", "kit_emissive.png", 1024, 1024),
        ("ATLAS_SIGN_ALBEDO", "sign_albedo.png", SIGN_GRID_W, SIGN_GRID_H),
        ("ATLAS_SIGN_NORMAL", "sign_normal.png", SIGN_GRID_W // 2, SIGN_GRID_H // 2),
        ("ATLAS_SIGN_EMISSIVE", "sign_emissive.png", SIGN_GRID_W // 2, SIGN_GRID_H // 2),
    ]:
        b = open(os.path.join(KIT_DIR, file), "rb").read()
        rows.append((map_name, file, w, h, len(b), hashlib.sha256(b).hexdigest()))
    man = ["map\tfile\tw\th\tbytes\tsha256"]
    for r in rows:
        man.append("%s\t%s\t%d\t%d\t%d\t%s" % r)
    open(os.path.join(KIT_DIR, "atlas_manifest.tsv"), "w").write("\n".join(man) + "\n")

    manifest = {
        "kit": "wave16 facade v0.11.0 kit atlas + 15-word sign atlas",
        "generated": "2026-12-29",
        "atlas_size": {"albedo": [2048, 2048], "normal": [2048, 2048],
                       "orm": [1024, 1024], "emissive": [1024, 1024]},
        "cells": cells,
        "sign_atlas_size": {"albedo": [SIGN_GRID_W, SIGN_GRID_H],
                            "emissive": [SIGN_GRID_W // 2, SIGN_GRID_H // 2],
                            "normal": [SIGN_GRID_W // 2, SIGN_GRID_H // 2]},
        "sign_atlas_grid": {"cols": 2, "rows": 8, "cell_w": SIGN_CELL_W, "cell_h": SIGN_CELL_H,
                            "content_w": SIGN_CONTENT_W, "content_h": SIGN_CONTENT_H,
                            "cells_used": 15, "cells_total": 16},
        "sign_words": words,
        "sign_cell_ink_margin_px": SIGN_CELL_INK_MARGIN_PX,
        "sign_cell_pad_px": SIGN_CELL_PAD,
        "sign_ink": sign_ink,
        "sign_emissive_metrics": metrics,
    }
    json.dump(manifest, open(os.path.join(KIT_DIR, "kit_atlas.json"), "w"), indent=1)
    print(json.dumps({"kit": kit_pos, "sign_words": words,
                      "sign_sources": {n: sign_meta[n]["source_sha256"] for n in cell_names},
                      "metrics": {n: {"face_p99": round(metrics[n]["face_p99"], 1),
                                      "letters_mean": round(metrics[n]["letters_mean"], 1),
                                      "frame_mean": round(metrics[n]["frame_mean"], 1),
                                      "em_max": metrics[n]["emissive_max"]}
                                  for n in cell_names}}, indent=1))
    print("cells.tsv rows:", len(cells))


if __name__ == "__main__":
    main()
