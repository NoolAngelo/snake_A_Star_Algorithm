"""The playfield. Board geometry and sprite textures stay out of the frame loop."""

from __future__ import annotations

from functools import lru_cache
from math import cos, sin, tau

import pygame as pg

from .art import AQUA, CORAL, EDGE, INK, MINT, PANEL, Color, Point, mix
from .model import Board
from .session import Run

FRAME = pg.Rect(28, 88, 724, 724)
FIELD = (12, 18, 26)


def _obstacle(surface: pg.Surface, at: Point) -> None:
    tile = pg.Rect(0, 0, 24, 24)
    tile.center = at
    pg.draw.rect(surface, (6, 10, 15), tile.move(0, 2), border_radius=5)
    pg.draw.rect(surface, (78, 94, 115), tile, border_radius=5)
    pg.draw.rect(surface, (46, 57, 73), tile.inflate(-2, -3).move(0, 1), border_radius=4)
    x, y = tile.topleft
    for d in (0, 7, 14, 21):
        start = x + 4 + max(0, d - 10), y + 9 + min(d, 10)
        end = x + 9 + min(d, 10), y + 4 + max(0, d - 10)
        pg.draw.line(surface, (65, 79, 97), start, end, 2)


@lru_cache(maxsize=6)
def _halo(color: Color, radius: int) -> pg.Surface:
    halo = pg.Surface((radius * 2, radius * 2))
    for i in range(radius, 0, -1):
        intensity = 0.58 * (1 - i / radius) ** 2
        pg.draw.circle(halo, mix((0, 0, 0), color, intensity), (radius, radius), i)
    return halo


def _light(surface: pg.Surface, at: Point, color: Color, radius: int) -> None:
    halo = _halo(color, radius)
    surface.blit(halo, halo.get_rect(center=at), special_flags=pg.BLEND_RGB_ADD)


@lru_cache(maxsize=1)
def _apple() -> pg.Surface:
    """Two-pixel tiles keep the fruit crisp even at the smallest board scale."""
    palette = {
        "s": (133, 24, 63),
        "r": (239, 46, 79),
        "p": (255, 95, 107),
        "h": (255, 223, 185),
        "l": MINT,
        "g": (45, 186, 101),
    }
    sprite = (
        "       lll  ",
        "     s llg  ",
        "     sgg    ",
        "  rppsrppr  ",
        " rphpprpppr ",
        "rphppppppprs",
        "rppppppprrrs",
        "rppppprrrrrs",
        "rppprrrrrrrs",
        " rrrrrrrrrs ",
        " rrrrrrrrss ",
        "  srrssrrs  ",
        "   ss  ss   ",
    )
    apple = pg.Surface((24, 26), pg.SRCALPHA)
    for y, row in enumerate(sprite):
        for x, pixel in enumerate(row):
            if pixel != " ":
                apple.fill(palette[pixel], (2 * x, 2 * y, 2, 2))
    return apple


@lru_cache(maxsize=4)
def _head(heading: Point) -> pg.Surface:
    """Rotate a single hand-drawn head, keeping both eyes in the leading half."""
    s = pg.Surface((56, 56), pg.SRCALPHA)
    pg.draw.rect(s, (111, 188, 79), (1, 1, 54, 54), border_radius=19)
    pg.draw.rect(s, MINT, (1, 0, 54, 51), border_radius=18)
    for y in (15, 39):
        pg.draw.circle(s, INK, (36, y), 6)
        pg.draw.circle(s, (245, 255, 246), (38, y - 2), 2)
    angle = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[heading]
    return pg.transform.smoothscale(pg.transform.rotate(s, angle), (28, 28))


@lru_cache(maxsize=160)
def _scale(index: int, side: int) -> pg.Surface:
    t = index / 64
    color = (
        mix((161, 245, 90), (65, 232, 143), t * 2)
        if t <= 0.5
        else mix((65, 232, 143), (21, 151, 171), 2 * t - 1)
    )
    tile = pg.Surface((side * 2, side * 2), pg.SRCALPHA)
    bounds = tile.get_rect()
    pg.draw.rect(tile, mix(color, FIELD, 0.28), bounds, border_radius=13)
    pg.draw.rect(tile, color, bounds.inflate(0, -3).move(0, -2), border_radius=13)
    pg.draw.rect(tile, mix(color, (255, 255, 255), 0.28), (9, 5, side, 3), border_radius=2)
    return pg.transform.smoothscale(tile, (side, side))


