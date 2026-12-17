"""Main colors of a frame, and turning them into usable accent colors."""

import colorsys
from pathlib import Path
from typing import Any, cast

from PIL import Image


def _dist2(a, b) -> int:
    return sum((x - y) ** 2 for x, y in zip(a, b))


def extract_colors(image: Path, count: int = 8) -> list[dict[str, Any]]:
    """Main colors of a frame, most common first.

    Each entry: hex, share (0-1 of the image) and score (how good it is as an
    accent color: vivid, not too dark or washed out, and not a tiny speck).
    """
    img = Image.open(image).convert("RGB")
    img.thumbnail((200, 200))
    q = img.quantize(colors=16, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette() or []
    total = img.width * img.height

    # Merge colors that look almost the same
    merged: list[list[Any]] = []
    for n, idx in sorted(q.getcolors() or [], reverse=True):
        i = cast(int, idx)  # stubs type this as tuple | float; for a P-mode image it is an int
        rgb = tuple(pal[i * 3: i * 3 + 3])
        for m in merged:
            if _dist2(rgb, m[0]) < 28 ** 2:
                m[1] += n / total
                break
        else:
            merged.append([rgb, n / total])

    picked = merged[:count] + _vivid_details(img, merged[:count], total)

    out = []
    for rgb, share in picked:
        _, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
        score = s * min(v / 0.6, 1.0) * (0.35 + min(share, 0.25) * 2.6)
        out.append({"hex": "#{:02x}{:02x}{:02x}".format(*rgb), "share": share, "score": score})
    return out


def _vivid_details(img: Image.Image, picked: list[list[Any]], total: int) -> list[list[Any]]:
    """Small but vivid details (neon signs, lights) are often the best accents,
    yet too small to survive the main pass. Quantize only the saturated, bright
    pixels and return the ones not already picked."""
    hsv = img.convert("HSV")
    sat = Image.eval(hsv.getchannel("S"), lambda s: 255 if s > 115 else 0)
    bright = Image.eval(hsv.getchannel("V"), lambda v: 255 if v > 120 else 0)
    mask = Image.composite(sat, Image.new("L", img.size, 0), bright)

    # tobytes() rather than getdata(), which is deprecated since Pillow 13
    rgb_bytes, mask_bytes = img.tobytes(), mask.tobytes()
    px = b"".join(rgb_bytes[i * 3: i * 3 + 3] for i, m in enumerate(mask_bytes) if m)
    if len(px) // 3 <= 20:
        return []
    vq = Image.frombytes("RGB", (len(px) // 3, 1), px).quantize(colors=6, method=Image.Quantize.MEDIANCUT)
    vpal = vq.getpalette() or []
    extra: list[list[Any]] = []
    for n, idx in sorted(vq.getcolors() or [], reverse=True)[:4]:
        i = cast(int, idx)
        rgb = tuple(vpal[i * 3: i * 3 + 3])
        if all(_dist2(rgb, m[0]) >= 45 ** 2 for m in picked + extra):
            extra.append([rgb, n / total])
    return extra


def vivid(hex_color: str) -> str:
    """Same hue, pushed to a saturation and brightness that work as an accent."""
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < 0.08:  # grey: there is no hue to boost
        return hex_color
    s, v = max(s, 0.55), min(max(v, 0.78), 0.95)
    return "#{:02x}{:02x}{:02x}".format(*(round(c * 255) for c in colorsys.hsv_to_rgb(h, s, v)))
