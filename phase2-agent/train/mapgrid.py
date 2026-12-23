"""Bucket 2.7: walking-distance map of E1M1 (D-016). Standard library only.

Lays a 16-unit grid over the map and computes, for every reachable cell, the
shortest *walking* distance to the exit switch: Dijkstra with 8 neighbours,
run once from the exit over reversed edges (movement in Doom is not always
reversible: you can drop off a ledge but only step up 24 units).

Used for the shaped reward (Bucket 2.8):  reward = Phi(s') - Phi(s),
Phi = -distance_to_exit. Only the PC-side reward uses this; the agent never sees it.

Usage:  python mapgrid.py [wad] [out_dir]
Writes  e1m1_distance.png (top-down picture) and e1m1_dist.bin + e1m1_dist.json
(the grid, loaded by load()).
"""
import heapq
import json
import math
import os
import struct
import sys
import zlib

CELL = 16            # grid spacing in map units (player radius is 16)
STEP_UP = 24         # max step-up (vanilla Doom)
PLAYER_H = 56        # player height: minimum headroom
RADIUS = 16          # player radius: grid points closer than this to a solid wall
                     # are off-limits (the player's body can't be there; 2.8 oracle got stuck)
EXIT_SPECIALS = {11, 51, 52, 124, 197}     # exit switch/line types (11 = E1M1's)
# Door specials: sectors behind these lines are treated as open (agent can USE them).
DOOR_SPECIALS = {1, 26, 27, 28, 31, 32, 33, 34, 117, 118}
# Remote door/lift/floor triggers: the *tagged* sectors are treated as open/lowerable.
REMOTE_SPECIALS = {2, 16, 29, 42, 50, 61, 63, 75, 76, 86, 90, 103, 105, 106, 107, 108, 109,
                   110, 111, 112, 113, 114, 115, 116, 10, 21, 62, 88, 120, 121, 122, 123,
                   23, 38, 60, 82, 84, 36, 37, 70, 71, 98, 102, 19, 45, 83}
ML_BLOCKING = 0x0001
# Solid decorations (vanilla Doom thing type -> radius). Monsters are ignored: they
# move and die. Only things placed on skill 1-2 (THINGS flag 0x1) count.
SOLID_THINGS = {2035: 10, 70: 10,                       # barrels (2035 can be shot)
                2028: 16, 48: 16, 30: 16, 31: 16, 32: 16, 33: 16, 35: 16, 36: 16, 37: 16,
                25: 16, 26: 16, 27: 16, 28: 16, 29: 16, 41: 16, 42: 16, 43: 16, 44: 16,
                45: 16, 46: 16, 47: 16, 54: 32, 55: 16, 56: 16, 57: 16, 85: 16, 86: 16}
SKILL_EASY = 0x0001


# ---------------------------------------------------------------- WAD parsing
def read_map(wad_path, name="E1M1"):
    data = open(wad_path, "rb").read()
    _, count, off = struct.unpack("<4sii", data[:12])
    dirs = [struct.unpack("<ii8s", data[off + 16 * i: off + 16 * i + 16]) for i in range(count)]
    names = [d[2].rstrip(b"\0").decode("ascii", "replace") for d in dirs]
    i = names.index(name)
    lump = {}
    for j in range(i + 1, i + 11):
        pos, size, _ = dirs[j]
        lump[names[j]] = data[pos:pos + size]

    def rows(raw, fmt):
        s = struct.Struct(fmt)
        return [s.unpack_from(raw, k) for k in range(0, len(raw) - s.size + 1, s.size)]

    m = {
        "verts": rows(lump["VERTEXES"], "<hh"),
        "lines": rows(lump["LINEDEFS"], "<HHHHHHH"),     # v1 v2 flags special tag right left
        "sides": [(r[5],) for r in rows(lump["SIDEDEFS"], "<hh8s8s8sh")],  # sector
        "sectors": rows(lump["SECTORS"], "<hh8s8sHHH"),  # floor ceil ftex ctex light special tag
        "things": rows(lump["THINGS"], "<hhhhh"),        # x y angle type flags
        "segs": rows(lump["SEGS"], "<HHhHhh"),           # v1 v2 angle line side offset
        "ssectors": rows(lump["SSECTORS"], "<HH"),       # count first
        "nodes": rows(lump["NODES"], "<hhhh8hHH"),       # x y dx dy bbox*8 right left
    }
    return m