class Arena:
    def __init__(self, board: Board):
        self.board = board
        unit = 700 // max(board.cols, board.rows)
        grid = pg.Rect(0, 0, unit * board.cols, unit * board.rows)
        grid.center = FRAME.center
        self.centers = [
            (grid.x + x * unit + unit // 2, grid.y + y * unit + unit // 2)
            for y in range(board.rows)
            for x in range(board.cols)
        ]
        plate = pg.Surface((FRAME.right, FRAME.bottom))
        plate.fill(INK)
        pg.draw.rect(plate, PANEL, FRAME, border_radius=19)
        pg.draw.rect(plate, EDGE, FRAME, 1, border_radius=19)
        pg.draw.rect(plate, FIELD, grid)
        for i in range(board.cols + 1):
            x = grid.x + i * unit
            pg.draw.line(plate, (24, 34, 46), (x, grid.top), (x, grid.bottom))
        for j in range(board.rows + 1):
            y = grid.y + j * unit
            pg.draw.line(plate, (24, 34, 46), (grid.left, y), (grid.right, y))
        stride = 5 if board.cols == 25 else 4
        for i in range(0, board.cols + 1, stride):
            for j in range(0, board.rows + 1, stride):
                x, y = grid.x + i * unit, grid.y + j * unit
                pg.draw.line(plate, (55, 73, 92), (x - 3, y), (x + 3, y))
                pg.draw.line(plate, (55, 73, 92), (x, y - 3), (x, y + 3))
        for x, dx in ((grid.left, 1), (grid.right, -1)):
            for y, dy in ((grid.top, 1), (grid.bottom, -1)):
                pg.draw.lines(
                    plate, (95, 117, 139), False, [(x, y + dy * 13), (x, y), (x + dx * 13, y)], 2
                )
        for cell in board.walls:
            _obstacle(plate, self.centers[cell])
        self.plate = plate.subsurface(FRAME).copy()

    def draw(self, surface: pg.Surface, run: Run, route: bool, blend: float, time: float) -> None:
        surface.blit(self.plate, FRAME)
        surface.set_clip(FRAME.inflate(-6, -6))
        if route and run.pilot and run.plan.path:
            points = [self.centers[c] for c in (run.state.body[0],) + run.plan.path]
            pg.draw.lines(surface, (26, 78, 99), False, points, 2)
            for i, point in enumerate(points[1:]):
                lit = (time * 7 - i) % 9 < 1.5
                pg.draw.circle(surface, AQUA if lit else (53, 176, 207), point, 4 if lit else 3)
        if run.state.food is not None:
            x, y = self.centers[run.state.food]
            _light(surface, (x, y), CORAL, 43)
            r = 18 + round(2 * sin(time * 4))
            for dx in (-1, 1):
                for dy in (-1, 1):
                    px, py = x + dx * r, y + dy * r
                    pg.draw.lines(
                        surface,
                        (207, 72, 94),
                        False,
                        [(px - 5 * dx, py), (px, py), (px, py - 5 * dy)],
                        2,
                    )
            surface.blit(_apple(), (x - 12, y - 14))
        self._snake(surface, run, blend)
        surface.set_clip(None)

    def _snake(self, surface: pg.Surface, run: Run, blend: float) -> None:
        body = run.state.body
        head = self.centers[body[0]]
        neck = self.centers[body[1]]
        heading = (
            (head[0] > neck[0]) - (head[0] < neck[0]),
            (head[1] > neck[1]) - (head[1] < neck[1]),
        )
        positions = [self.centers[c] for c in body]
        if blend < 1:
            for i, old in enumerate(run.previous.body):
                x, y = self.centers[old]
                tx, ty = positions[i]
                positions[i] = round(x + (tx - x) * blend), round(y + (ty - y) * blend)
        _light(surface, positions[0], MINT, 46)
        pg.draw.lines(surface, (27, 111, 92), False, positions, 13)
        for i in range(len(body) - 1, 0, -1):
            side = 24 - 2 * max(0, 3 - (len(body) - i))
            tile = _scale(round(64 * i / (len(body) - 1)), side)
            surface.blit(tile, tile.get_rect(center=positions[i]))
        surface.blit(_head(heading), (positions[0][0] - 14, positions[0][1] - 14))


def burst(surface: pg.Surface, center: Point, age: float) -> None:
    """Small, bounded particles for a pickup. No simulation RNG consumption."""
    if 0 <= age < 0.32:
        t = age / 0.32
        r = 12 + 31 * (1 - (1 - t) ** 2)
        for i in range(9):
            a = i * tau / 9 + 0.3
            p = round(center[0] + r * cos(a)), round(center[1] + r * sin(a) + 7 * t * t)
            pg.draw.circle(surface, CORAL if i % 2 else MINT, p, round(3 * (1 - t)))
