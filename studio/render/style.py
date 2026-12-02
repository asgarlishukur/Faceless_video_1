"""Loads config/style.yaml so the look can be changed without touching code."""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import yaml
from PIL import Image

from .draw import ROOT, hex2rgba


@lru_cache(maxsize=1)
def style() -> dict:
    p = ROOT / "config" / "style.yaml"
    return yaml.safe_load(p.read_text()) if p.exists() else {"palette": {}}


_override: dict = {}


def set_palette_override(pal: dict | None) -> None:
    """Per-episode palette (scenes.json `palette`): colours change, the drawing style stays."""
    _override.clear()
    _override.update(pal or {})
    from . import backgrounds, characters, mapview, props, widgets  # noqa: F401  (clear sprite caches)
    for mod in (backgrounds, mapview, props, widgets):
        for name in dir(mod):
            fn = getattr(mod, name)
            if hasattr(fn, "cache_clear"):
                fn.cache_clear()


def P(name: str, a: int = 255) -> tuple:
    pal = {**style()["palette"], **_override}
    v = pal.get(name, name)
    return hex2rgba(v, a) if isinstance(v, str) and v.startswith("#") else hex2rgba("#FF00FF", a)


def cel_shade(im: Image.Image, light_from: str = "left") -> Image.Image:
    """Two-tone shading: darken the far side of a sprite with a hard diagonal edge, keep ink lines."""
    k = float(style().get("cel_shading", 0.82))
    if k >= 0.999:
        return im
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    edge = w * 0.58 + (yy - h * 0.5) * 0.18
    side = xx > edge if light_from == "left" else xx < (w - edge)
    lum = a[..., :3].mean(axis=2)
    m = side & (lum > 70) & (a[..., 3] > 0)
    a[m, :3] *= k
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
