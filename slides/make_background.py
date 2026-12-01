"""Paint the deck's one background picture: a night match, panned at speed.

Everything is drawn procedurally (no photo licence needed): floodlit stands and a striped pitch,
then a strong horizontal motion blur and a muted olive / charcoal / stone grade.

Run from the repo root:  .venv/bin/python slides/make_background.py
Writes slides/assets/bg_cover.jpg (title and closing slides, darker on the left) and bg_dim.jpg (content slides).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import convolve1d, gaussian_filter

OUT = Path(__file__).resolve().parent / "assets"
W, H = 3200, 1800
rng = np.random.default_rng(7)

CHAR = np.array([28, 29, 25]) / 255
OLIVE = np.array([92, 98, 52]) / 255
OLIVE_LIGHT = np.array([128, 134, 78]) / 255
STONE = np.array([184, 174, 150]) / 255
IVORY = np.array([242, 235, 221]) / 255


def blur_x(img: np.ndarray, length: int) -> np.ndarray:
    """Horizontal motion blur: average over a `length`-pixel window, like a fast camera pan."""
    k = np.ones(length) / length
    return convolve1d(img, k, axis=1, mode="nearest")


yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
img = np.zeros((H, W, 3))

# --- stands: charcoal with a scattered crowd (warm specks), darker towards the top
horizon = 0.50
stands = yy < horizon
img[:] = CHAR
crowd = rng.random((H, W))
speck = (crowd > 0.93) & stands
img[speck] = img[speck] * 0.4 + STONE * 0.6 * rng.uniform(0.3, 1.0, (speck.sum(), 1))
tier_bands = (np.sin(yy * 60) > 0.75) & stands & (yy > 0.12)          # concrete tiers
img[tier_bands] = img[tier_bands] * 0.75 + STONE * 0.12

# --- floodlights: soft ivory glows along the stand roof
glow = np.zeros((H, W))
for cx in np.linspace(0.06, 0.94, 7):
    glow += np.exp(-(((xx - cx) * 14) ** 2 + ((yy - 0.09) * 30) ** 2))
img += glow[..., None] * IVORY * 0.55
for cx in rng.uniform(0.02, 0.98, 40):                                      # small lamps that streak
    cy = rng.uniform(0.15, 0.42)
    img += (np.exp(-(((xx - cx) * 260) ** 2 + ((yy - cy) * 260) ** 2)) * 6)[..., None] * IVORY * 0.35

# --- pitch: olive with mowing stripes that widen towards the camera
pitch = ~stands
depth = np.clip((yy - horizon) / (1 - horizon), 0, 1)
stripes = np.sin((xx - 0.5) / (0.25 + depth) * 18 * np.pi) > 0
base = np.where(stripes[..., None], OLIVE_LIGHT, OLIVE)
shade = (0.55 + 0.45 * depth)[..., None]
img[pitch] = (base * shade)[pitch]
# light falling on the pitch from the floodlights
img[pitch] += (np.exp(-((yy - horizon) * 5) ** 2) * 0.10)[pitch][:, None] * IVORY

canvas = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
d = ImageDraw.Draw(canvas)
# pitch lines: touchline and the halfway line in perspective
d.line([(0, int(H * 0.53)), (W, int(H * 0.53))], fill=(220, 214, 196), width=6)
d.line([(int(W * 0.47), int(H * 0.53)), (int(W * 0.40), H)], fill=(205, 200, 182), width=10)
d.ellipse([int(W * 0.24), int(H * 0.62), int(W * 0.62), int(H * 0.86)], outline=(200, 195, 178), width=8)
img = np.asarray(canvas) / 255

# the whole scene streaks sideways
img = blur_x(img, 420)



# --- grade: pull towards the muted palette, soften, add film grain and a vignette
lum = img @ np.array([0.30, 0.59, 0.11])
img = img * 0.65 + lum[..., None] * np.array([1.02, 1.0, 0.86]) * 0.35      # desaturate, warm
img = gaussian_filter(img, sigma=(2.5, 2.5, 0))
vig = 1 - 0.55 * (((xx - 0.55) * 1.2) ** 2 + ((yy - 0.55) * 1.5) ** 2)
img *= np.clip(vig, 0.25, 1)[..., None]
img += rng.normal(0, 0.018, (H, W, 1))
img = np.clip(img, 0, 1)

OUT.mkdir(exist_ok=True)

# content slides: the same picture, pushed far back so text and charts sit on top of it
dim = img * 0.28 + CHAR * 0.72 * 0.85
Image.fromarray((np.clip(dim, 0, 1) * 255).astype(np.uint8)).save(OUT / "bg_dim.jpg", quality=88)
# title and closing slides: the full picture, darkened on the left where the headline sits
left = np.clip(1.15 - xx / 0.62, 0, 1)[..., None] ** 1.4
cover = img * (1 - 0.88 * left) + CHAR * 0.88 * left * 0.6
Image.fromarray((np.clip(cover, 0, 1) * 255).astype(np.uint8)).save(OUT / "bg_cover.jpg", quality=88)
print("wrote", OUT)
