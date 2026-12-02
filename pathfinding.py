"""Dijkstra, A*, and flow fields on a 2D grid.

Small and dependency-free so it's easy to read alongside the slides.
Each search returns the order in which cells were expanded, so the
animation scripts can replay the search step by step.
"""
from __future__ import annotations

import heapq
import math
from collections import deque
from dataclasses import dataclass, field

Cell = tuple[int, int]  # (x, y)

SQRT2 = math.sqrt(2)


# --------------------------------------------------------------------------
# Grid
# --------------------------------------------------------------------------
@dataclass
class Grid:
    width: int
    height: int
    walls: set[Cell] = field(default_factory=set)
    diagonal: bool = False  # 4-way moves by default, 8-way if True

    @classmethod
    def from_ascii(cls, text: str, diagonal: bool = False):
        """'#' = wall, 'S' = start, 'G' = goal, anything else = floor."""
        rows = [r for r in text.strip("\n").splitlines()]
        walls, start, goal = set(), None, None
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "#":
                    walls.add((x, y))
                elif ch == "S":
                    start = (x, y)
                elif ch == "G":
                    goal = (x, y)
        grid = cls(max(len(r) for r in rows), len(rows), walls, diagonal)
        return grid, start, goal

    def passable(self, c: Cell) -> bool:
        x, y = c
        return 0 <= x < self.width and 0 <= y < self.height and c not in self.walls

    def neighbors(self, c: Cell):
        x, y = c
        steps = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if self.diagonal:
            steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
        for dx, dy in steps:
            n = (x + dx, y + dy)
            if not self.passable(n):
                continue
            if dx and dy:  # no corner-cutting through walls
                if not (self.passable((x + dx, y)) and self.passable((x, y + dy))):
                    continue
                yield n, SQRT2
            else:
                yield n, 1.0


# --------------------------------------------------------------------------
# Heuristics  h(n): estimated cost from n to the goal
# --------------------------------------------------------------------------
def zero(a: Cell, b: Cell) -> float:
    """h = 0 turns A* into Dijkstra."""
    return 0.0


def manhattan(a: Cell, b: Cell) -> float:
    """Admissible for 4-way movement."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def octile(a: Cell, b: Cell) -> float:
    """Admissible for 8-way movement with diagonal cost sqrt(2)."""
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    return max(dx, dy) + (SQRT2 - 1) * min(dx, dy)


def euclidean(a: Cell, b: Cell) -> float:
    """Straight-line distance. Always admissible, but weaker on grids."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


# --------------------------------------------------------------------------
# Search
# --------------------------------------------------------------------------
@dataclass
class Result:
    path: list[Cell]          # start .. goal (empty if unreachable)
    cost: float               # total path cost
    expanded: list[Cell]      # cells in the order they were popped/expanded
    frontier_sizes: list[int] # open-list size after each expansion

    @property
    def nodes_expanded(self) -> int:
        return len(self.expanded)


def astar(grid: Grid, start: Cell, goal: Cell, h=manhattan, weight: float = 1.0) -> Result:
    """A* search with f(n) = g(n) + weight * h(n).

    weight = 1  -> classic A* (optimal if h is admissible)
    weight > 1  -> weighted A* (faster, may return a longer path)
    h = zero    -> Dijkstra's algorithm
    Ties on f are broken toward larger g (deeper nodes), the usual trick
    that keeps A* from fanning out across equal-f cells.
    """
    g = {start: 0.0}
    parent: dict[Cell, Cell] = {}
    closed: set[Cell] = set()
    expanded: list[Cell] = []
    frontier_sizes: list[int] = []
    counter = 0  # FIFO tie-break so results are deterministic
    open_heap = [(weight * h(start, goal), 0.0, counter, start)]

    while open_heap:
        _, neg_g, _, cur = heapq.heappop(open_heap)
        if cur in closed:
            continue  # stale entry
        closed.add(cur)
        expanded.append(cur)
        if cur == goal:
            break
        for nxt, step_cost in grid.neighbors(cur):
            new_g = g[cur] + step_cost
            if new_g < g.get(nxt, math.inf):
                g[nxt] = new_g
                parent[nxt] = cur
                counter += 1
                f = new_g + weight * h(nxt, goal)
                heapq.heappush(open_heap, (f, -new_g, counter, nxt))
        frontier_sizes.append(len(open_heap))

    if goal not in g:
        return Result([], math.inf, expanded, frontier_sizes)
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    path.reverse()
    return Result(path, g[goal], expanded, frontier_sizes)


def dijkstra(grid: Grid, start: Cell, goal: Cell) -> Result:
    """Dijkstra = A* with h(n) = 0."""
    return astar(grid, start, goal, h=zero)


# --------------------------------------------------------------------------
# Flow field: one Dijkstra pass *from the goal* serves every unit
# --------------------------------------------------------------------------
def distance_field(grid: Grid, goal: Cell) -> tuple[dict[Cell, float], list[Cell]]:
    """Dijkstra outward from the goal over the whole map.
    Returns distance-to-goal for every reachable cell and the visit order."""
    dist = {goal: 0.0}
    order: list[Cell] = []
    heap = [(0.0, goal)]
    done: set[Cell] = set()
    while heap:
        d, cur = heapq.heappop(heap)
        if cur in done:
            continue
        done.add(cur)
        order.append(cur)
        for nxt, c in grid.neighbors(cur):
            if d + c < dist.get(nxt, math.inf):
                dist[nxt] = d + c
                heapq.heappush(heap, (d + c, nxt))
    return dist, order


def flow_field(grid: Grid, dist: dict[Cell, float]) -> dict[Cell, Cell]:
    """Each cell points at its cheapest neighbour: follow arrows to the goal."""
    arrows = {}
    for cell in dist:
        best = min(grid.neighbors(cell), key=lambda nc: dist.get(nc[0], math.inf), default=None)
        if best and dist.get(best[0], math.inf) < dist[cell]:
            arrows[cell] = best[0]
    return arrows
