"""One logical canvas, shared drawing and hit boxes, no dependence on window size."""

from __future__ import annotations

from bisect import bisect_left

import pygame as pg

from .arena import FRAME, Arena, burst
from .art import (
    AMBER,
    AQUA,
    CORAL,
    EDGE,
    INK,
    MINT,
    MUTED,
    PANEL,
    SOFT,
    WELL,
    WHITE,
    Color,
    Point,
    icon,
    lettering,
    mark,
    stroke,
    text,
)
from .controls import Controls
from .model import legal_moves
from .session import MODES, SPEEDS, Run

SIZE = (1120, 840)
PANEL_RECT = pg.Rect(776, 88, 316, 724)
LEFT, RIGHT = 800, 1068
SLIDER = pg.Rect(845, 550, 178, 38)
DIALOG = pg.Rect(296, 142, 528, 556)
CLOSE = pg.Rect(DIALOG.right - 63, DIALOG.y + 23, 40, 40)
BUTTONS = {
    "inspect": pg.Rect(477, 24, 146, 40),
    "help": pg.Rect(854, 24, 132, 40),
    "sound": pg.Rect(996, 24, 42, 40),
    "fullscreen": pg.Rect(1048, 24, 44, 40),
    "astar": pg.Rect(LEFT, 349, 94, 44),
    "circuit": pg.Rect(895, 349, 84, 44),
    "manual": pg.Rect(980, 349, 88, 44),
    "route": pg.Rect(LEFT, 446, 268, 40),
    "slower": pg.Rect(LEFT, 550, 36, 38),
    "faster": pg.Rect(RIGHT - 36, 550, 36, 38),
    "slider": SLIDER,
    "play": pg.Rect(LEFT, 609, 150, 52),
    "step": pg.Rect(960, 609, 49, 52),
    "restart": pg.Rect(1019, 609, 49, 52),
    "seed": pg.Rect(LEFT, 697, 268, 38),
    "shuffle": pg.Rect(LEFT, 745, 268, 44),
}
INSPECT_BUTTONS = {
    "previous": pg.Rect(LEFT, 477, 45, 48),
    "next": pg.Rect(RIGHT - 45, 477, 45, 48),
    "timeline": pg.Rect(LEFT, 529, RIGHT - LEFT, 24),
    "step": pg.Rect(LEFT, 695, 268, 52),
}
_STRATEGIES = {
    "food": "Seeking food",
    "space": "Making room",
    "tail": "Following tail",
    "trapped": "Trapped",
    "cycle": "On circuit",
    "shortcut": "Shortcut",
    "lost": "Run over",
    "won": "Board cleared",
}
_REASONS = {
    "tail": "No safe meal was found. This move keeps a path open to the tail.",
    "space": "The tail looks cut off. This move leaves the most reachable space.",
    "trapped": "Every exit is blocked. Step once more to end the run.",
    "cycle": "Follow the next cell on a loop that visits every square once.",
    "shortcut": "Skip ahead on the loop without passing the apple or the tail.",
    "won": "The snake occupies every open cell.",
}
_SHORTCUTS = [
    ("Pause or resume", "Space"),
    ("Advance one move and pause", "."),
    ("Replay / New / Enter seed", "R / N / G"),
    ("A* Auto / Circuit / Manual", "1 / 2 / 3"),
    ("Steer in Manual", "Arrows or WASD"),
    ("Change speed", "- / +"),
    ("Show or hide route", "P"),
    ("Inspect a pilot / Browse moves", "I / Left, Right"),
    ("Sound / Fullscreen", "M / F"),
    ("Controls / Quit", "H / Esc"),
]


