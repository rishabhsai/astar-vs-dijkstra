"""Compare Dijkstra, A*, and weighted A* on every map.

    python benchmark.py
"""
import time

from maps import ALL
from pathfinding import Grid, astar, dijkstra, manhattan, octile


def run(name, text, diagonal=False):
    grid, s, g = Grid.from_ascii(text, diagonal=diagonal)
    h = octile if diagonal else manhattan
    algos = [
        ("Dijkstra", lambda: dijkstra(grid, s, g)),
        ("A*", lambda: astar(grid, s, g, h=h)),
        ("Weighted A* (w=2)", lambda: astar(grid, s, g, h=h, weight=2.0)),
    ]
    rows = []
    for label, fn in algos:
        t0 = time.perf_counter()
        for _ in range(50):
            r = fn()
        ms = (time.perf_counter() - t0) / 50 * 1000
        rows.append((label, r.nodes_expanded, r.cost, ms))
    return rows


if __name__ == "__main__":
    for diagonal in (False, True):
        moves = "8-way" if diagonal else "4-way"
        print(f"\n=== {moves} movement ===")
        print(f"{'map':<9} {'algorithm':<18} {'expanded':>8} {'path cost':>10} {'time (ms)':>10}")
        for name, text in ALL.items():
            for label, n, cost, ms in run(name, text, diagonal):
                print(f"{name:<9} {label:<18} {n:>8} {cost:>10.2f} {ms:>10.3f}")


def maze_survey(n_mazes=100, size=29):
    """A* vs Dijkstra over many random mazes (same generator as maze_race_3d.py)."""
    import statistics
    from maze_race_3d import make_maze
    ratios = []
    for seed in range(n_mazes):
        g = make_maze(size, seed)
        s, t = (1, 1), (size - 2, size - 2)
        d, a = dijkstra(g, s, t), astar(g, s, t)
        assert abs(d.cost - a.cost) < 1e-9, "A* with an admissible h must match Dijkstra's cost"
        ratios.append(a.nodes_expanded / d.nodes_expanded)
    print(f"\n=== {n_mazes} random {size}x{size} mazes ===")
    print(f"A* expanded a median of {statistics.median(ratios):.0%} of the cells Dijkstra did "
          f"(range {min(ratios):.0%}-{max(ratios):.0%}); path cost identical every time.")


if __name__ == "__main__":
    maze_survey()
