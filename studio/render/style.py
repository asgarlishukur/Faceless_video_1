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
_theme = {"name": None}

THEMES = {
    # 80s Miami neon (original: own palette + sunset/palms/VHS; no game assets, logos or fonts)
    "neon80s": {
        "palette": {"red": "#FF2E88", "red_dark": "#C2186A", "mustard": "#FFC94A", "mustard_dark": "#FF8A3D",
                    "sky": "#29D3E0", "sky_dark": "#1A9BB8", "cream": "#FFE3F1", "cream_dark": "#F2B6D6",
                    "ink": "#24103F", "grass": "#2BB59A", "grass_dark": "#1E8F7B", "brown": "#7A3B8F"},
        "sunset": True, "vhs": True,
    },
    # cut-paper look (style reference from owner, 2026-12-08): muted earth palette, whole frame printed on textured
    # paper, slightly desaturated, hard cuts only (no wipes/whips/flashes)
    "paper": {
        "palette": {"red": "#B4523A", "red_dark": "#8E3F2C", "mustard": "#D6A552", "mustard_dark": "#B5833A",
                    "sky": "#A8C6C8", "sky_dark": "#86A9AD", "cream": "#EADCC2", "cream_dark": "#D6C29F",
                    "ink": "#2E2420", "grass": "#8E9A5A", "grass_dark": "#717D45", "brown": "#7E5236"},
        "paper": True, "desaturate": 0.18, "cuts_only": True,
    },
}


def theme() -> dict:
    return THEMES.get(_theme["name"] or "", {})


def set_palette_override(pal: dict | None, theme_name: str | None = None) -> None:
    """Per-episode palette (scenes.json `palette`): colours change, the drawing style stays.
    theme_name (scenes.json `theme`) adds a whole look: palette + sky/backdrop + film effect."""
    _override.clear()
    _theme["name"] = theme_name
    _override.update(THEMES.get(theme_name or "", {}).get("palette", {}))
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
