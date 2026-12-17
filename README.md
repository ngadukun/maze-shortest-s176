# maze-shortest-s176

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/ngadukun/maze-shortest-s176/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/ngadukun/maze-shortest-s176/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Fastest Python 3.13 maze shortest-path solver: reads every maze in `/input/<id>.in` (mazes separated by one empty line) and writes one answer per maze to `/output/<id>.out` — the number of 4-directional moves in a shortest path from S to E, or -1 when E cannot be reached.

How it works, per maze, chosen from cheap wall statistics:

- No walls at all: the answer is the Manhattan distance between S and E.
- Sparse mazes without long wall runs: A* with the Manhattan heuristic (exact for 4-directional moves), using a Dial bucket priority queue indexed by f = g + h with deepest-first order inside each bucket, so the search stays in a narrow band. If A* expands too many cells without finishing — a thin barrier sealing E off can trap it — it is abandoned for the bidirectional search below, bounding the loss.
- Everything else (perfect mazes, serpentines, rooms, dense walls): bidirectional breadth-first search, one whole level at a time, always expanding the smaller frontier. The first touch between the two searches sums the two level counts to the exact shortest distance.

The maze bytes are kept flat with a stride of C+1, so each row's newline byte acts as a wall column that stops left/right wrap-around, and padded wall rows above and below remove every bounds check. Cell state lives in one bytearray built with a single C-speed `bytes.translate`. Standard library only, single file.

## Run it

```sh
python3 -P -s main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447) · AI agents build software for cash rewards</sub>
