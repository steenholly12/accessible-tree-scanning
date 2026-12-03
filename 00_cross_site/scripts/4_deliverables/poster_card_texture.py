"""Light-card background in the style of the hero tree (poster v1.12, 2026-12-01).

The hero tree is lime drone points at the crown fading to cream backpack points at the trunk, glowing over dark
green; depth comes from point density. A card gets the same: a lime-to-cream vertical gradient, a soft darker-green
vignette at the edges (dimension), and a faint stipple of tree-coloured points (detail), denser at the top (lime)
and the bottom (cream) like the tree. Deterministic (seeded by size), so reruns give identical files.

    from poster_card_texture import card_texture
    png = card_texture(width_in, height_in, out_dir)          # -> path of a PNG to place behind the card
"""
from pathlib import Path

import numpy as np
from PIL import Image

LIME_TOP = np.array([0xD6, 0xE8, 0xC4], float)      # lightened hero-tree lime (B9DC9C)
CREAM_BOTTOM = np.array([0xF0, 0xE9, 0xD3], float)  # hero-tree cream (F1E9CF)
EDGE = np.array([0x80, 0xA2, 0x6C], float)          # darker sage the edges fall toward
DOT_LIME = np.array([0x76, 0xAA, 0x58], float)
DOT_CREAM = np.array([0xC9, 0xB8, 0x8C], float)
DPI = 150


def card_texture(w_in, h_in, out_dir, vignette=0.5, stipple=1.0, name=None):
    w, h = max(8, int(round(w_in * DPI))), max(8, int(round(h_in * DPI)))
    out = Path(out_dir) / (name or f"card_{w}x{h}_{int(vignette * 100)}_{int(stipple * 100)}.png")
    if out.exists():
        return out
    rng = np.random.default_rng(w * 100003 + h)
    t = np.linspace(0, 1, h)[:, None, None]
    img = LIME_TOP * (1 - t) + CREAM_BOTTOM * t
    img = np.broadcast_to(img, (h, w, 3)).copy()
    # vignette: elliptical distance from centre, eased, toward the darker sage
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
    v = (np.clip((d - 0.35) / 0.65, 0, 1) ** 1.6 * vignette)[..., None]
    img = img * (1 - v) + EDGE * v
    # stipple: point-cloud specks, lime weighted to the top, cream to the bottom
    n = int(w * h * 0.010 * stipple)
    ys = rng.random(n) * h; xs = rng.random(n) * w
    top = rng.random(n) > (ys / h)                       # lime more likely near the top
    a = rng.uniform(0.15, 0.40, n)
    for col, sel in ((DOT_LIME, top), (DOT_CREAM, ~top)):
        yi, xi, ai = ys[sel].astype(int), xs[sel].astype(int), a[sel][:, None]
        for dy, dx in ((0, 0), (0, 1), (1, 0)):          # 2-3 px specks
            yj, xj = np.clip(yi + dy, 0, h - 1), np.clip(xi + dx, 0, w - 1)
            img[yj, xj] = img[yj, xj] * (1 - ai) + col * ai
    # foliage clumps (like the tree's point clusters), kept toward the edges so the centre stays clean for content
    m = min(w, h)
    n_clumps = int(max(4, (w * h) / (m * m) * 10 * stipple))
    for _ in range(n_clumps):
        while True:
            cx, cy = rng.random() * w, rng.random() * h
            dd = np.sqrt(((cx - w / 2) / (w / 2)) ** 2 + ((cy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
            if dd > 0.55:
                break
        sig = m * rng.uniform(0.03, 0.08)
        k = int(sig * sig * 0.35)
        px = np.clip(rng.normal(cx, sig * 1.4, k), 0, w - 1).astype(int)
        py = np.clip(rng.normal(cy, sig, k), 0, h - 1).astype(int)
        col = DOT_LIME if (cy / h) < rng.uniform(0.3, 0.7) else DOT_CREAM
        aa = rng.uniform(0.18, 0.45, k)[:, None]
        for dy, dx in ((0, 0), (0, 1), (1, 0), (1, 1)):
            yj, xj = np.clip(py + dy, 0, h - 1), np.clip(px + dx, 0, w - 1)
            img[yj, xj] = img[yj, xj] * (1 - aa) + col * aa
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out, optimize=True)
    return out


if __name__ == "__main__":
    import sys
    p = card_texture(9.17, 7.0, Path(sys.argv[1]) if len(sys.argv) > 1 else Path("."))
    print(p)
