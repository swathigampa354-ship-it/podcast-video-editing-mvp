"""Pillow/NumPy drawing helpers, textures and transitions for 720x1280 frames."""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

W, H = 720, 1280

INK = (17, 18, 20)
PAPER = (245, 239, 228)
WHITE = (252, 249, 243)
ORANGE = (255, 90, 31)
AMBER = (255, 196, 107)
NAVY = (24, 28, 36)
CARD_DARK = (30, 35, 45)
MUTED_LIGHT = (108, 102, 94)
MUTED_DARK = (166, 168, 176)
GHOST_LIGHT = (188, 180, 167)
GHOST_FILL = (238, 232, 221)
DARK_SHADOW = (10, 12, 16)


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_out_quint(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 5


def ease_in_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def ease_out_back(x: float, s: float = 1.35) -> float:
    x = max(0.0, min(1.0, x))
    x1 = x - 1.0
    return 1.0 + (s + 1.0) * x1 ** 3 + s * x1 ** 2


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x


def progress(t: float, start: float, duration: float) -> float:
    if duration <= 0:
        return 1.0 if t >= start else 0.0
    return clamp01((t - start) / duration)


def tracked_width(font, text: str, tracking: float) -> float:
    if not text:
        return 0.0
    return sum(font.getlength(c) for c in text) + tracking * (len(text) - 1)


def draw_tracked(draw: ImageDraw.ImageDraw, xy, text: str, font, fill, tracking: float = 1.2, anchor: str = "lt"):
    """Draw letter-spaced text. anchor starts with l/m/r for horizontal; vertical is ink-top."""
    total = tracked_width(font, text, tracking)
    x, y = xy
    if anchor.startswith("m"):
        x -= total / 2.0
    elif anchor.startswith("r"):
        x -= total
    cx = x
    for ch in text:
        if ch != " ":
            draw.text((cx, y), ch, font=font, fill=fill, anchor="lt")
        cx += font.getlength(ch) + tracking
    return total


def draw_pill(im, xy, text: str, font, bg, fg, pad_x: int = 16, pad_y: int = 8, radius: int | None = None,
              tracking: float = 0.0, anchor: str = "lt"):
    """Draw a rounded label pill. xy is the top-left (or top-center/right with anchor).
    Returns (x0, y0, x1, y1, w, h)."""
    bbox = font.getbbox(text, anchor="lt")
    tw = tracked_width(font, text, tracking) if tracking else font.getlength(text)
    th = bbox[3] - bbox[1]
    w = int(round(tw + 2 * pad_x))
    h = int(round(th + 2 * pad_y))
    x, y = xy
    if anchor.startswith("m"):
        x0 = int(round(x - w / 2))
    elif anchor.startswith("r"):
        x0 = int(round(x - w))
    else:
        x0 = int(round(x))
    y0 = int(round(y))
    r = radius if radius is not None else h // 2
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((x0, y0, x0 + w - 1, y0 + h - 1), radius=r, fill=bg)
    tx = x0 + pad_x + (w - 2 * pad_x - tw) / 2.0
    ty = y0 + pad_y
    if tracking:
        draw_tracked(draw, (tx, ty), text, font, fg, tracking=tracking)
    else:
        draw.text((tx, ty), text, font=font, fill=fg, anchor="lt")
    return (x0, y0, x0 + w - 1, y0 + h - 1, w, h)


_MASK_CACHE: dict[tuple, Image.Image] = {}


def _rounded_mask(w: int, h: int, radius: int) -> Image.Image:
    key = (w, h, radius)
    if key not in _MASK_CACHE:
        m = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(m)
        md.rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
        _MASK_CACHE[key] = m
    return _MASK_CACHE[key]


def paste_rounded(im: Image.Image, src: Image.Image, xy, size, radius: int, border=None, border_width: int = 0):
    x, y = xy
    w, h = size
    if src.size != (w, h):
        src = src.resize((w, h), Image.LANCZOS)
    mask = _rounded_mask(w, h, radius)
    im.paste(src, (x, y), mask)
    if border is not None and border_width > 0:
        ImageDraw.Draw(im).rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=radius, outline=border, width=border_width)