def target_at(point: Point, controls: Controls) -> str | None:
    if controls.seed_input is not None:
        return "seed" if BUTTONS["seed"].collidepoint(point) else None
    if controls.help:
        return "help" if CLOSE.collidepoint(point) or not DIALOG.collidepoint(point) else None
    if controls.inspecting and point[1] >= PANEL_RECT.top:
        for name, rect in INSPECT_BUTTONS.items():
            if rect.collidepoint(point) and _available(name, controls):
                return name
        return None
    for name, rect in BUTTONS.items():
        if rect.collidepoint(point):
            if name in ("inspect", "route") and controls.mode == "manual":
                return None
            return name if _available(name, controls) else None
    return None


def _available(name: str, c: Controls) -> bool:
    if name == "timeline":
        return len(c.run.plan.path) > 1
    if name == "previous":
        return c.preview > 0
    if name == "next":
        return c.preview + 1 < len(c.run.plan.path)
    return name != "step" or not c.ended


def _watch(run: Run, moves: int) -> str:
    """Explain the selected future cell, using the current tail's release order."""
    path, state = run.plan.path, run.state
    cell = path[moves - 1]
    if cell == state.food:
        return "The apple adds a segment. The tail stays put on this move."
    if cell in state.body:
        release = len(state.body) - state.body.index(cell)
        if release == moves:
            return "The tail leaves this cell on the same move the head enters it."
        gap = moves - release
        unit = "move" if gap == 1 else "moves"
        return f"The tail leaves this cell {gap} {unit} before the head arrives."
    if path[-1] == state.food:
        left = len(path) - moves
        unit = "move" if left == 1 else "moves"
        return f"The apple is {left} more {unit} along the route from here."
    if run.settings.mode == "circuit":
        return f"The preview stops after {len(path)} moves. The circuit continues beyond it."
    return "The pilot will look for a route to the apple again after this step."


def set_slider(x: int, controls: Controls) -> None:
    slider = INSPECT_BUTTONS["timeline"] if controls.inspecting else SLIDER
    progress = max(0.0, min((x - slider.x) / slider.w, 1.0))
    if controls.inspecting:
        controls.preview = round(progress * max(0, len(controls.run.plan.path) - 1))
    else:
        controls.speed = SPEEDS[round(progress * (len(SPEEDS) - 1))]


def _box(
    surface: pg.Surface,
    rect: pg.Rect,
    color: Color = PANEL,
    edge: Color | None = EDGE,
    radius: int = 10,
) -> None:
    pg.draw.rect(surface, color, rect, border_radius=radius)
    if edge:
        pg.draw.rect(surface, edge, rect, 1, border_radius=radius)


