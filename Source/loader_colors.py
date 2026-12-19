"""Color the authored loading segments with equally spaced OKLCH lightness steps."""

import re


LOADER_GRAYS = ("#646464", "#787878", "#8c8c8c", "#a0a0a0", "#b4b4b4", "#c8c8c8")


def _oklab(accent):
    rgb = [channel / 255 for channel in bytes.fromhex(accent[1:])]
    r, g, b = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    l = (0.4122214708*r + 0.5363325363*g + 0.0514459929*b) ** (1/3)
    m = (0.2119034982*r + 0.6806995451*g + 0.1073969566*b) ** (1/3)
    s = (0.0883024619*r + 0.2817188376*g + 0.6299787005*b) ** (1/3)
    return (
        0.2104542553*l + 0.793617785*m - 0.0040720468*s,
        1.9779984951*l - 2.428592205*m + 0.4505937099*s,
        0.0259040371*l + 0.7827717662*m - 0.808675766*s,
    )


def _linear_srgb(lightness, a, b):
    l = (lightness + 0.3963377774*a + 0.2158037573*b) ** 3
    m = (lightness - 0.1055613458*a - 0.0638541728*b) ** 3
    s = (lightness - 0.0894841775*a - 1.291485548*b) ** 3
    return (
        4.0767416621*l - 3.3077115913*m + 0.2309699292*s,
        -1.2684380046*l + 2.6097574011*m - 0.3413193965*s,
        -0.0041960863*l - 0.7034186147*m + 1.707614701*s,
    )


def _in_gamut(rgb):
    return all(0 <= channel <= 1 for channel in rgb)


def _hex_shade(lightness, a, b):
    rgb = _linear_srgb(lightness, a, b)
    if not _in_gamut(rgb):
        # Scaling both chromatic axes changes chroma while keeping hue fixed.
        low, high = 0.0, 1.0
        for _ in range(24):
            factor = (low + high) / 2
            if _in_gamut(_linear_srgb(lightness, a*factor, b*factor)):
                low = factor
            else:
                high = factor
        rgb = _linear_srgb(lightness, a*low, b*low)
    srgb = [12.92*v if v <= 0.0031308 else 1.055*v**(1/2.4) - 0.055 for v in rgb]
    return "#" + bytes(round(value * 255) for value in srgb).hex()


def loader_ramp(accent, step):
    """Use the exact theme accent on the fourth of the six authored shades."""
    if not re.fullmatch(r"#[0-9a-f]{6}", accent, re.I):
        raise ValueError(f"Invalid loader accent: {accent}")
    lightness, a, b = _oklab(accent)
    if not 0 < step or lightness - 3*step <= 0 or lightness + 2*step >= 1:
        raise ValueError(f"Invalid loader lightness step for {accent}: {step}")
    return {
        gray: _hex_shade(lightness + offset*step, a, b) if offset else accent.lower()
        for gray, offset in zip(LOADER_GRAYS, range(-3, 3), strict=True)
    }