def sector_of_point(m, x, y):
    """Walk the BSP tree like R_PointInSubsector; return the sector index."""
    n = len(m["nodes"]) - 1
    while not (n & 0x8000):
        node = m["nodes"][n]
        nx, ny, ndx, ndy = node[0:4]
        left = ndy * (x - nx)
        right = (y - ny) * ndx
        n = node[12] if right < left else node[13]   # front (right) child / back (left)
    ss = m["ssectors"][n & 0x7FFF]
    seg = m["segs"][ss[1]]
    line = m["lines"][seg[3]]
    side = line[5] if seg[4] == 0 else line[6]
    return m["sides"][side][0]


# ---------------------------------------------------------------- geometry
def _ccw(ax, ay, bx, by, cx, cy):
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def point_seg_dist(px, py, a, b):
    ax, ay = a; bx, by = b
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def segments_cross(p1, p2, q1, q2):
    d1 = _ccw(*q1, *q2, *p1)
    d2 = _ccw(*q1, *q2, *p2)
    d3 = _ccw(*p1, *p2, *q1)
    d4 = _ccw(*p1, *p2, *q2)
    # Touching counts as crossing (a point exactly on a wall must not slip through);
    # fully collinear segments don't block.
    if d1 == 0 and d2 == 0:
        return False
    return d1 * d2 <= 0 and d3 * d4 <= 0


class DistanceMap:
    def __init__(self, x0, y0, w, h, dist):
        self.x0, self.y0, self.w, self.h, self.dist = x0, y0, w, h, dist

    def cell(self, x, y):
        cx = int(round((x - self.x0) / CELL))
        cy = int(round((y - self.y0) / CELL))
        return cx, cy

    def lookup(self, x, y):
        """Walking distance to the exit from map position (x, y); None if unreachable.
        Falls back to the nearest reachable cell within 2 cells (wall-hugging positions)."""
        cx, cy = self.cell(x, y)
        best = None
        for r in range(3):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) != r:
                        continue
                    X, Y = cx + dx, cy + dy
                    if 0 <= X < self.w and 0 <= Y < self.h:
                        d = self.dist[Y * self.w + X]
                        if d >= 0 and (best is None or d < best):
                            best = d
            if best is not None:
                return best
        return None


