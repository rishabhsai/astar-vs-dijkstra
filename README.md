# A* vs. Dijkstra in Modern Game Pathfinding

My A-I 370 (Automated Problem Solving) final presentation at Penn State, Fall 2026.

**Guiding question:** How do modern game engines use heuristic search to improve real-time navigation?

**▶ Open the presentation:** https://rishabhsai.github.io/astar-vs-dijkstra/

The whole talk is one web page with live demos instead of slides and videos. Use the arrow keys to move, `N` for speaker notes, `F` for fullscreen.

![Dijkstra vs A* racing through the same maze](media/maze_race_3d.gif)

## The short answer

Dijkstra expands the node with the lowest cost so far, `g(n)`. A* expands the node with the lowest `f(n) = g(n) + h(n)`, where `h(n)` estimates the cost still to go. If `h` never overestimates, A* returns the same optimal path while exploring far less of the map. Set `h = 0` and A* *is* Dijkstra.

Game engines then engineer around A* in four ways:

1. **Guide** the search with a heuristic.
2. **Shrink** the graph with navmeshes and hierarchies, and give the heuristic knowledge of obstacles.
3. **Budget** the search with heuristic weights and per-frame node caps.
4. **Switch** back to Dijkstra (as a flow field) when many agents share one goal.

## What's in the presentation

| Screen | Demo |
|---|---|
| The problem | An enemy chases your mouse and re-plans about 14 times a second, with search time measured live |
| Player view vs. AI view | A level turns into a weighted graph |
| Dijkstra / A* | Step-through showing `g`, `h` and `f` in every cell |
| Head to head | Race both on four maps; draw your own walls |
| The heuristic as a dial | Drag `w` in `f = g + w·h` from Dijkstra to A* to weighted A* |
| Shrink the graph | Navmesh bake, polygon search and path smoothing |
| A smarter heuristic | A coarse map of chunks steers A* around a dead end |
| Budget the search | One search spread across several frames |
| When not to use A* | 380 units following one Dijkstra flow field |

## What's in this repo

| Path | What it is |
|---|---|
| `docs/index.html` | The presentation. One self-contained file; this is what GitHub Pages serves. |
| `docs/race/index.html` | A standalone sandbox for racing the two algorithms ([open it](https://rishabhsai.github.io/astar-vs-dijkstra/race/)). |
| `pathfinding.py` | Readable Python versions of Dijkstra, A* (with optional weight) and flow fields. |
| `maps.py` | Test maps: open field, wall, U-shaped trap, small dungeon. |
| `benchmark.py` | Prints nodes expanded, path cost and time for each algorithm, plus a 100-maze survey. |
| `maze_race_3d.py` | Renders the maze race GIF above. |
| `flow_field_crowd.py` | Renders the flow-field GIF below. |
| `media/` | The rendered MP4s and GIFs. |

## Run the Python side

```bash
pip install -r requirements.txt   # just Pillow
brew install ffmpeg               # or: apt install ffmpeg (only needed to render videos)

python benchmark.py
python maze_race_3d.py            # --seed 7 --size 31 for a different maze
python flow_field_crowd.py        # --units 300 for a bigger crowd
```

To present offline, open `docs/index.html` in a browser. It needs no server.

## Results from `benchmark.py`

4-way movement, Manhattan heuristic:

| Map | Dijkstra expanded | A* expanded | Weighted A* (w=2) | Path cost |
|---|---:|---:|---:|---:|
| Open field | 219 | 18 | 18 | 17 |
| Wall with a gap | 250 | 120 | 82 | 27 |
| U-shaped trap | 271 | 89 | 89 | 25 |
| Dungeon | 197 | 167 | 77 | 41 |

Across 100 random 29×29 mazes, A* expanded a median of 57% of the cells Dijkstra did (range 16–90%), with identical path cost every time. With 8-way movement, weighted A* on the dungeon map returns a path of cost 35.38 instead of the optimal 34.56, which shows the speed-for-optimality trade.

## Where Dijkstra still wins

![Flow field crowd](media/flow_field_crowd.gif)

A* answers one start and one goal. When hundreds of units share a destination, one Dijkstra pass backwards from the goal gives every cell an arrow to follow, and no unit has to search at all.

## Sources

- E. W. Dijkstra, "A note on two problems in connexion with graphs," 1959.
- P. Hart, N. Nilsson, B. Raphael, "A Formal Basis for the Heuristic Determination of Minimum Cost Paths," 1968.
- Unity Manual, [Inner Workings of the Navigation System](https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/manual/NavInnerWorkings.html); Scripting API, [NavMesh.pathfindingIterationsPerFrame](https://docs.unity3d.com/ScriptReference/AI.NavMesh-pathfindingIterationsPerFrame.html).
- [Recast & Detour](https://github.com/recastnavigation/recastnavigation); Unreal Engine API, `ARecastNavMesh`.
- M. Booth, [The AI Systems of Left 4 Dead](https://cdn.fastly.steamstatic.com/apps/valve/2009/ai_systems_of_l4d_mike_booth.pdf), Valve, 2009.
- Factorio [Friday Facts #317: New pathfinding algorithm](https://www.factorio.com/blog/post/fff-317), 2019.
- A. Botea, M. Müller, J. Schaeffer, "Near Optimal Hierarchical Path-Finding," 2004.
- D. Harabor, A. Grastien, "Online Graph Pruning for Pathfinding on Grid Maps," AAAI 2011.
- E. Emerson, "Crowd Pathfinding and Steering Using Flow Field Tiles," Game AI Pro, 2013.
- A. Patel, Red Blob Games, [Introduction to the A* Algorithm](https://www.redblobgames.com/pathfinding/a-star/introduction.html).

MIT licensed. Made by Rishabh Vobbilichetty.