class View:
    def __init__(self):
        self.canvas = pg.Surface(SIZE)
        self.arena: Arena | None = None
        self.hover: str | None = None
        self._score = 0
        self._burst_at: Point = (0, 0)
        self._burst_time = -1.0
        self.shade = pg.Surface(SIZE, pg.SRCALPHA)
        self.shade.fill((2, 6, 11, 200))

    def draw(self, controls: Controls, hover: str | None, time: float) -> pg.Surface:
        run = controls.run
        s = self.canvas
        s.fill(INK)
        self.hover = hover
        if self.arena is None or self.arena.board is not run.board:
            self.arena = Arena(run.board)
            self._burst_time = -1
            self._score = run.state.score
        self.arena.draw(s, run, controls.route, controls.blend, time)
        if self._score != run.state.score:
            self._score = run.state.score
            self._burst_time = time
            self._burst_at = self.arena.centers[run.state.body[0]]
        s.set_clip(FRAME)
        if controls.active:
            burst(s, self._burst_at, time - self._burst_time)
        s.set_clip(None)
        self._header(controls)
        _box(s, PANEL_RECT, radius=19)
        dividers = (273, 422, 673) if controls.inspecting else (301, 502, 687)
        for y in dividers:
            pg.draw.line(s, EDGE, (777, y), (1090, y))
        if controls.inspecting:
            self._inspector(controls)
        else:
            self._stats(controls)
            self._pilot(controls)
            self._transport(controls)
            self._seed(controls)
        if controls.ended:
            self._result(controls)
        if controls.help:
            self._help()
        return s

    def _button(self, name: str, symbol: str = "", size: int = 20, enabled: bool = True) -> None:
        rect = BUTTONS[name]
        hovered = self.hover == name
        _box(self.canvas, rect, EDGE if hovered else SOFT, MUTED if hovered else EDGE)
        if symbol:
            icon(self.canvas, symbol, rect.center, WHITE if enabled else EDGE, size)

    def _header(self, c: Controls) -> None:
        s = self.canvas
        s.blit(mark(48), (24, 20))
        text(s, "COIL", (82, 43), 39, WHITE, "bold")
        pg.draw.line(s, EDGE, (195, 30), (195, 58))
        text(s, "Autonomous Snake", (216, 44), 19, MUTED)
        if c.mode != "manual":
            self._button("inspect")
            icon(s, "close" if c.inspecting else "route", (500, 44), AQUA)
            text(s, "Close" if c.inspecting else "Inspect", (518, 44), 16, WHITE, "bold")
            _box(s, pg.Rect(586, 32, 25, 24), PANEL, EDGE, 5)
            text(s, "I", (598, 44), 15, MUTED, "mono", "center")
        if c.seed_input is not None:
            label, color = "ENTER SEED", AQUA
        elif c.ended:
            label, color = ("WON", MINT) if c.run.state.status == "won" else ("GAME OVER", CORAL)
        elif c.ready:
            label, color = "READY", AQUA
        elif c.inspecting:
            label, color = "INSPECTING", AQUA
        elif c.paused or c.help:
            label, color = "PAUSED", AMBER
        else:
            label, color = "RUNNING", MINT
        x = 824 - 9 * len(label)
        pg.draw.circle(s, SOFT, (x - 19, 44), 9)
        pg.draw.circle(s, color, (x - 19, 44), 5)
        text(s, label, (x, 44), 15, color, "mono")
        self._button("sound", "sound" if c.sound else "mute")
        self._button("fullscreen", "fullscreen")
        self._button("help")
        icon(s, "help", (879, 44), MUTED, 19)
        text(s, "Controls", (896, 44), 16, WHITE, "bold")

    def _paragraph(self, message: str, y: int, size: int = 16, color: Color = MUTED) -> None:
        """Wrap to the measured width of the inspector, including proportional fonts."""
        line = ""
        for word in message.split():
            candidate = f"{line} {word}".strip()
            if lettering(candidate, size, color, "body").get_width() > RIGHT - LEFT:
                text(self.canvas, line, (LEFT, y), size, color)
                line, y = word, y + 22
            else:
                line = candidate
        text(self.canvas, line, (LEFT, y), size, color)

    def _inspector(self, c: Controls) -> None:
        s, run, plan = self.canvas, c.run, c.run.plan
        text(s, "A* AUTO" if c.mode == "astar" else "CIRCUIT", (LEFT, 123), 15, AQUA, "mono")
        text(s, f"MOVE {run.state.steps:,}", (RIGHT, 123), 15, MUTED, "mono", "midright")
        text(s, _STRATEGIES[plan.strategy], (LEFT, 163), 30, WHITE, "bold")
        reason = plan.reason or _REASONS.get(plan.strategy, run.state.reason)
        self._paragraph(reason, 205, 17, WHITE)

        moves = legal_moves(run.board, run.state)
        text(s, "Legal moves", (LEFT, 306))
        text(s, str(len(moves)), (RIGHT, 306), 17, AQUA, "mono", "midright")
        text(s, "Nodes expanded", (LEFT, 339))
        text(s, f"{plan.expanded:,}", (RIGHT, 339), 17, AQUA, "mono", "midright")
        if c.mode == "circuit":
            note = "Circuit uses a fixed loop and needs no search."
        elif plan.expanded:
            note = "Includes A* and escape checks for the whole route."
        else:
            note = "No moves are available to search."
        self._paragraph(note, 373)

        text(s, "ROUTE PREVIEW", (LEFT, 450), 15, MUTED, "mono")
        if plan.path:
            self._preview(c)
        else:
            self._paragraph("No future moves to preview.", 506)

        rect = INSPECT_BUTTONS["step"]
        fill = EDGE if c.ended else (209, 255, 151) if self.hover == "step" else MINT
        _box(s, rect, fill, None)
        icon(s, "step", (LEFT + 28, 721), INK)
        text(s, "Step one move", (LEFT + 52, 721), 19, INK, "bold")
        _box(s, pg.Rect(RIGHT - 42, 707, 28, 28), fill, INK, 6)
        text(s, ".", (RIGHT - 28, 719), 20, INK, "mono", "center")
        text(s, "Left / Right", (LEFT, 776), 14, AQUA, "mono")
        text(s, "Browse", (LEFT + 108, 776), 15, MUTED)
        text(s, "Esc", (RIGHT - 77, 776), 14, AQUA, "mono")
        text(s, "Close", (RIGHT, 776), 15, MUTED, "body", "midright")

    def _preview(self, c: Controls) -> None:
        assert self.arena is not None
        s, run = self.canvas, c.run
        path, moves = run.plan.path, c.preview + 1
        body = run.project(moves)
        row, col = divmod(body[0], run.board.cols)
        delta = body[0] - body[1]
        direction = {1: "Right", -1: "Left", run.board.cols: "Down", -run.board.cols: "Up"}[delta]
        text(s, f"{moves} / {len(path)}", (RIGHT, 450), 16, WHITE, "mono", "midright")
        for name, dx in (("previous", -1), ("next", 1)):
            rect = INSPECT_BUTTONS[name]
            _box(s, rect, EDGE if self.hover == name else SOFT)
            cx, cy = rect.center
            points = [(cx - dx * 3, cy - 7), (cx + dx * 4, cy), (cx - dx * 3, cy + 7)]
            stroke(s, WHITE if _available(name, c) else EDGE, points, 3)
        text(s, direction, (934, 489), 20, WHITE, "bold", "center")
        text(s, f"x {col:02d}   y {row:02d}", (934, 515), 15, MUTED, "mono", "center")
        if len(path) > 1:
            timeline = INSPECT_BUTTONS["timeline"]
            width = round(timeline.width * c.preview / (len(path) - 1))
            y = timeline.centery
            _box(s, pg.Rect(LEFT, y - 2, timeline.width, 4), EDGE, None, 2)
            _box(s, pg.Rect(LEFT, y - 2, width, 4), AQUA, None, 2)
            pg.draw.circle(s, WHITE if self.hover == "timeline" else AQUA, (LEFT + width, y), 6)
        if c.route:
            # Route dots under the present body mark cells the tail will free.
            for cell in set(path).intersection(run.state.body):
                center = self.arena.centers[cell]
                pg.draw.circle(s, INK, center, 5)
                pg.draw.circle(s, AQUA, center, 3)
        for cell, label, left, color in (
            (body[0], "Future head", LEFT, AQUA),
            (body[-1], "Future tail", LEFT + 146, AMBER),
        ):
            ring = pg.Rect(0, 0, 28, 28)
            ring.center = self.arena.centers[cell]
            pg.draw.rect(s, INK, ring, 5, border_radius=9)
            pg.draw.rect(s, color, ring.inflate(-2, -2), 3, border_radius=8)
            pg.draw.rect(s, color, (left, 564, 16, 16), 2, border_radius=5)
            text(s, label, (left + 23, 572), 16, WHITE)
        self._paragraph(_watch(run, moves), 610)

    def _stats(self, c: Controls) -> None:
        s, state, board = self.canvas, c.run.state, c.run.board
        length = len(state.body)
        fill = length / board.capacity
        text(s, "SCORE", (LEFT, 122), 15, MUTED, "mono")
        text(s, f"{state.score:03d}", (LEFT - 3, 169), 78, MINT, "bold")
        icon(s, "trophy", (RIGHT - 53, 123), AMBER, 18)
        text(s, "BEST", (RIGHT, 122), 15, MUTED, "mono", "midright")
        text(s, f"{c.best[c.mode]:03d}", (RIGHT, 172), 38, WHITE, "bold", "midright")
        text(s, "Length", (LEFT, 225), 16, MUTED)
        text(s, str(length), (LEFT + 64, 225), 17, WHITE, "mono")
        text(s, "Moves", (942, 225), 16, MUTED)
        text(s, f"{state.steps:,}", (RIGHT, 225), 16, WHITE, "mono", "midright")
        text(s, "Board filled", (LEFT, 257), 16, MUTED)
        text(s, f"{fill:.1%}", (RIGHT, 257), 16, WHITE, "mono", "midright")
        _box(s, pg.Rect(LEFT, 275, 268, 5), EDGE, None, 2)
        _box(s, pg.Rect(LEFT, 275, max(3, round(268 * fill)), 5), MINT, None, 2)

    def _pilot(self, c: Controls) -> None:
        s, plan = self.canvas, c.run.plan
        text(s, "PILOT", (LEFT, 328), 15, MUTED, "mono")
        board = c.run.board
        if self.hover == "route" and c.mode == "astar":
            detail = f"{plan.expanded:,} nodes explored"
        else:
            detail = f"{board.cols} × {board.rows}"
        text(s, detail, (RIGHT, 328), 14, MUTED, "mono", "midright")
        _box(s, pg.Rect(LEFT - 1, 348, 270, 46), WELL)
        for name, label in zip(MODES, ("A* Auto", "Circuit", "Manual"), strict=True):
            rect = BUTTONS[name]
            selected = name == c.mode
            if selected or self.hover == name:
                _box(
                    s,
                    rect.inflate(-4, -4),
                    (37, 54, 44) if selected else SOFT,
                    (77, 109, 65) if selected else EDGE,
                    8,
                )
            text(s, label, rect.center, 16, MINT if selected else WHITE, "bold", "center")
        if self.hover in MODES and self.hover != c.mode:
            hints = {
                "astar": ("A* searches for a meal, then", "checks for a way out."),
                "circuit": ("Follow a loop with safe shortcuts", "to fill the entire open board."),
                "manual": ("Steer with WASD or arrow keys.", "Eat apples and avoid the walls."),
            }
            first, second = hints[self.hover]
            text(s, first, (LEFT, 429), 16, AQUA)
            text(s, second, (LEFT, 460), 16, MUTED)
            return
        if c.mode == "manual":
            text(s, "Steer with WASD or arrow keys.", (LEFT, 429), 17, AQUA)
            text(s, "Eat apples and avoid the walls.", (LEFT, 463), 16, MUTED)
            return
        icon(s, "route", (LEFT + 10, 424), AQUA, 20)
        text(s, _STRATEGIES[plan.strategy], (LEFT + 30, 424), 17, AQUA)
        if plan.path:
            n = len(plan.path)
            suffix = "+" if c.mode == "circuit" and plan.path[-1] != c.run.state.food else ""
            text(
                s,
                f"{n}{suffix} {'cell' if n == 1 else 'cells'}",
                (RIGHT, 424),
                15,
                MUTED,
                "mono",
                "midright",
            )
        text(s, "Show route", (LEFT, 465), 17, WHITE)
        rect = pg.Rect(RIGHT - 45, 453, 45, 24)
        _box(s, rect, AQUA if c.route else EDGE, WHITE if self.hover == "route" else None, 12)
        pg.draw.circle(s, INK if c.route else MUTED, (rect.x + (33 if c.route else 12), 465), 9)

    def _transport(self, c: Controls) -> None:
        s = self.canvas
        text(s, "SPEED", (LEFT, 531), 15, MUTED, "mono")
        text(s, f"{c.speed} moves/s", (RIGHT, 531), 16, WHITE, "mono", "midright")
        self._button("slower", "slower")
        self._button("faster", "faster")
        x, y = SLIDER.midleft
        width = round(SLIDER.w * bisect_left(SPEEDS, c.speed) / (len(SPEEDS) - 1))
        _box(s, pg.Rect(x, y - 2, SLIDER.w, 5), EDGE, None, 2)
        _box(s, pg.Rect(x, y - 2, width, 5), MINT, None, 2)
        pg.draw.circle(s, INK, (x + width, y), 11)
        pg.draw.circle(s, WHITE if self.hover == "slider" else MINT, (x + width, y), 8)
        self._button("step", "step", 21, not c.ended)
        self._button("restart", "restart", 22)
        label = "Replay" if c.ended else "Start" if c.ready else "Resume" if c.paused else "Pause"
        _box(s, BUTTONS["play"], (209, 255, 151) if self.hover == "play" else MINT, None)
        icon(s, "play" if c.ended or c.paused else "pause", (841, 635), INK)
        text(s, label, (860, 635), 19, INK, "bold")

    def _seed(self, c: Controls) -> None:
        s = self.canvas
        if c.seed_input is not None:
            text(s, "Enter to apply", (LEFT, 716), 16, AQUA)
            _box(s, pg.Rect(953, 698, 115, 36), WELL, AQUA, 7)
            text(s, c.seed_input.ljust(6, "_"), (1010, 716), 18, WHITE, "mono", "center")
        else:
            editing = self.hover == "seed"
            text(
                s,
                "EDIT SEED  [G]" if editing else "SEED",
                (LEFT, 716),
                15,
                AQUA if editing else MUTED,
                "mono",
            )
            text(s, f"{c.run.settings.seed:06d}", (RIGHT, 716), 17, WHITE, "mono", "midright")
        self._button("shuffle")
        icon(s, "shuffle", (871, 767), WHITE, 20)
        text(s, "New board", (893, 767), 17, WHITE, "bold")

    def _result(self, c: Controls) -> None:
        s, state = self.canvas, c.run.state
        won = state.status == "won"
        x, y = FRAME.center
        _box(s, pg.Rect(x - 197, y - 93, 394, 186), PANEL, EDGE, 18)
        text(
            s,
            "Board cleared!" if won else "Game over",
            (x, y - 42),
            38,
            MINT if won else CORAL,
            "bold",
            "center",
        )
        fruit = "apple" if state.score == 1 else "apples"
        summary = f"{state.steps:,} moves" if won else state.reason
        text(
            s,
            f"{summary}   /   {state.score} {fruit}",
            (x, y + 6),
            19,
            WHITE,
            "body",
            "center",
        )
        text(s, "R  Replay      N  New board", (x, y + 51), 16, MUTED, "mono", "center")

    def _help(self) -> None:
        s = self.canvas
        s.blit(self.shade, (0, 0))
        _box(s, DIALOG, PANEL, EDGE, 20)
        x, right = DIALOG.x + 33, DIALOG.right - 33
        text(s, "Controls", (x, DIALOG.top + 43), 28, WHITE, "bold")
        _box(s, CLOSE, SOFT)
        icon(s, "close", CLOSE.center)
        for i, (label, key) in enumerate(_SHORTCUTS):
            y = DIALOG.top + 103 + i * 38
            pg.draw.line(s, EDGE, (x, y - 19), (right, y - 19))
            text(s, label, (x, y), 17)
            text(s, key, (right, y), 16, MINT, "mono", "midright")
        text(s, "Changing pilots starts a new run on this seed.", (x, 636), 16, MUTED)
        text(s, "Best scores are per pilot for this session.", (x, 662), 16, MUTED)
