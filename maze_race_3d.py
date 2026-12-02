"""Voxel-style maze race: Dijkstra vs A* exploring the same maze, side by side.

    python maze_race_3d.py                 # default seed -> media/maze_race_3d.mp4 + .gif
    python maze_race_3d.py --seed 7 --size 31

Every cell a search *expands* lights up (blue = Dijkstra, orange = A*).
When a search reaches the goal, its path rises out of the floor.
"""
import argparse
import random

from PIL import Image, ImageDraw

from pathfinding import Grid, astar, dijkstra, manhattan
from render_common import (AST, DIJ, GOAL, INK, PAPER, SOFT, START, WALL,
                           VideoWriter, font, mix, shade)

W, H = 1920, 1080
FLOOR = (44, 54, 76)


def make_maze(n: int, seed: int, loops: float = 0.08) -> Grid:
    """Recursive-backtracker maze on an n x n grid (n odd), plus a few
    knocked-out walls so there is more than one route."""
    rng = random.Random(seed)
    walls = {(x, y) for x in range(n) for y in range(n)}
    stack = [(1, 1)]
    walls.discard((1, 1))
    while stack:
        x, y = stack[-1]
        opts = [(dx, dy) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
                if 0 < x + dx < n - 1 and 0 < y + dy < n - 1 and (x + dx, y + dy) in walls]
        if not opts:
            stack.pop()
            continue
        dx, dy = rng.choice(opts)
        walls.discard((x + dx // 2, y + dy // 2))
        walls.discard((x + dx, y + dy))
        stack.append((x + dx, y + dy))
    inner = [w for w in walls if 0 < w[0] < n - 1 and 0 < w[1] < n - 1]
    for w in rng.sample(inner, int(len(inner) * loops)):
        walls.discard(w)
    return Grid(n, n, walls)


class IsoRenderer:
    def __init__(self, n: int, origin: tuple[int, int], tile: int):
        self.n, self.ox, self.oy, self.t = n, origin[0], origin[1], tile
        self.hw, self.hh = tile / 2, tile / 4  # half width / half height of a diamond
        self.wall_h = tile * 0.34

    def corners(self, x, y, z):
        cx = self.ox + (x - y) * self.hw
        cy = self.oy + (x + y) * self.hh - z
        return [(cx, cy - self.hh), (cx + self.hw, cy), (cx, cy + self.hh), (cx - self.hw, cy)]

    def block(self, d: ImageDraw.ImageDraw, x, y, height, top, outline=None):
        """Draw a box of `height` px standing on cell (x, y)."""
        top_pts = self.corners(x, y, height)
        if height > 0:
            base = self.corners(x, y, 0)
            # left face: W -> S corners, right face: S -> E corners
            d.polygon([top_pts[3], top_pts[2], base[2], base[3]], fill=shade(top, 0.62))
            d.polygon([top_pts[2], top_pts[1], base[1], base[2]], fill=shade(top, 0.78))
        d.polygon(top_pts, fill=top, outline=outline)


def draw_board(img, r: IsoRenderer, grid: Grid, seen: dict, path_cells: dict,
               color, start, goal):
    d = ImageDraw.Draw(img)
    n = grid.width
    for s in range(2 * n - 1):  # back-to-front
        for x in range(max(0, s - n + 1), min(n, s + 1)):
            y = s - x
            c = (x, y)
            if c in grid.walls:
                r.block(d, x, y, r.wall_h, WALL)
            elif c == start:
                r.block(d, x, y, r.t * 0.35, START)
            elif c == goal:
                r.block(d, x, y, r.t * 0.35, GOAL)
            elif c in path_cells:
                rise = path_cells[c]  # 0..1
                r.block(d, x, y, 4 + rise * r.t * 0.3, mix(color, PAPER, 0.35 + 0.65 * rise))
            elif c in seen:
                age = seen[c]  # 0 = just expanded -> brighter, taller
                fresh = max(0.0, 1 - age / 10)
                top = mix(mix(color, FLOOR, 0.12), PAPER, 0.55 * fresh)
                r.block(d, x, y, r.t * (0.08 + 0.12 * fresh), top)
            else:
                r.block(d, x, y, 0, FLOOR)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--size", type=int, default=29, help="odd maze size")
    ap.add_argument("--speed", type=int, default=2, help="expansions per frame")
    ap.add_argument("--out", default="media/maze_race_3d.mp4")
    args = ap.parse_args()

    n = args.size | 1
    grid = make_maze(n, args.seed)
    start, goal = (1, 1), (n - 2, n - 2)
    res = {"Dijkstra": dijkstra(grid, start, goal),
           "A*": astar(grid, start, goal, h=manhattan)}
    colors = {"Dijkstra": DIJ, "A*": AST}

    tile = int(880 / n) // 2 * 2
    board_h = n * tile / 2
    oy = 300 + tile / 4
    origins = {"Dijkstra": (480, oy), "A*": (1440, oy)}
    rends = {k: IsoRenderer(n, origins[k], tile) for k in res}

    f_title, f_big, f_lab, f_small = font(46, "bold"), font(64, "bold"), font(30, "bold"), font(26)
    vw = VideoWriter(args.out, (W, H), fps=30)

    longest = max(r.nodes_expanded for r in res.values())
    search_frames = -(-longest // args.speed)
    path_frames = 30
    hold = 75
    total = search_frames + path_frames + hold

    finish = {k: -(-r.nodes_expanded // args.speed) for k, r in res.items()}

    intro = 20
    for f in range(-intro, total):
        img = Image.new("RGB", (W, H), INK)
        d = ImageDraw.Draw(img)
        d.text((W // 2, 100), "Same maze. Same goal. Who looks at less?", font=f_title,
               fill=PAPER, anchor="mm")
        for k, r in res.items():
            k_steps = max(0, min(r.nodes_expanded, (f + 1) * args.speed))
            seen = {c: (k_steps - i) / args.speed for i, c in enumerate(r.expanded[:k_steps])}
            path_cells = {}
            done_at = finish[k]
            if f >= done_at and k_steps:
                t = (f - done_at) / path_frames
                shown = int(len(r.path) * min(1.0, t * 1.4))
                extra = max(0.0, t * 1.4 - 1) * 10
                for i, c in enumerate(r.path[:shown]):
                    path_cells[c] = min(1.0, (shown - i) / 6 + extra)
            draw_board(img, rends[k], grid, seen, path_cells, colors[k], start, goal)
            cx = origins[k][0]
            d.text((cx, 215), k, font=f_lab, fill=colors[k], anchor="mm")
            base_y = oy + board_h + tile * 0.6 + 40
            d.text((cx, base_y), f"{k_steps}", font=f_big, fill=colors[k], anchor="mm")
            status = "cells explored" if f < done_at or not k_steps else f"cells explored · path {len(r.path) - 1} steps"
            d.text((cx, base_y + 56), status, font=f_small, fill=SOFT, anchor="mm")
        d.line([(W // 2, 170), (W // 2, H - 60)], fill=(40, 50, 70), width=2)
        vw.write(img)

    gif = args.out.rsplit(".", 1)[0] + ".gif"
    vw.close(gif_path=gif)
    for k, r in res.items():
        print(f"{k:<9} expanded {r.nodes_expanded:>4}   path {len(r.path) - 1} steps")
    print("wrote", args.out, "and", gif)


if __name__ == "__main__":
    main()