def make_paper_bg(width: int = W, height: int = H, seed: int = 7) -> Image.Image:
    rng = np.random.default_rng(seed)
    xx = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    yy = np.linspace(-1.0, 1.0, height, dtype=np.float32)[:, None]
    vign = 1.0 - 0.040 * (xx * xx + 0.55 * yy * yy)
    base = np.array(PAPER, dtype=np.float32)
    noise = rng.normal(0.0, 2.4, (height, width)).astype(np.float32)
    img = base[None, None, :] * vign[:, :, None] + noise[:, :, None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def make_dark_bg(width: int = W, height: int = H, seed: int = 19) -> Image.Image:
    rng = np.random.default_rng(seed)
    xx = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    yy = np.linspace(-1.0, 1.0, height, dtype=np.float32)[:, None]
    # Slightly lighter center, subtle vignette; kept well above black-detect threshold.
    glow = 1.0 + 0.10 * np.exp(-((xx * xx + 0.6 * yy * yy) / 0.9))
    base = np.array(NAVY, dtype=np.float32)
    noise = rng.normal(0.0, 2.2, (height, width)).astype(np.float32)
    img = base[None, None, :] * glow[:, :, None] + noise[:, :, None]
    # faint drafting grid
    ys = np.arange(height)[:, None]
    xs = np.arange(width)[None, :]
    grid = ((xs % 72 == 0) | (ys % 72 == 0)).astype(np.float32)
    img += grid[:, :, None] * 5.0
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def draw_progress_bar(im: Image.Image, p: float):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 7), fill=INK)
    w = int(round(W * clamp01(p)))
    if w > 0:
        d.rectangle((0, 0, w, 7), fill=ORANGE)


def draw_footer(im: Image.Image, font, dark: bool = False, y: int = 1020):
    d = ImageDraw.Draw(im)
    color = (150, 152, 160) if dark else MUTED_LIGHT
    draw_tracked(d, (W / 2, y), "CODE-RENDERED INSERT  ·  NOT STOCK FOOTAGE  ·  ORIGINAL SPEECH KEPT",
                 font, color, tracking=0.7, anchor="mt")


def make_orbit_dot_angle(t: float) -> float:
    return -math.pi / 2 + t * 0.9


def draw_pip(im: Image.Image, src: Image.Image, crop_box, center, radius: int, t: float,
             dark: bool = False, ring_color=ORANGE):
    """Circular picture-in-picture of the original A-roll with editorial ring and orbiting dot."""
    d = ImageDraw.Draw(im)
    cx, cy = center
    # shadow
    d.ellipse((cx - radius - 4, cy - radius + 2, cx + radius + 8, cy + radius + 14), fill=DARK_SHADOW if dark else INK)
    # outer ring and inner paper lip
    d.ellipse((cx - radius - 8, cy - radius - 8, cx + radius + 8, cy + radius + 8), fill=ring_color)
    lip = PAPER if not dark else WHITE
    d.ellipse((cx - radius - 3, cy - radius - 3, cx + radius + 3, cy + radius + 3), fill=lip)
    crop = src.crop(crop_box).resize((2 * radius, 2 * radius), Image.LANCZOS)
    mask = Image.new("L", (2 * radius, 2 * radius), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 2 * radius - 1, 2 * radius - 1), fill=255)
    im.paste(crop, (cx - radius, cy - radius), mask)
    # subtle warm vignette ring just inside the photo
    d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), outline=(255, 255, 255), width=1)
    # orbiting dot
    ang = make_orbit_dot_angle(t)
    rr = radius + 12
    dx = cx + rr * math.cos(ang)
    dy = cy + rr * math.sin(ang)
    d.ellipse((dx - 6, dy - 6, dx + 6, dy + 6), fill=AMBER, outline=INK, width=2)


def pip_crop_for_time(t: float):
    """Pick a crop that keeps the on-screen speaker/subject legible in the small circular PIP."""
    if t < 4.905:
        return (20, 48, 232, 260)       # wide two-shot: left speaker torso/head
    if 17.25 <= t < 18.28:
        return (264, 4, 584, 324)       # right close-up
    return (76, 4, 396, 324)            # left close-up


def make_wipe_coords(width: int = W, height: int = H):
    xs = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    return (xs * 0.86 + ys * 0.14).astype(np.float32)


def apply_diagonal_wipe(im: Image.Image, p: float, coords) -> Image.Image:
    """Diagonal two-tone editorial sweep; never fully covers the frame, never black."""
    if p <= 0.0 or p >= 1.0:
        return im
    p = ease_in_out(p)
    c = -0.34 + p * 1.68
    s = coords
    edge = 0.006
    orange_a = np.clip((s - (c - 0.16)) / edge, 0, 1) * np.clip(((c + 0.16) - s) / edge, 0, 1)
    ink_a = np.clip((s - (c - 0.185)) / edge, 0, 1) * np.clip(((c - 0.16) - s) / edge, 0, 1)
    cream_a = np.clip((s - (c + 0.16)) / edge, 0, 1) * np.clip(((c + 0.18) - s) / edge, 0, 1)
    arr = np.asarray(im).astype(np.float32)
    o = np.array(ORANGE, dtype=np.float32)
    k = np.array(INK, dtype=np.float32)
    w = np.array(WHITE, dtype=np.float32)
    arr = arr * (1.0 - orange_a[:, :, None]) + o[None, None, :] * orange_a[:, :, None]
    arr = arr * (1.0 - ink_a[:, :, None]) + k[None, None, :] * ink_a[:, :, None]
    arr = arr * (1.0 - cream_a[:, :, None]) + w[None, None, :] * cream_a[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
