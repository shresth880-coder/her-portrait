
import os
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps

# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_PATH = os.path.join(BASE_DIR, "her.jpg")
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")
OUT_JS = os.path.join(BASE_DIR, "portrait-data.js")

os.makedirs(SCRATCH_DIR, exist_ok=True)

if not os.path.exists(IMG_PATH):
    raise FileNotFoundError("her.jpg project folder mein nahi mili.")

# --------------------------------------------------
# CANVAS
# --------------------------------------------------

W, H = 1024, 576
COLS, ROWS = 220, 92

CW = W / COLS
CH = H / ROWS

R_HAIR = 1
R_FACE = 2
R_EYE_L = 3
R_EYE_R = 4
R_BINDI = 5
R_HAND = 6
R_BODY = 7

RAMP = " .,:;-~=+*!?#%@08&$"

# --------------------------------------------------
# LOAD FIRST CLOSE-UP PHOTO
# --------------------------------------------------

source = Image.open(IMG_PATH).convert("RGB")

# Preserve original proportions; no stretching.
# First photo is landscape, close to the canvas ratio.
img = ImageOps.contain(
    source,
    (W, H),
    method=Image.Resampling.LANCZOS
)

# Center image on a black canvas
canvas = Image.new("RGB", (W, H), (0, 0, 0))
x_offset = (W - img.width) // 2
y_offset = (H - img.height) // 2
canvas.paste(img, (x_offset, y_offset))
img = canvas

# Improve face details and contrast
gray = ImageOps.grayscale(img)
gray = ImageOps.autocontrast(gray, cutoff=1)
gray = ImageEnhance.Contrast(gray).enhance(1.12)
gray = ImageEnhance.Sharpness(gray).enhance(1.25)

smooth = gray.filter(ImageFilter.GaussianBlur(radius=0.8))

raw = np.asarray(gray, dtype=float)
soft = np.asarray(smooth, dtype=float)

# --------------------------------------------------
# PREVIEW
# --------------------------------------------------

preview = Image.new("RGB", (1280, 720), (0, 0, 0))
draw = ImageDraw.Draw(preview)

try:
    font = ImageFont.truetype("consola.ttf", 9)
except Exception:
    font = ImageFont.load_default()

sx = 1280 / COLS
sy = 720 / ROWS

cells = []

# --------------------------------------------------
# GENERATE ASCII CELLS
# --------------------------------------------------

for r in range(ROWS):
    y0 = int(r * CH)
    y1 = max(y0 + 1, int((r + 1) * CH))

    for c in range(COLS):
        x0 = int(c * CW)
        x1 = max(x0 + 1, int((c + 1) * CW))

        raw_v = raw[y0:y1, x0:x1].mean()
        soft_v = soft[y0:y1, x0:x1].mean()

        # Balanced detail and smoothness
        value = 0.58 * soft_v + 0.42 * raw_v

        # Keep shadow details while retaining bright highlights
        value = max(0, (value - 3) * 1.18)
        value = min(255, value)

        if value < 9:
            continue

        # Use one stable region to avoid inaccurate
        # hand-drawn face and eye masks.
        region = R_FACE

        # ASCII density
        normalized = value / 255.0
        idx = int(
            (normalized ** 0.82) * (len(RAMP) - 1)
        )
        idx = max(1, min(len(RAMP) - 1, idx))

        lum = int(48 + value * 0.80)
        lum = max(0, min(255, lum))

        # Cell format expected by wallpaper.js
        cells.append([
            c,              # column
            r,              # row
            idx,            # character index
            lum,             # luminance
            region,          # region
            0,               # hair weight
            0,               # hair strand
            0,               # hair zone
            0,               # eye u / edge
            0                # eye v
        ])

        draw.text(
            (c * sx, r * sy),
            RAMP[idx],
            fill=(lum, lum, lum),
            font=font
        )

# --------------------------------------------------
# SAVE PREVIEW
# --------------------------------------------------

preview_path = os.path.join(
    SCRATCH_DIR,
    "ascii_preview_tuned.png"
)

preview.save(preview_path)

# --------------------------------------------------
# PORTRAIT DATA
# --------------------------------------------------

payload = {
    "cols": COLS,
    "rows": ROWS,
    "srcW": W,
    "srcH": H,
    "ramp": RAMP,

    "faceCenter": [0.50, 0.40],

    # Eye animation disabled because automatic
    # coordinates are not reliable for this photo.
    "eyes": {
        "left": {
            "cx": 0.39,
            "cy": 0.36,
            "rx": 0.04,
            "ry": 0.025
        },
        "right": {
            "cx": 0.60,
            "cy": 0.36,
            "rx": 0.04,
            "ry": 0.025
        }
    },

    "cells": cells
}

# --------------------------------------------------
# EXPORT JS
# --------------------------------------------------

with open(OUT_JS, "w", encoding="utf-8") as f:
    f.write("// Generated ASCII portrait data\n")
    f.write("window.PORTRAIT_DATA = ")
    json.dump(payload, f, separators=(",", ":"))
    f.write(";\n")

print("\nPortrait generated successfully!")
print("Total ASCII cells:", len(cells))
print("JavaScript output:", OUT_JS)
print("Preview:", preview_path)