def build(wad_path, name="E1M1"):
    m = read_map(wad_path, name)
    V, L, S, SEC = m["verts"], m["lines"], m["sides"], m["sectors"]

    # Which sectors count as "open": doors (behind door lines) and remotely moved sectors.
    open_sectors = set()
    for v1, v2, flags, special, tag, right, left in L:
        if special in DOOR_SPECIALS and left != 0xFFFF:
            open_sectors.add(S[left][0])
        if special in REMOTE_SPECIALS and tag:
            open_sectors.update(i for i, s in enumerate(SEC) if s[6] == tag)

    def heights(sec):
        floor, ceil = SEC[sec][0], SEC[sec][1]
        if sec in open_sectors:
            ceil = max(ceil, floor + 128)     # opened door / lowered lift: plenty of headroom
        return floor, ceil

    # Lines that block movement outright: one-sided or flagged impassable.
    blockers = [((V[l[0]]), (V[l[1]])) for l in L if l[6] == 0xFFFF or (l[2] & ML_BLOCKING)]
    # Spatial hash of blockers in 128-unit bins
    BIN = 128
    bins = {}
    for k, (a, b) in enumerate(blockers):
        for bx in range(min(a[0], b[0]) // BIN, max(a[0], b[0]) // BIN + 1):
            for by in range(min(a[1], b[1]) // BIN, max(a[1], b[1]) // BIN + 1):
                bins.setdefault((bx, by), []).append(k)

    xs = [v[0] for v in V]; ys = [v[1] for v in V]
    # Grid offset off the 8/16-unit lattice that Doom's walls sit on (so no
    # grid point lies exactly on a wall line).
    x0, y0 = min(xs) + 5.3, min(ys) + 5.3
    w = int((max(xs) - x0) // CELL) + 1
    h = int((max(ys) - y0) // CELL) + 1
    pos = lambda cx, cy: (x0 + cx * CELL, y0 + cy * CELL)
    sec = [sector_of_point(m, *pos(i % w, i // w)) for i in range(w * h)]

    solid = [(t[0], t[1], SOLID_THINGS[t[3]]) for t in m["things"]
             if t[3] in SOLID_THINGS and (t[4] & SKILL_EASY)]

    def has_clearance(i):
        px, py = pos(i % w, i // w)
        for tx, ty, tr in solid:
            if abs(px - tx) < RADIUS + tr and abs(py - ty) < RADIUS + tr:
                return False                    # Doom collision boxes are square
        bx0, by0 = int(px // BIN), int(py // BIN)
        for bx in (bx0 - 1, bx0, bx0 + 1):
            for by in (by0 - 1, by0, by0 + 1):
                for k in bins.get((bx, by), ()):
                    if point_seg_dist(px, py, *blockers[k]) < RADIUS:
                        return False
        return True
    clear = [has_clearance(i) for i in range(w * h)]

    def blocked_line(p, q):
        seen = set()
        for bx in range(int(min(p[0], q[0]) // BIN), int(max(p[0], q[0]) // BIN) + 1):
            for by in range(int(min(p[1], q[1]) // BIN), int(max(p[1], q[1]) // BIN) + 1):
                for k in bins.get((bx, by), ()):
                    if k not in seen:
                        seen.add(k)
                        if segments_cross(p, q, *blockers[k]):
                            return True
        return False

    def can_move(a, b):
        """Can the player walk from cell index a to cell index b?"""
        if not clear[a] or not (clear[b] or b in source_set):
            return False
        fa, ca = heights(sec[a]); fb, cb = heights(sec[b])
        if fb - fa > STEP_UP:
            return False
        if min(ca, cb) - max(fa, fb) < PLAYER_H:
            return False
        return not blocked_line(pos(a % w, a // w), pos(b % w, b // w))

    # Exit: cells near the exit line(s), on the side the player stands (the right side).
    exits = [l for l in L if l[3] in EXIT_SPECIALS]
    assert exits, "no exit line found"
    sources = []
    for l in exits:
        (ax, ay), (bx, by) = V[l[0]], V[l[1]]
        mx, my = (ax + bx) / 2, (ay + by) / 2
        for i in range(w * h):
            px, py = pos(i % w, i // w)
            if math.hypot(px - mx, py - my) <= 48 and _ccw(ax, ay, bx, by, px, py) < 0:
                sources.append((math.hypot(px - mx, py - my), i))

    source_set = {i for _, i in sources}
    # Dijkstra from the exit over reversed edges: dist[n] = min(dist[c] + cost) if n -> c.
    INF = float("inf")
    dist = [INF] * (w * h)
    heap = []
    for d, i in sources:
        if d < dist[i]:
            dist[i] = d
            heapq.heappush(heap, (d, i))
    nbrs = [(1, 0, CELL), (-1, 0, CELL), (0, 1, CELL), (0, -1, CELL),
            (1, 1, CELL * math.sqrt(2)), (1, -1, CELL * math.sqrt(2)),
            (-1, 1, CELL * math.sqrt(2)), (-1, -1, CELL * math.sqrt(2))]
    while heap:
        d, c = heapq.heappop(heap)
        if d > dist[c]:
            continue
        cx, cy = c % w, c // w
        for dx, dy, cost in nbrs:
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < w and 0 <= ny < h:
                n = ny * w + nx
                if d + cost < dist[n] and can_move(n, c):     # n -> c (reversed)
                    dist[n] = d + cost
                    heapq.heappush(heap, (d + cost, n))

    dmap = DistanceMap(x0, y0, w, h, [(-1.0 if v == INF else v) for v in dist])
    start = next((t[0], t[1]) for t in m["things"] if t[3] == 1)
    return dmap, m, exits, start


# ---------------------------------------------------------------- save / load
def save(dmap, out_dir):
    with open(os.path.join(out_dir, "e1m1_dist.bin"), "wb") as f:
        f.write(struct.pack(f"<{len(dmap.dist)}f", *dmap.dist))
    json.dump({"x0": dmap.x0, "y0": dmap.y0, "w": dmap.w, "h": dmap.h, "cell": CELL},
              open(os.path.join(out_dir, "e1m1_dist.json"), "w"))


def load(out_dir):
    meta = json.load(open(os.path.join(out_dir, "e1m1_dist.json")))
    raw = open(os.path.join(out_dir, "e1m1_dist.bin"), "rb").read()
    dist = list(struct.unpack(f"<{meta['w'] * meta['h']}f", raw))
    return DistanceMap(meta["x0"], meta["y0"], meta["w"], meta["h"], dist)


def save_png(path, dmap, m, exits, start, scale=3, trace=None, points=None):
    w, h = dmap.w * scale, dmap.h * scale
    dmax = max(dmap.dist) or 1
    px = [[(0, 0, 0)] * w for _ in range(h)]

    def color(d):            # near exit = yellow/white, far = blue/purple
        t = d / dmax
        return (int(255 * (1 - t) ** 0.7), int(220 * (1 - t) ** 1.6), int(80 + 150 * t))

    for cy in range(dmap.h):
        for cx in range(dmap.w):
            d = dmap.dist[cy * dmap.w + cx]
            if d >= 0:
                c = color(d)
                for yy in range(scale):
                    row = px[h - 1 - (cy * scale + yy)]          # map y up = image up
                    for xx in range(scale):
                        row[cx * scale + xx] = c

    def plot_line(a, b, c):
        (ax, ay), (bx, by) = a, b
        n = int(max(abs(bx - ax), abs(by - ay)) / CELL * scale) + 1
        for k in range(n + 1):
            x = ax + (bx - ax) * k / n; y = ay + (by - ay) * k / n
            X = int((x - dmap.x0) / CELL * scale); Y = h - 1 - int((y - dmap.y0) / CELL * scale)
            if 0 <= X < w and 0 <= Y < h:
                px[Y][X] = c

    V = m["verts"]
    for l in m["lines"]:
        c = (255, 255, 255) if l[6] == 0xFFFF else (110, 110, 110)
        plot_line(V[l[0]], V[l[1]], c)
    for l in exits:
        plot_line(V[l[0]], V[l[1]], (255, 0, 0))

    def dot(x, y, c, r=4):
        X = int((x - dmap.x0) / CELL * scale); Y = h - 1 - int((y - dmap.y0) / CELL * scale)
        for yy in range(Y - r, Y + r + 1):
            for xx in range(X - r, X + r + 1):
                if 0 <= xx < w and 0 <= yy < h:
                    px[yy][xx] = c
    if trace:                                   # agent path: cyan dots, end = magenta
        for x, y in trace:
            dot(x, y, (0, 255, 255), r=1)
        dot(*trace[-1], (255, 0, 255), r=3)
    for x, y, c in points or ():                # markers, e.g. where episodes ended
        dot(x, y, c, r=2)
    dot(*start, (0, 255, 0))

    raw = b"".join(b"\0" + bytes(v for p in row for v in p) for row in px)
    chunk = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def main():
    data = os.environ.get("NSPIRE_DOOM_DATA", "/mnt/wato-drive2/niran12/nspire-doom")
    wad = sys.argv[1] if len(sys.argv) > 1 else os.path.join(data, "wads", "doom1.wad")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(data, "maps")
    os.makedirs(out, exist_ok=True)
    dmap, m, exits, start = build(wad)
    reach = sum(d >= 0 for d in dmap.dist)
    ds = dmap.lookup(*start)
    print(f"grid {dmap.w}x{dmap.h} cells of {CELL} units, reachable {reach}")
    print(f"exit lines: {len(exits)}  spawn {start}")
    print(f"walking distance spawn -> exit: {ds:.0f} units" if ds is not None
          else "SPAWN NOT CONNECTED TO EXIT")
    save(dmap, out)
    save_png(os.path.join(out, "e1m1_distance.png"), dmap, m, exits, start)
    print(f"wrote e1m1_distance.png, e1m1_dist.bin/.json to {out}")
    print("OK" if ds is not None else "FAIL")


if __name__ == "__main__":
    main()
