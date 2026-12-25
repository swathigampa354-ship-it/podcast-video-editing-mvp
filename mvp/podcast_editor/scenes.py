"""Deterministic scene renderers: white-banner hook, A-roll panels, 5 explanatory B-roll inserts.

All visual elements are drawn from code (Pillow/NumPy) around the original 640x360 A-roll
and supplied transcript/captions. No third-party footage, branding, or reference audio is reused.
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

from .captions import CaptionRenderer, load_captions
from .fonts import FontBook
from .graphics import (
    W, H, INK, PAPER, WHITE, ORANGE, AMBER, NAVY, CARD_DARK, MUTED_LIGHT, MUTED_DARK,
    GHOST_FILL, GHOST_LIGHT, DARK_SHADOW,
    clamp01, progress, ease_out_cubic, ease_out_quint, ease_in_out, ease_out_back,
    tracked_width, draw_tracked, draw_pill, paste_rounded, make_paper_bg, make_dark_bg,
    draw_progress_bar, draw_footer, draw_pip, pip_crop_for_time,
    make_wipe_coords, apply_diagonal_wipe,
)
from .plan import scene_for_frame


class SceneRenderer:
    def __init__(self, job_dir: Path, config: dict, plan: dict):
        self.job_dir = Path(job_dir)
        self.config = config
        self.plan = plan
        self.W = int(config["width"])
        self.H = int(config["height"])
        self.fps = int(config["fps"])
        self.nframes = int(config["frame_count"])
        assert (self.W, self.H) == (W, H), "Renderer is authored for 720x1280"
        self.font_dir = self.job_dir / "fonts"
        self.fonts = FontBook(self.font_dir)
        cap_cfg = dict(config["captions"])
        cap_cfg["fps"] = self.fps
        captions = load_captions(
            self.job_dir / plan["source"]["transcript"],
            self.job_dir / plan["source"]["captions_srt"],
        )
        self.captions = CaptionRenderer(
            captions, self.fonts.path("inter"), cap_cfg, self.nframes / self.fps
        )
        self.paper_bg = make_paper_bg(self.W, self.H, int(config.get("paper_seed", 7)))
        self.dark_bg = make_dark_bg(self.W, self.H, int(config.get("dark_seed", 19)))
        self.wipe_coords = make_wipe_coords(self.W, self.H)
        self.wipe_cuts = [
            int(tr["frame"]) for tr in plan.get("transitions", [])
            if "wipe" in tr.get("type", "")
        ]
        self.footer_font = self.fonts.get("mono", 12, weight=600)
        self.audience_cards = self._build_audience_cards()
        self.grain_enabled = bool(config.get("grain_enabled", True))
        if self.grain_enabled:
            grng = np.random.default_rng(int(config.get("grain_anim_seed", 909)))
            self.grain_tiles = [
                grng.integers(-4, 5, size=(self.H, self.W, 1), dtype=np.int8)
                for _ in range(6)
            ]

    # ---------- reusable components ----------

    def _font(self, key: str, size: int, weight: int | None = None):
        return self.fonts.get(key, size, weight=weight)

    def _bg(self, dark: bool) -> Image.Image:
        return (self.dark_bg if dark else self.paper_bg).copy()

    def _tag(self, im: Image.Image, num: int, right_label: str, dark: bool = False):
        pill_font = self._font("mono", 15, weight=800)
        draw_pill(im, (40, 44), f"EXPLANATORY INSERT {num:02d} / 05", pill_font,
                  ORANGE, INK, pad_x=15, pad_y=7, tracking=0.7)
        d = ImageDraw.Draw(im)
        draw_tracked(d, (680, 55), right_label, self._font("mono", 13, weight=600),
                     MUTED_DARK if dark else MUTED_LIGHT, tracking=0.9, anchor="rt")

    def _chapter_rail(self, im: Image.Image, active: int, y: int, dark: bool = False):
        d = ImageDraw.Draw(im)
        xs = [120, 360, 600]
        labels = ["THE WAIT", "THE EARLY BET", "THE BUILD"]
        nums = ["01", "02", "03"]
        line_col = (88, 94, 108) if dark else (196, 188, 176)
        pending_fill = NAVY if dark else PAPER
        d.line((xs[0], y, xs[-1], y), fill=line_col, width=2)
        for i, x in enumerate(xs):
            step = i + 1
            if step < active:
                r = 12
                d.ellipse((x - r, y - r, x + r, y + r), fill=PAPER if dark else INK,
                          outline=ORANGE if dark else INK, width=2)
                num_col = NAVY if dark else PAPER
                lab_col = (218, 216, 212) if dark else (110, 104, 96)
            elif step == active:
                r = 15
                d.ellipse((x - r - 5, y - r - 5, x + r + 5, y + r + 5), outline=AMBER, width=2)
                d.ellipse((x - r, y - r, x + r, y + r), fill=ORANGE, outline=INK, width=3)
                num_col = INK
                lab_col = ORANGE
            else:
                r = 11
                d.ellipse((x - r, y - r, x + r, y + r), fill=pending_fill, outline=line_col, width=2)
                num_col = MUTED_DARK if dark else MUTED_LIGHT
                lab_col = MUTED_DARK if dark else MUTED_LIGHT
            d.text((x, y), nums[i], font=self._font("mono", 11, weight=800), fill=num_col, anchor="mm")
            d.text((x, y + 24), labels[i], font=self._font("cond", 23), fill=lab_col, anchor="mt")

    def _source_panel(self, im: Image.Image, src: Image.Image, t: float, y: int = 350):
        """Native 640x360 A-roll panel inside a white editorial frame (no upscaling)."""
        d = ImageDraw.Draw(im)
        shadow = (36, y + 10, 704, y + 388)
        frame = (26, y, 694, y + 378)
        d.rounded_rectangle(shadow, radius=20, fill=INK)
        d.rounded_rectangle(frame, radius=20, fill=WHITE, outline=INK, width=3)
        paste_rounded(im, src, (40, y + 14), (640, 360), radius=12, border=INK, border_width=2)
        draw_pill(im, (54, y + 28), "ORIGINAL A-ROLL", self._font("mono", 13, weight=800),
                  ORANGE, INK, pad_x=11, pad_y=6, tracking=0.5)
        draw_pill(im, (666, y + 28), f"RAW.MP4 · {t:05.2f}s", self._font("mono", 13, weight=600),
                  INK, WHITE, pad_x=11, pad_y=6, anchor="rt")

    def _build_audience_cards(self) -> dict:
        spec = {
            "people": ("PEOPLE,", "01"),
            "businesses": ("BUSINESSES,", "02"),
            "developers": ("DEVELOPERS,", "03"),
            "governments": ("GOVERNMENTS,", "04"),
        }
        out = {}
        for kind, (word, num) in spec.items():
            out[kind] = {
                "normal": self._make_audience_card(kind, word, num, False),
                "active": self._make_audience_card(kind, word, num, True),
            }
        return out

    def _make_audience_card(self, kind: str, word: str, num: str, active: bool) -> Image.Image:
        cw, ch = 310, 210
        card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(card)
        border = ORANGE if active else INK
        d.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=18, fill=WHITE + (255,),
                            outline=border, width=4 if active else 3)
        draw_tracked(d, (24, 20), num, self._font("mono", 15, weight=800), ORANGE, tracking=0.8)
        draw_tracked(d, (286, 22), "AUDIENCE", self._font("mono", 11, weight=600), MUTED_LIGHT,
                     tracking=0.6, anchor="rt")
        # Original vector icons (no third-party graphics)
        if kind == "people":
            d.rounded_rectangle((38, 100, 74, 132), radius=11, fill=INK)
            d.ellipse((47, 80, 67, 100), fill=INK)
            d.rounded_rectangle((116, 100, 152, 132), radius=11, fill=INK)
            d.ellipse((125, 80, 145, 100), fill=INK)
            d.rounded_rectangle((72, 90, 118, 134), radius=14, fill=ORANGE)
            d.ellipse((79, 68, 111, 100), fill=ORANGE)
        elif kind == "businesses":
            d.rectangle((54, 56, 104, 132), fill=INK)
            for wx in (64, 84):
                for wy in (68, 86, 104):
                    d.rectangle((wx, wy, wx + 9, wy + 9), fill=PAPER)
            d.rectangle((100, 80, 148, 132), fill=ORANGE)
            d.rectangle((100, 80, 148, 132), outline=INK, width=3)
            for wx in (110, 128):
                for wy in (92, 110):
                    d.rectangle((wx, wy, wx + 8, wy + 8), fill=PAPER)
            d.line((44, 134, 160, 134), fill=INK, width=4)
        elif kind == "developers":
            d.rounded_rectangle((44, 58, 156, 132), radius=12, fill=INK)
            for i, col in enumerate((ORANGE, AMBER, PAPER)):
                cx = 58 + i * 14
                d.ellipse((cx - 4, 68, cx + 4, 76), fill=col)
            d.text((100, 105), "</>", font=self._font("mono", 42, weight=800), fill=ORANGE, anchor="mm")
            d.line((70, 122, 112, 122), fill=(110, 118, 132), width=3)
        elif kind == "governments":
            d.polygon([(100, 52), (46, 84), (154, 84)], fill=ORANGE)
            d.polygon([(100, 52), (46, 84), (154, 84)], outline=INK, width=3)
            for cx in (62, 86, 110, 134):
                d.rectangle((cx, 88, cx + 12, 128), fill=INK)
                d.rectangle((cx - 3, 85, cx + 15, 90), fill=INK)
            d.rectangle((44, 128, 156, 135), fill=INK)
            d.rectangle((36, 136, 164, 142), fill=INK)
        d.text((24, 150), word, font=self._font("cond", 48), fill=INK, anchor="lt")
        d.rounded_rectangle((266, 176, 286, 181), radius=2, fill=ORANGE)
        return card

    def _draw_ghost_card(self, im: Image.Image, box, num: str = ""):
        x0, y0, x1, y1 = box
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(box, radius=16, fill=GHOST_FILL, outline=GHOST_LIGHT, width=2)
        if num:
            draw_tracked(d, (x0 + 20, y0 + 18), num, self._font("mono", 13, weight=700),
                         GHOST_LIGHT, tracking=0.7)
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2 + 8
        d.ellipse((cx - 20, cy - 20, cx + 20, cy + 20), outline=GHOST_LIGHT, width=2)
        d.line((cx - 9, cy, cx + 9, cy), fill=GHOST_LIGHT, width=2)
        d.line((cx, cy - 9, cx, cy + 9), fill=GHOST_LIGHT, width=2)

    def _arrow_head(self, d: ImageDraw.ImageDraw, tip, angle: float, size: float, fill, outline=INK):
        a = math.atan2(angle[1], angle[0])
        p1 = (tip[0] - size * math.cos(a - 0.42), tip[1] - size * math.sin(a - 0.42))
        p2 = (tip[0] - size * 0.45 * math.cos(a), tip[1] - size * 0.45 * math.sin(a))
        p3 = (tip[0] - size * math.cos(a + 0.42), tip[1] - size * math.sin(a + 0.42))
        d.polygon([tip, p1, p2, p3], fill=fill)
        d.line([tip, p1, p2, p3, tip], fill=outline, width=2)

    def _polyline_progress(self, d: ImageDraw.ImageDraw, pts, p: float, fill=ORANGE, width: int = 7):
        if p <= 0:
            return
        segs = []
        total = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            segs.append((a, b, length))
            total += length
        target = total * clamp01(p)
        drawn = [pts[0]]
        tip_angle = (1.0, 0.0)
        for a, b, length in segs:
            if target >= length:
                drawn.append(b)
                target -= length
                tip_angle = (b[0] - a[0], b[1] - a[1])
            else:
                q = target / length if length else 0.0
                pt = (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
                drawn.append(pt)
                tip_angle = (b[0] - a[0], b[1] - a[1])
                break
        if len(drawn) >= 2:
            d.line(drawn, fill=INK, width=width + 5, joint="curve")
            d.line(drawn, fill=fill, width=width, joint="curve")
            if p >= 0.12:
                self._arrow_head(d, drawn[-1], tip_angle, 17, fill)

    # ---------- Scene 0: white-banner hook ----------

    def _scene_hook(self, t: float, local: float, src: Image.Image) -> Image.Image:
        im = self._bg(False)
        d = ImageDraw.Draw(im)
        # White banner with hard editorial shadow and orange spine
        d.rounded_rectangle((46, 46, 694, 346), radius=8, fill=INK)
        d.rounded_rectangle((36, 36, 684, 336), radius=8, fill=WHITE, outline=INK, width=3)
        d.rounded_rectangle((36, 36, 80, 336), radius=8, fill=ORANGE)
        d.rectangle((58, 39, 82, 333), fill=ORANGE)
        d.rounded_rectangle((36, 36, 684, 336), radius=8, outline=INK, width=3)
        draw_pill(im, (94, 56), "THE GLOBAL QUESTION", self._font("mono", 15, weight=800),
                  INK, WHITE, pad_x=14, pad_y=7, tracking=0.9)
        draw_tracked(d, (664, 66), "20-SECOND EDITORIAL", self._font("mono", 13, weight=600),
                     MUTED_LIGHT, tracking=0.8, anchor="rt")
        big = self._font("black", 80)
        slide = int(round(10 * (1 - ease_out_cubic(progress(local, 0, 0.35)))))
        d.text((96, 100 + slide), "STARTUPS SPEND", font=big, fill=INK, anchor="lt")
        y2 = 164 + slide
        d.text((96, y2), "YEARS", font=big, fill=ORANGE, anchor="lt")
        d.text((96 + big.getlength("YEARS "), y2), "BEFORE", font=big, fill=INK, anchor="lt")
        y3 = 228 + slide
        d.text((96, y3), "GOING", font=big, fill=INK, anchor="lt")
        d.text((96 + big.getlength("GOING "), y3), "GLOBAL", font=big, fill=ORANGE, anchor="lt")
        draw_tracked(d, (96, 302), "ORIGINAL DIALOGUE  ·  SOURCE-DRIVEN EDIT  ·  9:16",
                     self._font("mono", 12, weight=600), MUTED_LIGHT, tracking=0.8)
        # Wide two-shot A-roll at native 640x360
        self._source_panel(im, src, t, y=350)
        self._chapter_rail(im, active=1, y=772)
        qslide = int(round(12 * (1 - ease_out_cubic(progress(local, 0.05, 0.45)))))
        d.rounded_rectangle((332, 842 + qslide // 2, 388, 848 + qslide // 2), radius=3, fill=ORANGE)
        serif = self._font("serif_i", 52)
        d.text((360, 870 + qslide), "Why do startups wait", font=serif, fill=INK, anchor="mt")
        d.text((360, 928 + qslide), "so long to go global?", font=serif, fill=INK, anchor="mt")
        return im

    # ---------- Scenes 3 and 5: A-roll interview beats ----------

    def _scene_aroll_for_us(self, t: float, local: float, src: Image.Image) -> Image.Image:
        im = self._bg(False)
        d = ImageDraw.Draw(im)
        draw_pill(im, (40, 44), "BACK TO THE INTERVIEW", self._font("mono", 15, weight=800),
                  INK, WHITE, pad_x=15, pad_y=7, tracking=0.8)
        draw_tracked(d, (680, 56), "02 / THE EARLY BET", self._font("mono", 13, weight=600),
                     MUTED_LIGHT, tracking=0.9, anchor="rt")
        yoff = int(round(16 * (1 - ease_out_cubic(progress(local, 0, 0.24)))))
        d.text((40, 112 + yoff), "“I think for us,”", font=self._font("serif_i", 84), fill=INK, anchor="lt")
        d.rounded_rectangle((44, 208, 44 + int(300 * progress(local, 0.04, 0.32)), 216), radius=4, fill=ORANGE)
        self._source_panel(im, src, t, y=350)
        self._chapter_rail(im, active=2, y=786)
        self._next_card(im, "WHAT THEY REALIZED EARLY", local)
        return im

    def _scene_aroll_invested(self, t: float, local: float, src: Image.Image) -> Image.Image:
        im = self._bg(False)
        d = ImageDraw.Draw(im)
        draw_pill(im, (40, 44), "BACK TO THE INTERVIEW", self._font("mono", 15, weight=800),
                  INK, WHITE, pad_x=15, pad_y=7, tracking=0.8)
        draw_tracked(d, (680, 56), "02 / THE EARLY BET", self._font("mono", 13, weight=600),
                     MUTED_LIGHT, tracking=0.9, anchor="rt")
        yoff = int(round(14 * (1 - ease_out_cubic(progress(local, 0, 0.24)))))
        serif = self._font("serif_i", 74)
        d.text((40, 96 + yoff), "“So we invested”", font=serif, fill=INK, anchor="lt")
        d.text((40, 164 + yoff), "a lot in that.”", font=serif, fill=INK, anchor="lt")
        d.rounded_rectangle((44, 244, 44 + int(340 * progress(local, 0.02, 0.30)), 252), radius=4, fill=ORANGE)
        self._source_panel(im, src, t, y=350)
        self._chapter_rail(im, active=2, y=786)
        self._next_card(im, "TAKING THE PRODUCT TO MARKET", local)
        return im

    def _next_card(self, im: Image.Image, text: str, local: float):
        d = ImageDraw.Draw(im)
        off = int(round(12 * (1 - ease_out_cubic(progress(local, 0, 0.22)))))
        y0, y1 = 876 + off, 996 + off
        d.rounded_rectangle((50, y0 + 10, 690, y1 + 10), radius=16, fill=INK)
        d.rounded_rectangle((40, y0, 680, y1), radius=16, fill=WHITE, outline=INK, width=3)
        d.rounded_rectangle((40, y0, 70, y1), radius=16, fill=ORANGE)
        d.rectangle((54, y0 + 2, 70, y1 - 2), fill=ORANGE)
        d.rounded_rectangle((40, y0, 680, y1), radius=16, outline=INK, width=3)
        draw_tracked(d, (88, y0 + 22), "UP NEXT", self._font("mono", 14, weight=800), ORANGE, tracking=1.0)
        d.text((88, y0 + 50), text, font=self._font("cond", 44), fill=INK, anchor="lt")
        ax = 616 + int(round(10 * math.sin(local * 7.0)))
        d.line((556, y0 + 66, ax, y0 + 66), fill=ORANGE, width=7)
        self._arrow_head(d, (ax + 10, y0 + 66), (1, 0), 15, ORANGE)

    # ---------- B-roll 1: many years before going global ----------

    def _scene_years(self, t: float, local: float, src: Image.Image) -> Image.Image:
        im = self._bg(True)
        d = ImageDraw.Draw(im)
        self._tag(im, 1, "WAIT / YEARS", True)
        draw_pip(im, src, pip_crop_for_time(t), (596, 198), 82, t, dark=True)
        draw_tracked(d, (40, 92), "MANY", self._font("cond", 38), ORANGE, tracking=2.0)
        d.text((40, 126), "YEARS", font=self._font("black", 146), fill=WHITE, anchor="lt")
        d.rounded_rectangle((44, 244, 44 + int(346 * ease_out_cubic(progress(local, 0, 0.45))), 252),
                            radius=4, fill=ORANGE)
        d.text((40, 264), "BEFORE GOING", font=self._font("cond", 56), fill=WHITE, anchor="lt")
        d.text((40, 320), "GLOBAL", font=self._font("cond", 56), fill=ORANGE, anchor="lt")
        # timeline card
        d.rounded_rectangle((50, 448, 690, 954), radius=22, fill=DARK_SHADOW)
        d.rounded_rectangle((40, 438, 680, 944), radius=22, fill=WHITE, outline=INK, width=3)
        draw_tracked(d, (72, 466), "WAITING TO GO GLOBAL", self._font("mono", 14, weight=800), INK, tracking=0.8)
        draw_tracked(d, (648, 467), "YEAR 1  →  5+", self._font("mono", 13, weight=600),
                     MUTED_LIGHT, tracking=0.7, anchor="rt")
        d.line((72, 500, 648, 500), fill=(210, 203, 191), width=2)
        p = clamp01(progress(t, 2.267, 4.900 - 2.267))
        x0, x1, ry = 107, 427, 542
        d.rounded_rectangle((x0, ry - 3, x1, ry + 3), radius=3, fill=(224, 217, 205))
        d.rounded_rectangle((x0, ry - 4, int(x0 + (x1 - x0) * p), ry + 4), radius=4, fill=ORANGE)
        dot_x = x0 + (x1 - x0) * p
        d.ellipse((dot_x - 10, ry - 10, dot_x + 10, ry + 10), fill=ORANGE, outline=INK, width=3)
        # five rising year bars
        baseline, max_h = 886, 282
        heights = [140, 175, 212, 248, 282]
        bar_xs = [76, 156, 236, 316, 396]
        bar_w = 62
        active_bar = min(4, int(p * 5))
        for i, (bx, bh) in enumerate(zip(bar_xs, heights)):
            d.rounded_rectangle((bx, baseline - bh, bx + bar_w, baseline), radius=10,
                                fill=(240, 234, 223), outline=(212, 205, 193), width=2)
            q = ease_out_back(progress(p * 5, i + 0.15, 0.95))
            if q > 0.01:
                h = min(bh, bh * q)
                col = ORANGE if i == active_bar else INK
                d.rounded_rectangle((bx, baseline - h, bx + bar_w, baseline), radius=10, fill=col)
            label = f"YR {i + 1}" if i < 4 else "YR 5+"
            d.text((bx + bar_w / 2, 902), label, font=self._font("mono", 12, weight=700),
                   fill=INK, anchor="mt")
        d.line((70, baseline + 1, 462, baseline + 1), fill=INK, width=3)
        # globe on the right
        gcx, gcy, gr = 562, 718, 72
        draw_tracked(d, (gcx, 592), "INTERNATIONAL", self._font("mono", 12, weight=800), INK,
                     tracking=0.7, anchor="mt")
        d.ellipse((gcx - gr, gcy - gr, gcx + gr, gcy + gr), fill=(238, 232, 221), outline=INK, width=4)
        d.ellipse((gcx - 26, gcy - gr, gcx + 26, gcy + gr), outline=INK, width=3)
        d.ellipse((gcx - gr, gcy - gr * 0.45, gcx + gr, gcy + gr * 0.45), outline=INK, width=2)
        d.line((gcx - gr, gcy, gcx + gr, gcy), fill=INK, width=2)
        d.line((gcx, gcy - gr, gcx, gcy + gr), fill=INK, width=2)
        ring_p = ease_out_cubic(progress(t, 4.02, 0.55))
        if ring_p > 0.01:
            d.arc((gcx - gr - 12, gcy - gr - 12, gcx + gr + 12, gcy + gr + 12),
                  start=-90, end=-90 + 360 * ring_p, fill=ORANGE, width=5)
        draw_tracked(d, (gcx, 812), "WORLD MARKETS", self._font("mono", 11, weight=600),
                     MUTED_LIGHT, tracking=0.7, anchor="mt")
        # paper-plane arrival, synchronized with "before they go international"
        pp = ease_in_out(progress(t, 3.52, 0.78))
        if pp > 0.01:
            sx, sy = 424.0, 600.0
            ex, ey = 486.0, 650.0
            px = sx + (ex - sx) * pp
            py = sy + (ey - sy) * pp - 22.0 * math.sin(math.pi * pp)
            for k in range(6):
                q = max(0.0, pp - (k + 1) * 0.07)
                tx = sx + (ex - sx) * q
                ty = sy + (ey - sy) * q - 22.0 * math.sin(math.pi * q)
                d.ellipse((tx - 2, ty - 2, tx + 2, ty + 2), fill=ORANGE)
            angle = math.atan2(ey - sy, ex - sx)
            ca, sa = math.cos(angle), math.sin(angle)
            local_pts = [(16, 0), (-10, -8), (-4, 0), (-10, 8)]
            pts = [(px + u * ca - v * sa, py + u * sa + v * ca) for u, v in local_pts]
            d.polygon(pts, fill=ORANGE)
            d.line(pts + [pts[0]], fill=INK, width=2)
        draw_footer(im, self.footer_font, dark=True, y=1020)
        return im

    # ---------- B-roll 2: a lot of effort ----------

    def _scene_effort(self, t: float, local: float, src: Image.Image) -> Image.Image:
        im = self._bg(False)
        d = ImageDraw.Draw(im)
        self._tag(im, 2, "EFFORT / TO DO THAT", False)
        draw_pip(im, src, pip_crop_for_time(t), (596, 204), 82, t, dark=False)
        draw_tracked(d, (40, 96), "IT TAKES", self._font("cond", 42), INK, tracking=2.0)
        d.text((40, 138), "A LOT OF", font=self._font("serif_i", 74), fill=ORANGE, anchor="lt")
        d.text((40, 212), "EFFORT", font=self._font("black", 150), fill=INK, anchor="lt")
        d.rounded_rectangle((44, 342, 44 + int(405 * ease_out_cubic(progress(local, 0, 0.45))), 350),
                            radius=4, fill=ORANGE)
        # effort meter card
        d.rounded_rectangle((50, 396, 690, 946), radius=22, fill=INK)
        d.rounded_rectangle((40, 386, 680, 936), radius=22, fill=WHITE, outline=INK, width=3)
        draw_tracked(d, (72, 414), "ILLUSTRATIVE EFFORT METER", self._font("mono", 14, weight=800),
                     INK, tracking=0.8)
        draw_tracked(d, (648, 415), "LOW  →  HIGH", self._font("mono", 13, weight=600),
                     MUTED_LIGHT, tracking=0.7, anchor="rt")
        seg_n, gap = 12, 5
        seg_w = (576 - (seg_n - 1) * gap) / seg_n
        lit = ease_in_out(progress(local, 0.05, 2.22)) * seg_n
        for i in range(seg_n):
            sx = 72 + i * (seg_w + gap)
            fill = ORANGE if i < lit else (232, 226, 215)
            d.rounded_rectangle((sx, 452, sx + seg_w, 478), radius=6, fill=fill)
        # rising staircase
        baseline = 860
        bar_xs = [96, 202, 308, 414, 520]
        bar_w, heights = 84, [96, 150, 204, 258, 312]
        triggers = [4.94, 5.76, 6.48, 6.70, 7.12]
        colors = [INK, ORANGE, INK, ORANGE, INK]
        d.line((76, baseline + 2, 640, baseline + 2), fill=INK, width=3)
        arr_p = ease_in_out(progress(local, 0.0, 2.25))
        self._polyline_progress(d, [(120, 720), (330, 616), (590, 508)], arr_p, ORANGE, width=6)
        for i, (bx, bh, trig, col) in enumerate(zip(bar_xs, heights, triggers, colors)):
            d.rounded_rectangle((bx, baseline - bh, bx + bar_w, baseline), radius=12,
                                fill=(240, 235, 226), outline=(206, 199, 187), width=2)
            q = ease_out_back(progress(t, trig, 0.28), 1.2)
            if q > 0.01:
                h = min(bh, bh * q)
                d.rounded_rectangle((bx, baseline - h, bx + bar_w, baseline), radius=12, fill=col)
                if q > 0.65:
                    d.text((bx + bar_w / 2, baseline - h + 12), f"0{i + 1}",
                           font=self._font("mono", 14, weight=800),
                           fill=PAPER if col == INK else INK, anchor="mt")
        draw_tracked(d, (360, 894), "ILLUSTRATIVE RAMP  ·  NOT A MEASURED VALUE",
                     self._font("mono", 12, weight=600), MUTED_LIGHT, tracking=0.7, anchor="mt")
        draw_footer(im, self.footer_font, dark=False, y=1020)
        return im

    # ---------- B-roll 3: early-bet evidence board ----------

    def _scene_early_bet(self, t: float, local: float, src: Image.Image) -> Image.Image:
        im = self._bg(True)
        d = ImageDraw.Draw(im)
        self._tag(im, 3, "THE EARLY BET", True)
        draw_pip(im, src, pip_crop_for_time(t), (600, 196), 80, t, dark=True)
        d.text((40, 106), "EARLY ON", font=self._font("black", 118), fill=WHITE, anchor="lt")
        d.text((40, 204), "SUPER IMPORTANT", font=self._font("cond", 64), fill=ORANGE, anchor="lt")
        # paper evidence board
        d.rounded_rectangle((46, 342, 694, 950), radius=18, fill=DARK_SHADOW)
        d.rounded_rectangle((36, 332, 684, 940), radius=18, fill=WHITE, outline=INK, width=3)
        draw_tracked(d, (64, 356), "EVIDENCE BOARD / THE EARLY BET", self._font("mono", 13, weight=800),
                     INK, tracking=0.7)
        draw_tracked(d, (656, 357), "SYNTHESIS", self._font("mono", 12, weight=600),
                     MUTED_LIGHT, tracking=0.7, anchor="rt")
        d.line((64, 384, 656, 384), fill=(214, 207, 195), width=2)
        # connectors (base dotted rails + animated orange stroke)
        d.line((318, 512, 400, 512), fill=(214, 207, 195), width=3)
        cp = ease_in_out(progress(t, 9.28, 0.38))
        if cp > 0.01:
            d.line((318, 512, 318 + 82 * cp, 512), fill=ORANGE, width=5)
            if cp > 0.92:
                self._arrow_head(d, (400, 512), (1, 0), 14, ORANGE)
        d.line((529, 620, 529, 690), fill=(214, 207, 195), width=3)
        vp = ease_in_out(progress(t, 10.68, 0.34))
        if vp > 0.01:
            d.line((529, 620, 529, 620 + 70 * vp), fill=ORANGE, width=5)
            if vp > 0.92:
                self._arrow_head(d, (529, 690), (0, 1), 14, ORANGE)
        # Card A
        box_a = (64, 416, 316, 620)
        if t < 8.44:
            self._draw_ghost_card(im, box_a, "01")
        else:
            off = int(round(20 * (1 - ease_out_cubic(progress(t, 8.44, 0.24)))))
            a = (box_a[0], box_a[1] + off, box_a[2], box_a[3] + off)
            d.rounded_rectangle((a[0] + 6, a[1] + 6, a[2] + 6, a[3] + 6), radius=14, fill=(222, 215, 203))
            d.rounded_rectangle(a, radius=14, fill=WHITE, outline=ORANGE if t < 8.9 else INK, width=3)
            draw_tracked(d, (84, 436 + off), "01 / REALIZATION", self._font("mono", 12, weight=800),
                         ORANGE, tracking=0.7)
            d.text((84, 468 + off), "EARLY ON", font=self._font("cond", 58), fill=INK, anchor="lt")
            d.text((84, 542 + off), "we kind of realized...", font=self._font("serif_i", 32),
                   fill=MUTED_LIGHT, anchor="lt")
            d.ellipse((184, 410 + off, 200, 426 + off), fill=ORANGE, outline=INK, width=2)
        # Card B
        box_b = (402, 422, 656, 620)
        if t < 9.86:
            self._draw_ghost_card(im, box_b, "02")
        else:
            off = int(round(20 * (1 - ease_out_cubic(progress(t, 9.86, 0.24)))))
            b = (box_b[0], box_b[1] + off, box_b[2], box_b[3] + off)
            d.rounded_rectangle((b[0] + 6, b[1] + 6, b[2] + 6, b[3] + 6), radius=14, fill=(210, 204, 194))
            d.rounded_rectangle(b, radius=14, fill=INK, outline=AMBER if 9.86 <= t < 10.35 else INK, width=3)
            draw_tracked(d, (422, 442 + off), "02 / THAT'S GOING TO BE", self._font("mono", 11, weight=800),
                         AMBER, tracking=0.5)
            d.text((422, 468 + off), "SUPER", font=self._font("cond", 60), fill=AMBER, anchor="lt")
            d.rounded_rectangle((424, 516 + off, 424 + int(120 * progress(t, 10.22, 0.26)), 521 + off),
                                radius=2, fill=ORANGE)
            d.text((422, 534 + off), "IMPORTANT.", font=self._font("cond", 46), fill=WHITE, anchor="lt")
            d.ellipse((521, 416 + off, 537, 432 + off), fill=AMBER, outline=INK, width=2)
        # Card C payoff
        box_c = (76, 690, 620, 818)
        if t < 11.04:
            self._draw_ghost_card(im, box_c, "03")
        else:
            off = int(round(22 * (1 - ease_out_back(progress(t, 11.04, 0.26), 1.2))))
            c = (box_c[0], box_c[1] + off, box_c[2], box_c[3] + off)
            d.rounded_rectangle((c[0] + 7, c[1] + 7, c[2] + 7, c[3] + 7), radius=16, fill=(230, 222, 208))
            d.rounded_rectangle(c, radius=16, fill=ORANGE, outline=INK, width=3)
            cy = (c[1] + c[3]) / 2
            d.ellipse((98, cy - 24, 146, cy + 24), fill=INK)
            d.line(((110, cy), (119, cy + 9), (135, cy - 10)), fill=WHITE, width=5, joint="curve")
            d.text((162, cy), "INVESTED A LOT IN THAT.", font=self._font("cond", 48),
                   fill=INK, anchor="lm")
        draw_tracked(d, (360, 862), "ILLUSTRATIVE EVIDENCE BOARD  ·  BUILT FROM SPOKEN POINTS",
                     self._font("mono", 12, weight=600), MUTED_LIGHT, tracking=0.7, anchor="mt")
        draw_footer(im, self.footer_font, dark=True, y=1020)
        return im

    # ---------- B-roll 4: product -> market ----------

    def _scene_product_market(self, t: float, local: float, src: Image.Image) -> Image.Image:
        im = self._bg(False)
        d = ImageDraw.Draw(im)
        self._tag(im, 4, "PRODUCT  →  MARKET", False)
        draw_pip(im, src, pip_crop_for_time(t), (610, 184), 70, t, dark=False)
        draw_tracked(d, (40, 96), "BRING THIS", self._font("cond", 42), INK, tracking=2.0)
        d.text((40, 136), "PRODUCT", font=self._font("black", 124), fill=INK, anchor="lt")
        pf = self._font("cond", 64)
        d.text((40, 242), "TO", font=pf, fill=INK, anchor="lt")
        d.text((40 + pf.getlength("TO "), 242), "MARKET", font=pf, fill=ORANGE, anchor="lt")
        # dark system map card
        d.rounded_rectangle((50, 398, 690, 946), radius=24, fill=INK)
        d.rounded_rectangle((40, 388, 680, 936), radius=24, fill=(22, 26, 33),
                            outline=(58, 64, 78), width=2)
        draw_tracked(d, (72, 416), "ILLUSTRATIVE SYSTEM MAP", self._font("mono", 13, weight=800),
                     AMBER, tracking=0.8)
        draw_tracked(d, (648, 417), "PRODUCT  →  MARKET", self._font("mono", 12, weight=600),
                     MUTED_DARK, tracking=0.7, anchor="rt")
        d.line((72, 444, 648, 444), fill=(52, 60, 74), width=2)
        # dashed connector and moving packets
        cy = 614
        for x in range(294, 424, 16):
            d.line((x, cy, min(x + 9, 426), cy), fill=(90, 98, 116), width=3)
        conn_p = ease_in_out(progress(t, 13.68, 0.62))
        if conn_p > 0.01:
            d.line((294, cy, 294 + 128 * conn_p, cy), fill=ORANGE, width=4)
            self._arrow_head(d, (426, cy), (1, 0), 14, ORANGE)
            for k in range(3):
                q = ((t - 13.68) * 0.95 + k / 3.0) % 1.0
                px = 296 + 124 * q
                d.ellipse((px - 5, cy - 5, px + 5, cy + 5), fill=AMBER, outline=INK, width=1)
        draw_tracked(d, (360, 576), "GO-TO-MARKET", self._font("mono", 11, weight=700),
                     AMBER, tracking=0.6, anchor="mt")
        # Product node (orange)
        p_off = int(round(16 * (1 - ease_out_cubic(progress(local, 0, 0.24)))))
        d.rounded_rectangle((86, 526 + p_off, 296, 706 + p_off), radius=16, fill=(10, 12, 16))
        d.rounded_rectangle((80, 520 + p_off, 290, 700 + p_off), radius=16, fill=ORANGE, outline=INK, width=3)
        draw_tracked(d, (98, 536 + p_off), "01 / THIS", self._font("mono", 12, weight=800), INK, tracking=0.6)
        # isometric box icon
        bx, by = 185, 588 + p_off
        d.polygon([(bx, by - 32), (bx + 30, by - 16), (bx, by), (bx - 30, by - 16)],
                  fill=PAPER)
        d.polygon([(bx - 30, by - 16), (bx, by), (bx, by + 44), (bx - 30, by + 28)],
                  fill=(228, 221, 209))
        d.polygon([(bx, by), (bx + 30, by - 16), (bx + 30, by + 28), (bx, by + 44)],
                  fill=AMBER)
        for poly in (
            [(bx, by - 32), (bx + 30, by - 16), (bx, by), (bx - 30, by - 16)],
            [(bx - 30, by - 16), (bx, by), (bx, by + 44), (bx - 30, by + 28)],
            [(bx, by), (bx + 30, by - 16), (bx + 30, by + 28), (bx, by + 44)],
        ):
            d.line(poly + [poly[0]], fill=INK, width=2)
        d.text((185, 668 + p_off), "PRODUCT", font=self._font("cond", 40), fill=INK, anchor="mt")
        # Market node (paper), pops on "this product to market"
        if t < 13.50:
            d.rounded_rectangle((430, 520, 640, 700), radius=16, fill=(32, 38, 48),
                                outline=(72, 80, 96), width=2)
            draw_tracked(d, (448, 536), "02 / TO", self._font("mono", 12, weight=700),
                         MUTED_DARK, tracking=0.6)
            d.ellipse((512, 564, 558, 610), outline=(82, 90, 106), width=3)
        else:
            m_off = int(round(18 * (1 - ease_out_cubic(progress(t, 13.50, 0.24)))))
            d.rounded_rectangle((436, 526 + m_off, 646, 706 + m_off), radius=16, fill=(10, 12, 16))
            d.rounded_rectangle((430, 520 + m_off, 640, 700 + m_off), radius=16, fill=WHITE,
                                outline=ORANGE if t < 14.4 else INK, width=3)
            draw_tracked(d, (448, 536 + m_off), "02 / TO", self._font("mono", 12, weight=800),
                         ORANGE, tracking=0.6)
            tcx, tcy = 535, 590 + m_off
            d.ellipse((tcx - 28, tcy - 28, tcx + 28, tcy + 28), outline=ORANGE, width=6)
            d.ellipse((tcx - 17, tcy - 17, tcx + 17, tcy + 17), outline=INK, width=3)
            d.ellipse((tcx - 6, tcy - 6, tcx + 6, tcy + 6), fill=INK)
            d.text((535, 668 + m_off), "MARKET", font=self._font("cond", 40), fill=INK, anchor="mt")
        # quoted goal strip
        s_off = int(round(18 * (1 - ease_out_cubic(progress(t, 14.38, 0.26)))))
        d.rounded_rectangle((72, 760 + s_off, 648, 896 + s_off), radius=16, fill=PAPER)
        d.rounded_rectangle((72, 760 + s_off, 92, 896 + s_off), radius=16, fill=ORANGE)
        d.rectangle((82, 762 + s_off, 92, 894 + s_off), fill=ORANGE)
        d.text((372, 830 + s_off), "“really, what we're trying to do?”",
               font=self._font("serif_i", 44), fill=INK, anchor="mm")
        draw_footer(im, self.footer_font, dark=False, y=1020)
        return im

    # ---------- B-roll 5: audience cards -> voice agents payoff ----------

    def _payoff_phase_a(self, t: float, local: float, src: Image.Image) -> Image.Image:
        im = self._bg(False)
        d = ImageDraw.Draw(im)
        self._tag(im, 5, "WHO IT'S FOR", False)
        draw_pip(im, src, pip_crop_for_time(t), (608, 188), 70, t, dark=False)
        draw_tracked(d, (40, 100), "WHAT WE'RE TRYING TO DO", self._font("mono", 13, weight=800),
                     ORANGE, tracking=1.0)
        d.text((40, 126), "HELP", font=self._font("black", 126), fill=INK, anchor="lt")
        d.text((286, 164), "who?", font=self._font("serif_i", 82), fill=ORANGE, anchor="lt")
        # Continuous progress rail keeps motion alive during natural speech gaps
        d.rounded_rectangle((40, 296, 680, 303), radius=3, fill=(226, 219, 207))
        rp = ease_in_out(progress(t, 15.033, 19.32 - 15.033))
        d.rounded_rectangle((40, 296, 40 + int(640 * rp), 303), radius=3, fill=ORANGE)
        tick_x = 40 + int(600 * ((t * 0.24) % 1.0))
        d.rectangle((tick_x - 5, 291, tick_x + 5, 308), fill=INK)
        cards = [
            ("people", "PEOPLE,", "01", 15.52, (40, 336)),
            ("businesses", "BUSINESSES,", "02", 16.60, (370, 336)),
            ("developers", "DEVELOPERS,", "03", 17.38, (40, 566)),
            ("governments", "GOVERNMENTS,", "04", 18.34, (370, 566)),
        ]
        latest = -1
        for i, (_, _, _, trig, _) in enumerate(cards):
            if t >= trig:
                latest = i
        for i, (kind, _word, num, trig, (x, y)) in enumerate(cards):
            w, h = 310, 210
            if t < trig:
                self._draw_ghost_card(im, (x, y, x + w, y + h), num)
                continue
            age = t - trig
            scale = 0.86 + 0.14 * ease_out_back(progress(age, 0, 0.24), 1.2)
            ws, hs = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
            px = x + (w - ws) // 2
            py = y + (h - hs) // 2
            d.rounded_rectangle((px + 7, py + 7, px + ws + 7, py + hs + 7), radius=16, fill=INK)
            variant = "active" if i == latest else "normal"
            card = self.audience_cards[kind][variant]
            if ws != w or hs != h:
                card = card.resize((ws, hs), Image.BILINEAR)
            im.paste(card, (px, py), card)
        # "AND BUILD" strip
        ghost_box = (40, 826, 680, 928)
        if t < 18.66:
            d.rounded_rectangle(ghost_box, radius=18, fill=GHOST_FILL, outline=GHOST_LIGHT, width=2)
            d.text((72, 872), "AND BUILD →", font=self._font("mono", 15, weight=700),
                   fill=(166, 158, 146), anchor="lt")
        else:
            off = int(round(16 * (1 - ease_out_cubic(progress(t, 18.66, 0.22)))))
            d.rounded_rectangle((40, 826 + off, 680, 928 + off), radius=18, fill=INK)
            d.text((72, 848 + off), "AND BUILD", font=self._font("cond", 46), fill=WHITE, anchor="lt")
            bp = ease_in_out(progress(t, 18.66, 0.62))
            ax = 520 + 112 * bp
            d.line((520, 882 + off, ax, 882 + off), fill=ORANGE, width=7)
            self._arrow_head(d, (ax + 12, 882 + off), (1, 0), 15, ORANGE)
            d.rounded_rectangle((62, 910 + off, 62 + int(596 * bp), 916 + off), radius=3, fill=ORANGE)
        draw_footer(im, self.footer_font, dark=False, y=1020)
        return im

    def _payoff_phase_b(self, t: float, local: float, src: Image.Image) -> Image.Image:
        im = self._bg(True)
        d = ImageDraw.Draw(im)
        lb = t - 19.32
        # faint watermark
        d.text((704, 470), "05", font=self._font("black", 320), fill=(34, 40, 52), anchor="rt")
        self._tag(im, 5, "THE PAYOFF", True)
        draw_pip(im, src, pip_crop_for_time(t), (610, 186), 68, t, dark=True)
        off_g = int(round(16 * (1 - ease_out_cubic(progress(lb, 0, 0.25)))))
        d.text((52, 122 + off_g), "GREAT", font=self._font("serif_i", 76), fill=AMBER, anchor="lt")
        # small four-point star accent
        star_s = 11 + 3 * math.sin(t * 6.0)
        sx, sy = 252, 150 + off_g
        d.polygon([(sx, sy - star_s), (sx + 3, sy - 3), (sx + star_s, sy),
                   (sx + 3, sy + 3), (sx, sy + star_s), (sx - 3, sy + 3),
                   (sx - star_s, sy), (sx - 3, sy - 3)], fill=ORANGE)
        off_v = int(round(26 * (1 - ease_out_quint(progress(lb, 0.42, 0.26)))))
        d.text((44, 196 + off_v), "VOICE", font=self._font("black", 160), fill=WHITE, anchor="lt")
        off_a = int(round(26 * (1 - ease_out_quint(progress(lb, 0.70, 0.26)))))
        d.text((44, 326 + off_a), "AGENTS", font=self._font("black", 160), fill=ORANGE, anchor="lt")
        d.rounded_rectangle((48, 456, 48 + int(458 * progress(t, 20.02, 0.30)), 465), radius=4, fill=AMBER)
        # waveform proof card
        d.rounded_rectangle((48, 520, 688, 858), radius=22, fill=(10, 12, 16))
        d.rounded_rectangle((40, 512, 680, 850), radius=22, fill=(28, 33, 44),
                            outline=(64, 72, 88), width=2)
        dot_r = 5 + 1.5 * math.sin(t * 8.0)
        d.ellipse((76 - dot_r, 546 - dot_r, 76 + dot_r, 546 + dot_r), fill=ORANGE)
        draw_tracked(d, (92, 534), "VOICE AGENT  ·  LIVE", self._font("mono", 12, weight=800),
                     AMBER, tracking=0.8)
        draw_tracked(d, (648, 535), "SPEECH  →  ACTION", self._font("mono", 11, weight=600),
                     MUTED_DARK, tracking=0.7, anchor="rt")
        d.line((66, 564, 648, 564), fill=(52, 60, 76), width=2)
        grow = ease_out_cubic(progress(t, 19.34, 0.40))
        amp = 1.0 + 0.12 * math.exp(-((t - 20.06) / 0.13) ** 2)
        n_bars, x0, x1, cy = 46, 78.0, 642.0, 694
        step = (x1 - x0) / (n_bars - 1)
        for i in range(n_bars):
            u = i / (n_bars - 1)
            env = 0.25 + 0.75 * math.exp(-((u - 0.46) / 0.36) ** 2)
            a = 0.5 + 0.5 * math.sin(i * 0.55 - t * 7.2)
            b = 0.5 + 0.5 * math.sin(i * 0.23 + t * 3.6 + 1.1)
            c = 0.5 + 0.5 * math.sin(i * 0.91 - t * 11.0 + 2.3)
            shape = 0.18 + 0.62 * a * (0.45 + 0.55 * b) + 0.22 * c * (0.5 + 0.5 * b)
            h = max(8, int(8 + 232 * env * shape * grow * amp))
            col = (255, int(90 + 106 * u), int(31 + 76 * u))
            bx = x0 + i * step
            d.rounded_rectangle((bx - 4, cy - h / 2, bx + 4, cy + h / 2), radius=4, fill=col)
        draw_tracked(d, (66, 812), "ORIGINAL DIALOGUE  ·  SYNTHESIZED BED",
                     self._font("mono", 11, weight=600), MUTED_DARK, tracking=0.6)
        draw_tracked(d, (648, 812), "20.8 s", self._font("mono", 11, weight=600),
                     MUTED_DARK, tracking=0.6, anchor="rt")
        # audience chips
        chips = ["PEOPLE", "BUSINESSES", "DEVELOPERS", "GOVERNMENTS"]
        chip_font = self._font("cond", 21)
        for i, label in enumerate(chips):
            off = int(round(14 * (1 - ease_out_cubic(progress(t, 19.50 + i * 0.05, 0.25)))))
            cx0 = 41 + i * 162
            y0, y1 = 884 + off, 950 + off
            d.rounded_rectangle((cx0, y0, cx0 + 152, y1), radius=33, fill=(28, 33, 44),
                                outline=(64, 72, 88), width=2)
            d.ellipse((cx0 + 11, y0 + 28, cx0 + 21, y0 + 38), fill=ORANGE if i % 2 == 0 else AMBER)
            d.text((cx0 + 28, (y0 + y1) / 2), label, font=chip_font, fill=WHITE, anchor="lm")
        draw_footer(im, self.footer_font, dark=True, y=1020)
        return im

    # ---------- frame assembly ----------

    def render_frame(self, fi: int, src: Image.Image) -> Image.Image:
        t = fi / float(self.fps)
        scene = scene_for_frame(self.plan, fi)
        sid = scene["id"]
        local = t - float(scene["start"])
        if sid == "hook_white_banner":
            frame = self._scene_hook(t, local, src)
        elif sid == "aroll_for_us":
            frame = self._scene_aroll_for_us(t, local, src)
        elif sid == "aroll_invested":
            frame = self._scene_aroll_invested(t, local, src)
        elif sid == "broll_years":
            frame = self._scene_years(t, local, src)
        elif sid == "broll_effort":
            frame = self._scene_effort(t, local, src)
        elif sid == "broll_early_bet":
            frame = self._scene_early_bet(t, local, src)
        elif sid == "broll_product_market":
            frame = self._scene_product_market(t, local, src)
        elif sid == "broll_audience_payoff":
            if t < 19.32:
                frame = self._payoff_phase_a(t, local, src)
            elif t >= 19.62:
                frame = self._payoff_phase_b(t, local, src)
            else:
                a = self._payoff_phase_a(t, local, src)
                b = self._payoff_phase_b(t, local, src)
                p = ease_out_cubic(progress(t, 19.32, 0.30))
                ytop = int(round(self.H * (1.0 - p)))
                frame = b if ytop <= 0 else a
                if ytop > 0:
                    frame.paste(b.crop((0, ytop, self.W, self.H)), (0, ytop))
                    ImageDraw.Draw(frame).rectangle((0, max(0, ytop - 5), self.W, ytop), fill=ORANGE)
        else:
            raise ValueError(f"Unimplemented scene: {sid}")
        # Deterministic low-amplitude film grain (6-frame seeded cycle, +/-4 levels)
        if self.grain_enabled:
            arr = np.asarray(frame, dtype=np.int16)
            arr += self.grain_tiles[fi % len(self.grain_tiles)].astype(np.int16)
            frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        # Diagonal wipe overlay (content always present underneath, never black)
        for cut in self.wipe_cuts:
            if cut - 2 <= fi <= cut + 2:
                frame = apply_diagonal_wipe(frame, (fi - (cut - 2)) / 4.0, self.wipe_coords)
                break
        # Persistent top progress + captions always on top and unobstructed
        draw_progress_bar(frame, fi / max(1, self.nframes - 1))
        dark_caption = (
            sid in {"broll_years", "broll_early_bet"}
            or (sid == "broll_audience_payoff" and t >= 19.32)
        )
        self.captions.draw(frame, t, dark_bg=dark_caption)
        return frame
