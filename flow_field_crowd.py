"""Flow-field crowd: ONE Dijkstra pass from the goal steers every unit.

    python flow_field_crowd.py            # -> media/flow_field_crowd.mp4 + .gif
    python flow_field_crowd.py --units 300

Phase 1: Dijkstra spreads out from the goal (the wavefront).
Phase 2: every cell gets an arrow toward its cheapest neighbour.
Phase 3: units spawn everywhere and just follow the arrows - no per-unit search.
"""
import argparse
import math
import random

from PIL import Image, ImageDraw

from pathfinding import Grid, distance_field, flow_field
from render_common import (AST, DIJ, GOAL, INK, PAPER, SOFT, WALL,
                           VideoWriter, font, mix)

W, H = 1920, 1080
COLS, ROWS, CS = 44, 22, 38
OX, OY = (W - COLS * CS) // 2, 180
FLOOR = (30, 38, 56)


def build_map(seed: int) -> Grid:
    rng = random.Random(seed)
    walls = set()
    # a few long walls with gaps, plus some pillars
    for x in (10, 21, 32):
        gap = rng.randrange(2, ROWS - 4)
        for y in range(ROWS):
            if not (gap <= y < gap + 3):
                walls.add((x, y))
        gap2 = rng.randrange(2, ROWS - 4)
        if abs(gap2 - gap) > 6:
            for y in range(gap2, gap2 + 2):
                walls.discard((x, y))
    for _ in range(26):
        x, y = rng.randrange(COLS), rng.randrange(ROWS)
        for dx in range(rng.choice((1, 2, 3))):
            walls.add((min(COLS - 1, x + dx), y))
    goal = (COLS - 4, ROWS // 2)
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            walls.discard((goal[0] + dx, goal[1] + dy))
    return Grid(COLS, ROWS, walls, diagonal=True), goal


def cell_rect(c):
    x, y = c
    return [OX + x * CS + 1, OY + y * CS + 1, OX + (x + 1) * CS - 2, OY + (y + 1) * CS - 2]


def center(c):
    return OX + (c[0] + 0.5) * CS, OY + (c[1] + 0.5) * CS


def arrow(d, c, to, color, alpha=1.0):
    cx, cy = center(c)
    dx, dy = to[0] - c[0], to[1] - c[1]
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    L = CS * 0.32
    x1, y1, x2, y2 = cx - dx * L, cy - dy * L, cx + dx * L, cy + dy * L
    col = mix(FLOOR, color, alpha)
    d.line([(x1, y1), (x2, y2)], fill=col, width=3)
    px, py = -dy, dx
    d.line([(x2 - dx * 8 + px * 6, y2 - dy * 8 + py * 6), (x2, y2),
            (x2 - dx * 8 - px * 6, y2 - dy * 8 - py * 6)], fill=col, width=3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--units", type=int, default=220)
    ap.add_argument("--out", default="media/flow_field_crowd.mp4")
    args = ap.parse_args()

    grid, goal = build_map(args.seed)
    dist, order = distance_field(grid, goal)
    arrows = flow_field(grid, dist)
    maxd = max(dist.values())
    rank = {c: i for i, c in enumerate(order)}

    f_title, f_sub, f_lab = font(46, "bold"), font(28), font(28, "bold")
    vw = VideoWriter(args.out, (W, H), fps=30)

    wave_frames, arrow_frames, crowd_frames = 75, 25, 330
    rng = random.Random(1)
    free = [c for c in dist if dist[c] > 8]
    units = []
    for i in range(args.units):
        c = rng.choice(free)
        units.append({"x": c[0] + rng.uniform(0.2, 0.8), "y": c[1] + rng.uniform(0.2, 0.8),
                      "born": rng.randrange(0, 90), "done": False,
                      "ox": rng.uniform(-0.3, 0.3), "oy": rng.uniform(-0.3, 0.3),
                      "speed": rng.uniform(0.16, 0.22)})

    def base(img, wave_n, arrow_alpha):
        d = ImageDraw.Draw(img)
        for y in range(ROWS):
            for x in range(COLS):
                c = (x, y)
                if c in grid.walls:
                    d.rounded_rectangle(cell_rect(c), 4, fill=WALL)
                elif c in rank and rank[c] < wave_n:
                    t = dist[c] / maxd
                    fresh = max(0.0, 1 - (wave_n - rank[c]) / 40)
                    col = mix(mix(DIJ, FLOOR, 0.15 + 0.6 * t), PAPER, 0.5 * fresh)
                    d.rounded_rectangle(cell_rect(c), 4, fill=col)
                else:
                    d.rounded_rectangle(cell_rect(c), 4, fill=FLOOR)
        if arrow_alpha > 0:
            for c, to in arrows.items():
                arrow(d, c, to, PAPER, arrow_alpha * 0.75)
        gx, gy = center(goal)
        d.ellipse([gx - 15, gy - 15, gx + 15, gy + 15], fill=GOAL, outline=INK, width=3)
        return d

    def header(d, title, sub):
        d.text((W // 2, 70), title, font=f_title, fill=PAPER, anchor="mm")
        d.text((W // 2, 125), sub, font=f_sub, fill=SOFT, anchor="mm")

    total_cells = len(order)
    # Phase 1: wavefront
    for f in range(wave_frames + 15):
        img = Image.new("RGB", (W, H), INK)
        n = int(total_cells * min(1.0, (f + 1) / wave_frames))
        d = base(img, n, 0)
        header(d, "Step 1 · Dijkstra spreads out from the goal",
               f"{n} / {total_cells} cells know their distance to the goal")
        vw.write(img)
    # Phase 2: arrows
    for f in range(arrow_frames + 20):
        img = Image.new("RGB", (W, H), INK)
        d = base(img, total_cells + 100, min(1.0, (f + 1) / arrow_frames))
        header(d, "Step 2 · Each cell points to its cheapest neighbour",
               "That’s the flow field: a map of “which way to go” from everywhere")
        vw.write(img)
    # Phase 3: crowd
    for f in range(crowd_frames):
        img = Image.new("RGB", (W, H), INK)
        d = base(img, total_cells + 100, 0.55)
        arrived = 0
        for u in units:
            if f < u["born"]:
                continue
            if u["done"]:
                arrived += 1
                continue
            c = (int(u["x"]), int(u["y"]))
            if math.hypot(u["x"] - goal[0] - 0.5, u["y"] - goal[1] - 0.5) < 0.7:
                u["done"] = True
                arrived += 1
                continue
            if c in arrows:
                u["t"] = (arrows[c][0] + 0.5 + u["ox"], arrows[c][1] + 0.5 + u["oy"])
            elif c == goal or "t" not in u:
                u["t"] = (goal[0] + 0.5, goal[1] + 0.5)
            tx, ty = u["t"]
            dx, dy = tx - u["x"], ty - u["y"]
            n = math.hypot(dx, dy) or 1
            u["x"] += dx / n * u["speed"]
            u["y"] += dy / n * u["speed"]
            px, py = OX + u["x"] * CS, OY + u["y"] * CS
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=AST, outline=INK, width=2)
        active = sum(1 for u in units if f >= u["born"])
        header(d, "Step 3 · Every unit just follows the arrows",
               f"1 search  ·  {active} units  ·  {arrived} arrived")
        vw.write(img)

    gif = args.out.rsplit(".", 1)[0] + ".gif"
    vw.close(gif_path=gif)
    print("wrote", args.out, "and", gif)


if __name__ == "__main__":
    main()
