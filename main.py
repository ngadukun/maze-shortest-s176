"""Fastest maze shortest-path solver.

Reads every maze in the single /input/<id>.in file (mazes separated by one
empty line) and writes one answer per maze to /output/<id>.out: the number
of 4-directional moves in a shortest path from S to E, or -1 if E cannot
be reached.

Method: bidirectional breadth-first search, one whole level at a time,
always expanding the smaller frontier.  The maze bytes are kept flat with
a stride of C+1, so each row's newline byte is a wall column that stops
left/right wrap-around, and a padded wall row above and below removes
every bounds check.  A bytearray holds the cell state (0 open, 1 wall,
2 reached from S, 3 reached from E), built with one C-speed translate.

The first time an expanding frontier touches a cell reached from the
other side, the two level counts sum to the exact shortest distance:
before that expansion the two reached balls were still disjoint, so
their radii summed to less than the answer, and one level raises the
sum by exactly one.

A maze with no wall at all is answered directly with the Manhattan
distance between S and E.

Sparse mazes (few walls, and few of them in long runs) are instead
searched with A* using the Manhattan distance to E as the heuristic,
which is exact for 4-directional moves.  Its priority queue is a Dial
bucket array indexed by f = g + h, with last-in-first-out order inside
a bucket so equal-f cells are explored deepest first; that keeps the
search in a narrow band instead of flooding the whole diamond of cells
whose f equals the answer.  Corridor mazes, where the heuristic misleads
and A* would expand most of the grid through a priority queue, keep the
bidirectional search.  As a guard, A* is abandoned for the bidirectional
search if it expands more than a twelfth of the cells without finishing,
so a sparse-looking maze that traps it (a diagonal wall line sealing E
off, say) costs only a bounded detour.
"""

import os
import sys

# Byte translation table: '.'/'S'/'E' -> 0 (open), everything else -> 1.
_TABLE = bytes(0 if b in b".SE" else 1 for b in range(256))


def _dial(st, s, e, w, cap):
    """A* from s to e over the padded byte grid st.

    Returns the exact distance, -1 if e is unreachable, or None if the
    expansion cap is hit first (the caller then falls back to BFS).
    st is only read, never written, so the fallback can reuse it.
    """
    er, ec = divmod(e, w)
    sr, sc = divmod(s, w)
    dist = [1 << 30] * len(st)
    dist[s] = 0
    h0 = abs(sr - er) + abs(sc - ec)
    buckets = [[] for _ in range(h0 + 64)]
    buckets[h0].append((s, sr, sc))
    nb = len(buckets)
    f = h0
    exp = 0
    while f < nb:
        bucket = buckets[f]
        while bucket:
            u, r, c = bucket.pop()
            h = abs(r - er) + abs(c - ec)
            g = f - h
            if g != dist[u]:
                continue
            if u == e:
                return g
            exp += 1
            if exp > cap:
                return None
            ng = g + 1
            v = u - 1
            if st[v] == 0 and ng < dist[v]:
                dist[v] = ng
                nf = ng + h + (1 if c <= ec else -1)
                if nf >= nb:
                    buckets.extend([] for _ in range(nf - nb + 64))
                    nb = len(buckets)
                buckets[nf].append((v, r, c - 1))
            v = u + 1
            if st[v] == 0 and ng < dist[v]:
                dist[v] = ng
                nf = ng + h + (1 if c >= ec else -1)
                if nf >= nb:
                    buckets.extend([] for _ in range(nf - nb + 64))
                    nb = len(buckets)
                buckets[nf].append((v, r, c + 1))
            v = u - w
            if st[v] == 0 and ng < dist[v]:
                dist[v] = ng
                nf = ng + h + (1 if r <= er else -1)
                if nf >= nb:
                    buckets.extend([] for _ in range(nf - nb + 64))
                    nb = len(buckets)
                buckets[nf].append((v, r - 1, c))
            v = u + w
            if st[v] == 0 and ng < dist[v]:
                dist[v] = ng
                nf = ng + h + (1 if r >= er else -1)
                if nf >= nb:
                    buckets.extend([] for _ in range(nf - nb + 64))
                    nb = len(buckets)
                buckets[nf].append((v, r + 1, c))
        f += 1
    return -1


