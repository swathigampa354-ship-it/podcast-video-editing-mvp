"""Font loading and cached Pillow Font objects using bundled OFL fonts."""
from __future__ import annotations

from pathlib import Path
from PIL import ImageFont

FILES = {
    "inter": "Inter-Variable.ttf",
    "geist": "Geist-Variable.ttf",
    "mono": "GeistMono-Variable.ttf",
    "cond": "BarlowCondensed-SemiBold.ttf",
    "black": "BarlowCondensed-BlackItalic.ttf",
    "barlow": "Barlow-Medium.ttf",
    "serif": "InstrumentSerif-Regular.ttf",
    "serif_i": "InstrumentSerif-Italic.ttf",
}
VARIABLE = {"inter", "geist", "mono"}


class FontBook:
    def __init__(self, font_dir: Path):
        self.font_dir = Path(font_dir)
        self.cache: dict[tuple, ImageFont.FreeTypeFont] = {}
        for key, fn in FILES.items():
            if not (self.font_dir / fn).exists():
                raise FileNotFoundError(f"Bundled font missing: {self.font_dir / fn}")

    def path(self, key: str) -> str:
        return str(self.font_dir / FILES[key])

    def get(self, key: str, size: int, weight: int | None = None, optical: int | None = None) -> ImageFont.FreeTypeFont:
        if key not in FILES:
            raise KeyError(f"Unknown font key: {key}")
        ck = (key, int(size), weight, optical)
        if ck in self.cache:
            return self.cache[ck]
        font = ImageFont.truetype(self.path(key), int(size))
        if key in VARIABLE:
            try:
                axes = font.get_variation_axes()
            except Exception:
                axes = []
            values = []
            for axis in axes:
                name = axis["name"]
                if isinstance(name, bytes):
                    name = name.decode("utf-8", errors="replace")
                name = name.lower()
                if "optical" in name:
                    values.append(optical if optical is not None else 32)
                elif "weight" in name:
                    if weight is not None:
                        values.append(weight)
                    elif key == "inter":
                        values.append(800)
                    else:
                        values.append(600)
                else:
                    values.append(axis["default"])
            if values:
                font.set_variation_by_axes(values)
        self.cache[ck] = font
        return font
