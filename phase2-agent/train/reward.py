"""Bucket 2.8: shaped training reward for E1M1 (D-016, D-017).

Per tic:
  progress = (dist_before - dist_after) / PROGRESS_SCALE     potential-based shaping
  exit     = +EXIT_BONUS   on the tic the exit switch is pressed
  death    = DEATH_PENALTY on the tic the player dies
  time     = TIME_PENALTY  every tic
dist = walking distance to the exit (mapgrid.py), bilinearly interpolated so a
smooth walk gives a smooth reward. Phi(s) = -dist/scale and we use the gamma=1
form Phi(s') - Phi(s), with no shaping on the final tic: loops net exactly 0
and dying earns no hidden bonus (see docs/rl-notes.md, Bucket 2.8).

PC-side only: uses the player's true position, which the agent never sees (D-008).
"""
import math
import os

import mapgrid

PROGRESS_SCALE = 100.0    # 100 map units closer = +1  (whole route ~ +47.7)
EXIT_BONUS = 50.0
DEATH_PENALTY = -10.0
TIME_PENALTY = -0.0005    # per tic; full 5-minute timeout = -5.25


class ShapedReward:
    def __init__(self, map_dir):
        self.dmap = mapgrid.load(map_dir)
        self.prev = None

    def distance(self, x, y):
        """Walking distance at (x, y): bilinear blend of the 4 surrounding grid
        points, using only the reachable ones (weights renormalised), so it stays
        smooth next to walls. Nearest reachable point if none of the 4 is."""
        m = self.dmap
        fx = (x - m.x0) / mapgrid.CELL
        fy = (y - m.y0) / mapgrid.CELL
        cx, cy = int(math.floor(fx)), int(math.floor(fy))
        if 0 <= cx < m.w - 1 and 0 <= cy < m.h - 1:
            tx, ty = fx - cx, fy - cy
            num = den = 0.0
            for dx, dy, wgt in ((0, 0, (1 - tx) * (1 - ty)), (1, 0, tx * (1 - ty)),
                                (0, 1, (1 - tx) * ty), (1, 1, tx * ty)):
                d = m.dist[(cy + dy) * m.w + cx + dx]
                if d >= 0:
                    num += wgt * d
                    den += wgt
            if den > 1e-6:
                return num / den
        return m.lookup(x, y)

    def reset(self, x, y):
        self.prev = self.distance(x, y)
        return self.prev

    def step(self, x, y, exited, dead, tics=1):
        """x, y: position after these `tics` tics (None if the episode just ended).
        Progress telescopes, so one measurement after several tics equals the sum of
        per-tic measurements; the time penalty is charged per tic.
        Returns (total, parts dict)."""
        progress = 0.0
        d = None
        if x is not None and not (exited or dead):      # no shaping on the final tic
            d = self.distance(x, y)
            if d is not None and self.prev is not None:
                progress = (self.prev - d) / PROGRESS_SCALE
            if d is not None:
                self.prev = d
        parts = {
            "progress": progress,
            "exit": EXIT_BONUS if exited else 0.0,
            "death": DEATH_PENALTY if dead else 0.0,
            "time": TIME_PENALTY * tics,
        }
        return sum(parts.values()), parts


def default_map_dir():
    data = os.environ.get("NSPIRE_DOOM_DATA", "/mnt/wato-drive2/niran12/nspire-doom")
    return os.path.join(data, "maps")