def solve(chunk):
    """Shortest S->E move count for one maze given as raw bytes."""
    s = chunk.find(83)  # 'S'
    e = chunk.find(69)  # 'E'
    nl = chunk.find(10)  # first newline
    w = nl + 1 if nl >= 0 else len(chunk) + 1  # stride, newline included

    walls = chunk.count(35)  # '#'
    if walls == 0:  # open grid: Manhattan distance
        return abs(s // w - e // w) + abs(s % w - e % w)

    pad = b"#" * w
    grid = pad + chunk + b"\n" + pad
    st = bytearray(grid.translate(_TABLE))
    s += w
    e += w

    # Sparse maze without long wall runs: A* territory.  The cap bounds
    # the loss if the heuristic is trapped anyway; a nearly empty maze
    # gets a tighter cap, since there A* either walks almost straight
    # to E or is sealed off by a thin barrier it would flood against.
    if walls * 100 <= 28 * len(chunk) and chunk.count(b"##") * 100 <= 22 * walls:
        cap = max(3000, len(chunk) // 12)
        if walls * 50 < len(chunk):
            manhattan = abs((s - w) // w - (e - w) // w) + abs(s % w - e % w)
            cap = min(cap, max(3000, 6 * manhattan + 2000))
        ans = _dial(st, s, e, w, cap)
        if ans is not None:
            return ans
    st[s] = 2
    st[e] = 3
    fa = [s]
    fb = [e]
    da = 0
    db = 0

    while fa and fb:
        if len(fa) <= len(fb):
            da += 1
            nf = []
            ap = nf.append
            for u in fa:
                v = u - 1
                t = st[v]
                if t == 0:
                    st[v] = 2
                    ap(v)
                elif t == 3:
                    return da + db
                v = u + 1
                t = st[v]
                if t == 0:
                    st[v] = 2
                    ap(v)
                elif t == 3:
                    return da + db
                v = u - w
                t = st[v]
                if t == 0:
                    st[v] = 2
                    ap(v)
                elif t == 3:
                    return da + db
                v = u + w
                t = st[v]
                if t == 0:
                    st[v] = 2
                    ap(v)
                elif t == 3:
                    return da + db
            fa = nf
        else:
            db += 1
            nf = []
            ap = nf.append
            for u in fb:
                v = u - 1
                t = st[v]
                if t == 0:
                    st[v] = 3
                    ap(v)
                elif t == 2:
                    return da + db
                v = u + 1
                t = st[v]
                if t == 0:
                    st[v] = 3
                    ap(v)
                elif t == 2:
                    return da + db
                v = u - w
                t = st[v]
                if t == 0:
                    st[v] = 3
                    ap(v)
                elif t == 2:
                    return da + db
                v = u + w
                t = st[v]
                if t == 0:
                    st[v] = 3
                    ap(v)
                elif t == 2:
                    return da + db
            fb = nf
    return -1


def run(data):
    """Answer every maze in the file bytes, one line per maze."""
    return "\n".join(str(solve(chunk)) for chunk in data.rstrip(b"\n").split(b"\n\n")) + "\n"


def main():
    if os.path.isdir("/input"):
        name = os.listdir("/input")[0]
        with open("/input/" + name, "rb") as f:
            data = f.read()
        os.makedirs("/output", exist_ok=True)
        out = "/output/" + name.rsplit(".", 1)[0] + ".out"
        with open(out, "w") as f:
            f.write(run(data))
    elif os.environ.get("MAKEFUN_INPUT_DIR"):
        in_dir = os.environ["MAKEFUN_INPUT_DIR"]
        name = os.listdir(in_dir)[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        os.makedirs(out_dir, exist_ok=True)
        out = os.path.join(out_dir, name.rsplit(".", 1)[0] + ".out")
        with open(out, "w") as f:
            f.write(run(data))
    else:
        sys.stdout.write(run(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
