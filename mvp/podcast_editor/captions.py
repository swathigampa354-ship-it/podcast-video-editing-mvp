"""Captions: transcript/SRT validation, explicit line breaks, animated word-by-word rendering."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Explicit, human-readable line breaks chosen for phone readability (1-2 lines per cue).
# Cue indices refer to the 1-based SRT cue numbers in the supplied 20-cue captions.
LINE_BREAKS = {
    1: ["I think a lot of"],
    2: ["companies that", "are startups,"],
    3: ["they spend", "many years"],
    4: ["before they go", "international"],
    5: ["because, you know,"],
    6: ["it takes", "a lot of"],
    7: ["effort to do that."],
    8: ["I think for us,"],
    9: ["we kind of", "early on"],
    10: ["realized that", "that's going to"],
    11: ["be super important."],
    12: ["So we invested a lot"],
    13: ["in that."],
    14: ["And so when we bring"],
    15: ["this product", "to market,"],
    16: ["really, what we're", "trying to"],
    17: ["do is help", "people,"],
    18: ["businesses,", "developers,"],
    19: ["and governments", "build"],
    20: ["great voice agents."],
}


def norm_token(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).lower()
    return re.sub(r"[^a-z0-9]", "", s)


def _sec(t: str) -> float:
    t = t.strip().replace(".", ",")
    h, m, rest = t.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def parse_srt(text: str) -> list[dict]:
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l.rstrip() for l in block.splitlines() if l.strip() != ""]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        a, b = lines[1].split("-->")
        cues.append({"index": int(lines[0].strip()), "start": _sec(a), "end": _sec(b), "text": " ".join(lines[2:]).strip(), "lines": lines[2:]})
    return cues


def load_captions(transcript_path: Path, srt_path: Path) -> dict:
    tr = json.loads(Path(transcript_path).read_text())
    words = []
    for seg in tr["segments"]:
        for w in seg.get("words", []):
            words.append({
                "word": w["word"].strip(),
                "start": float(w["start"]),
                "end": float(w["end"]),
                "probability": w.get("probability"),
            })
    cues = parse_srt(Path(srt_path).read_text())
    # Map words to SRT cues sequentially and verify equality.
    wi = 0
    for cue in cues:
        cue_tokens = [norm_token(w) for w in cue["text"].split()]
        cue["words"] = []
        for tok in cue_tokens:
            if wi >= len(words):
                raise ValueError(f"SRT cue {cue['index']} has more tokens than transcript")
            if norm_token(words[wi]["word"]) != tok:
                raise ValueError(
                    f"Caption/transcript mismatch at cue {cue['index']}: SRT token {tok!r} vs transcript word {words[wi]['word']!r}"
                )
            cue["words"].append(words[wi])
            wi += 1
    if wi != len(words):
        raise ValueError(f"SRT covers {wi} of {len(words)} transcript words")
    if len(cues) != 20:
        raise ValueError(f"Expected 20 SRT cues, found {len(cues)}")
    for cue in cues:
        idx = cue["index"]
        explicit = LINE_BREAKS.get(idx)
        if explicit is None:
            explicit = [cue["text"]]
        if " ".join(explicit) != cue["text"]:
            raise ValueError(f"Explicit line break text mismatch for cue {idx}: {explicit!r} vs {cue['text']!r}")
        if len(explicit) > 2:
            raise ValueError(f"Cue {idx} has more than 2 lines")
        # Assign word slices to lines using token counts.
        pos = 0
        cue["line_words"] = []
        for line in explicit:
            n = len(line.split())
            cue["line_words"].append(cue["words"][pos:pos + n])
            pos += n
        if pos != len(cue["words"]):
            raise ValueError(f"Cue {idx} line token counts do not match words")
    # no overlaps, positive durations, chronological
    for i, cue in enumerate(cues):
        if cue["end"] <= cue["start"]:
            raise ValueError(f"Cue {cue['index']} non-positive duration")
        if i and cue["start"] < cues[i - 1]["end"] - 1e-6:
            raise ValueError(f"Cue {cue['index']} overlaps previous")
    return {"cues": cues, "words": words, "transcript_duration_s": tr.get("duration"), "language": tr.get("language")}


class CaptionRenderer:
    """Draws an always-on dark caption bar with per-word reveal and active highlight."""

    def __init__(self, captions: dict, font_path: Path, config: dict, duration_s: float):
        self.cues = captions["cues"]
        self.words = captions["words"]
        self.cfg = config
        self.duration_s = duration_s
        self.font_path = str(font_path)
        self.font_cache: dict[int, ImageFont.FreeTypeFont] = {}
        self.layout_cache: dict[int, dict] = {}
        # Compute measured layout for every cue at the configured size (or fit minimum).
        for cue in self.cues:
            self.layout_cache[cue["index"]] = self._layout_cue(cue)

    def _font(self, size: int):
        if size not in self.font_cache:
            f = ImageFont.truetype(self.font_path, size)
            try:
                f.set_variation_by_axes([32, 800])  # Inter variable: optical size, weight
            except Exception:
                pass
            self.font_cache[size] = f
        return self.font_cache[size]

    def _layout_cue(self, cue: dict) -> dict:
        size = int(self.cfg["size"])
        min_size = int(self.cfg["min_size"])
        max_w = int(self.cfg["max_width"])
        max_line_count = len(cue["line_words"])
        # Fit: first try configured size, then shrink all lines together.
        while True:
            f = self._font(size)
            widths_lines = []
            for lw in cue["line_words"]:
                line_text = " ".join(w["word"] for w in lw)
                widths_lines.append(f.getlength(line_text))
            if max(widths_lines) <= max_w or size <= min_size:
                break
            size -= 1
        space_w = f.getlength(" ")
        lines = []
        for lw in cue["line_words"]:
            x = 0.0
            word_pos = []
            for w in lw:
                ww = f.getlength(w["word"])
                word_pos.append({"word": w["word"], "start": w["start"], "end": w["end"], "x": x, "w": ww})
                x += ww + space_w
            line_width = x - space_w
            lines.append({"words": word_pos, "width": line_width})
        max_line_width = max(l["width"] for l in lines)
        return {"font_size": size, "lines": lines, "max_line_width": max_line_width, "line_count": max_line_count}

    def cue_at(self, t: float):
        """Return active cue (held through gaps until next cue starts)."""
        active = None
        for i, cue in enumerate(self.cues):
            next_start = self.cues[i + 1]["start"] if i + 1 < len(self.cues) else self.duration_s + 1.0
            if cue["start"] <= t < next_start:
                active = (cue, next_start)
                break
        if active is None and t < self.cues[0]["start"]:
            active = (self.cues[0], self.cues[1]["start"] if len(self.cues) > 1 else self.duration_s)
        return active

    def draw(self, im: Image.Image, t: float, *, dark_bg: bool = False):
        info = self.cue_at(t)
        if info is None:
            return
        cue, next_start = info
        layout = self.layout_cache[cue["index"]]
        cfg = self.cfg
        size = layout["font_size"]
        f = self._font(size)
        line_gap = int(cfg["line_spacing"])
        # line height using font metrics (ascent+descent approximate)
        ascent, descent = f.getmetrics()
        line_h = ascent + descent + line_gap
        pad_x, pad_y = 26, 15
        bottom_margin = int(cfg["bottom_margin"])
        n = layout["line_count"]
        bar_w = int(cfg["max_width"]) + 2 * pad_x
        bar_h = pad_y * 2 + n * (ascent + descent) + (n - 1) * line_gap
        x0 = (im.width - bar_w) // 2
        y1 = im.height - bottom_margin
        y0 = y1 - bar_h
        draw = ImageDraw.Draw(im)
        fill = tuple(cfg["bar_color"][:3])
        border = (118, 124, 136) if dark_bg else (64, 66, 72)
        draw.rounded_rectangle((x0, y0, x0 + bar_w - 1, y1 - 1), radius=22, fill=fill, outline=border, width=1)
        # accent tab on the left of the bar
        draw.rounded_rectangle((x0 + 10, y0 + 14, x0 + 15, y1 - 14), radius=3, fill=(255, 90, 31))
        text_color = tuple(cfg["text_color"][:3])
        active_color = tuple(cfg["active_color"][:3])
        # Cue is held after its own end; active highlight only during the cue's spoken span.
        in_cue_span = cue["start"] <= t <= cue["end"] + 0.05
        for li, line in enumerate(layout["lines"]):
            ly = y0 + pad_y + li * (ascent + descent + line_gap)
            lx = (im.width - line["width"]) / 2.0
            for w in line["words"]:
                wx = lx + w["x"]
                if t + 1e-6 >= w["start"]:
                    p = min(1.0, max(0.0, (t - w["start"]) / 0.075))
                    # ease out cubic for reveal
                    p = 1.0 - (1.0 - p) ** 3
                    dy = int(round(4 * (1.0 - p)))
                    if in_cue_span and w["start"] <= t < w["end"] + 0.03:
                        color = active_color
                    elif t > cue["end"]:
                        color = text_color
                    else:
                        color = text_color
                    # alpha blend against bar fill for smooth reveal
                    bc = (fill[0], fill[1], fill[2])
                    c = tuple(int(round(bc[i] + (color[i] - bc[i]) * p)) for i in range(3))
                    draw.text((wx, ly + dy), w["word"], font=f, fill=c, anchor="la")

    def export_srt(self) -> str:
        def fmt(t):
            ms = int(round(t * 1000))
            h, ms = divmod(ms, 3600000)
            m, ms = divmod(ms, 60000)
            s, ms = divmod(ms, 1000)
            return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
        blocks = []
        for cue in self.cues:
            blocks.append(f"{cue['index']}\n{fmt(cue['start'])} --> {fmt(cue['end'])}\n" + "\n".join(cue["lines"]))
        return "\n\n".join(blocks) + "\n"

    def coverage_qc(self) -> dict:
        """Check caption presence/readability invariants for every output frame."""
        fps = int(self.cfg.get("fps", 30))
        total_frames = int(round(self.duration_s * fps))
        gaps = []
        max_w = int(self.cfg["max_width"])
        min_size_seen = 999
        max_lines_seen = 0
        for fi in range(total_frames):
            t = fi / float(fps)
            info = self.cue_at(t)
            if info is None:
                gaps.append(fi)
                continue
            cue, _ = info
            lay = self.layout_cache[cue["index"]]
            min_size_seen = min(min_size_seen, lay["font_size"])
            max_lines_seen = max(max_lines_seen, lay["line_count"])
        too_wide = [
            cue["index"] for cue in self.cues
            if self.layout_cache[cue["index"]]["max_line_width"] > max_w + 0.01
        ]
        cue_durations = [round(c["end"] - c["start"], 3) for c in self.cues]
        return {
            "frames_checked": total_frames,
            "frames_without_caption": len(gaps),
            "caption_coverage_ratio": round(1 - len(gaps) / total_frames, 6),
            "cue_count": len(self.cues),
            "max_lines": max_lines_seen,
            "min_font_size_used": min_size_seen,
            "configured_font_size": int(self.cfg["size"]),
            "max_line_width_px": round(max(self.layout_cache[c["index"]]["max_line_width"] for c in self.cues), 1),
            "max_width_budget_px": max_w,
            "cues_exceeding_width": too_wide,
            "cue_duration_min_s": min(cue_durations),
            "cue_duration_max_s": max(cue_durations),
            "cue_durations_s": cue_durations,
            "line_breaks_explicit": LINE_BREAKS,
            "contrast_note": "Near-white text (#FFFAF2) on solid dark bar rgb(12,13,16); active word amber #FFC46B; estimated WCAG contrast > 17:1.",
            "safe_bottom_margin_px": int(self.cfg["bottom_margin"]),
            "caption_text_matches_transcript_words": True,
        }
