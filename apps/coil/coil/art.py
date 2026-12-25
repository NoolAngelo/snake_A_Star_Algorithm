"""Small resolution-independent, cached pieces of the interface."""

from functools import lru_cache
from pathlib import Path

import pygame as pg

Color = tuple[int, int, int]
Point = tuple[int, int]

INK = (10, 14, 20)
PANEL = (19, 25, 34)
WELL = (11, 16, 23)
EDGE = (45, 56, 71)
SOFT = (35, 45, 59)
WHITE = (241, 246, 250)
MUTED = (155, 172, 190)
MINT = (181, 250, 95)
AQUA = (74, 218, 255)
CORAL = (255, 93, 114)
AMBER = (255, 195, 91)

_FONTS = Path(__file__).with_name("fonts")
_FACES = {"bold": "SpaceGrotesk-Bold", "body": "SpaceGrotesk-Medium", "mono": "IBMPlexMono-Medium"}


def mix(start: Color, end: Color, t: float) -> Color:
    return tuple(round(a + (b - a) * t) for a, b in zip(start, end, strict=True))


@lru_cache(maxsize=24)
def _font(face: str, size: int) -> pg.font.Font:
    return pg.font.Font(str(_FONTS / f"{_FACES[face]}.ttf"), size * 2)


@lru_cache(maxsize=320)
def lettering(label: str, size: int, color: Color, face: str) -> pg.Surface:
    glyphs = _font(face, size).render(label, True, color)
    w, h = glyphs.get_size()
    return pg.transform.smoothscale(glyphs, (max(1, w // 2), h // 2))


def clear_type_cache() -> None:
    """Do not retain SDL font handles across pygame shutdown and restart."""
    lettering.cache_clear()
    _font.cache_clear()


def text(
    surface: pg.Surface,
    label: str,
    at: Point,
    size: int = 17,
    color: Color = WHITE,
    face: str = "body",
    anchor: str = "midleft",
) -> None:
    glyphs = lettering(label, size, color, face)
    surface.blit(glyphs, glyphs.get_rect(**{anchor: at}))


def stroke(surface: pg.Surface, color: Color, points: list[Point], width: int) -> None:
    """A line with round ends and joins."""
    pg.draw.lines(surface, color, False, points, width)
    for p in points:
        pg.draw.circle(surface, color, p, width // 2)


@lru_cache(maxsize=16)
def mark(size: int, tile: bool = False) -> pg.Surface:
    """The coiled snake emblem, drawn at the same proportions for the app icon."""
    unit = max(4, size // 64)
    surface = pg.Surface((64 * unit, 64 * unit), pg.SRCALPHA)
    if tile:
        pg.draw.rect(surface, PANEL, surface.get_rect(), border_radius=14 * unit)
    path = [
        (10, 48),
        (43, 48),
        (48, 47),
        (51, 44),
        (52, 40),
        (51, 36),
        (48, 33),
        (43, 32),
        (21, 32),
        (16, 31),
        (13, 28),
        (12, 24),
        (13, 20),
        (16, 17),
        (21, 16),
        (44, 16),
    ]
    stroke(surface, MINT, [(x * unit, y * unit) for x, y in path], 10 * unit)
    pg.draw.rect(surface, MINT, (34 * unit, 8 * unit, 23 * unit, 16 * unit), border_radius=7 * unit)
    pg.draw.circle(surface, INK, (49 * unit, 14 * unit), 2 * unit)
    if not tile:
        surface = surface.subsurface((4 * unit, 4 * unit, 56 * unit, 56 * unit))
    return pg.transform.smoothscale(surface, (size, size))


@lru_cache(maxsize=80)
def _symbol(name: str, color: Color, size: int) -> pg.Surface:
    """Draw icons on a shared 24-unit grid and antialias once."""
    s = pg.Surface((96, 96), pg.SRCALPHA)

    def line(*points: Point) -> None:
        stroke(s, color, [(x * 4, y * 4) for x, y in points], 8)

    def poly(*points: Point) -> None:
        pg.draw.polygon(s, color, [(x * 4, y * 4) for x, y in points])

    def ring(x: int, y: int, radius: int, width: int = 2) -> None:
        pg.draw.circle(s, color, (x * 4, y * 4), radius * 4, width * 4)

    if name == "pause":
        for x in (5, 14):
            pg.draw.rect(s, color, (x * 4, 16, 19, 64), border_radius=5)
    elif name in ("play", "step"):
        x = 4 if name == "step" else 6
        poly((x, 3), (x + 13, 12), (x, 21))
        if name == "step":
            line((20, 4), (20, 20))
    elif name == "restart":
        line((4, 4), (4, 10), (10, 10))
        pg.draw.arc(s, color, (12, 12, 72, 72), -2.65, 2.81, 8)
    elif name in ("slower", "faster"):
        line((5, 12), (19, 12))
        if name == "faster":
            line((12, 5), (12, 19))
    elif name == "trophy":
        line((7, 4), (17, 4), (17, 11), (16, 14), (12, 16), (8, 14), (7, 11), (7, 4))
        line((7, 6), (3, 6), (3, 9), (5, 12), (8, 12))
        line((17, 6), (21, 6), (21, 9), (19, 12), (16, 12))
        line((12, 16), (12, 20))
        line((8, 21), (16, 21))
    elif name == "shuffle":
        line((3, 6), (6, 6), (9, 9))
        line((15, 15), (17, 18), (21, 18))
        line((3, 18), (6, 18), (16, 6), (21, 6))
        for y in (6, 18):
            line((18, y - 3), (21, y), (18, y + 3))
    elif name == "route":
        ring(5, 18, 3)
        ring(19, 6, 3)
        line(
            (8, 18),
            (15, 18),
            (17, 16),
            (17, 14),
            (15, 12),
            (9, 12),
            (7, 10),
            (7, 8),
            (9, 6),
            (16, 6),
        )
    elif name == "fullscreen":
        for x, dx in ((4, 5), (20, -5)):
            for y, dy in ((4, 5), (20, -5)):
                line((x + dx, y), (x, y), (x, y + dy))
    elif name in ("sound", "mute"):
        poly((2, 9), (6, 9), (12, 4), (12, 20), (6, 15), (2, 15))
        if name == "sound":
            for r in (6, 10):
                pg.draw.arc(s, color, ((12 - r) * 4, (12 - r) * 4, r * 8, r * 8), -0.85, 0.85, 8)
        else:
            line((16, 9), (22, 15))
            line((16, 15), (22, 9))
    elif name == "help":
        ring(12, 12, 10)
        line((9, 9), (10, 7), (13, 7), (15, 9), (15, 11), (12, 13))
        ring(12, 17, 1, 0)
    elif name == "close":
        line((6, 6), (18, 18))
        line((6, 18), (18, 6))
    else:
        raise ValueError(name)
    return pg.transform.smoothscale(s, (size, size))


def icon(surface: pg.Surface, name: str, at: Point, color: Color = WHITE, size: int = 20) -> None:
    glyph = _symbol(name, color, size)
    surface.blit(glyph, glyph.get_rect(center=at))
