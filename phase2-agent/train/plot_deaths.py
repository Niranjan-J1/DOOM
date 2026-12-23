"""Bucket 2.9: where do episodes end? Marks recent episode end points on the
E1M1 distance map and prints how far from the exit the agent dies.

Usage:  python plot_deaths.py <run-dir> [--last 1000]   -> <run-dir>/deaths.png
  red = died, white = timeout, green = exit; green square = spawn, red line = exit switch
"""
import argparse
import csv
import os

import mapgrid
import reward as reward_mod

COLORS = {"death": (255, 40, 40), "timeout": (255, 255, 255), "exit": (0, 255, 0)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--last", type=int, default=1000, help="most recent N episodes")
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(open(os.path.join(a.run_dir, "episodes.csv")))
            if r.get("x")]
    rows = rows[-a.last:]
    if not rows:
        raise SystemExit("no episodes with end positions yet (needs the 2.9 logging)")
    kind = lambda r: "exit" if r["exit"] == "1" else "death" if r["death"] == "1" else "timeout"

    dmap = mapgrid.load(reward_mod.default_map_dir())
    data = os.environ.get("NSPIRE_DOOM_DATA", "/mnt/wato-drive2/niran12/nspire-doom")
    iwad = os.environ.get("IWAD", os.path.join(data, "wads", "doom1.wad"))
    _, m, exits, start = mapgrid.build(iwad)
    pts = [(float(r["x"]), float(r["y"]), COLORS[kind(r)]) for r in rows]
    out = os.path.join(a.run_dir, "deaths.png")
    mapgrid.save_png(out, dmap, m, exits, start, points=pts)

    counts = {k: sum(kind(r) == k for r in rows) for k in COLORS}
    print(f"last {len(rows)} episodes: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    deaths = [float(r["dist"]) for r in rows if kind(r) == "death" and r["dist"]]
    if deaths:
        print("deaths by walking distance to the exit (units):")
        top = max(deaths)
        for lo in range(0, int(top) + 250, 250):
            n = sum(lo <= d < lo + 250 for d in deaths)
            if n:
                print(f"  {lo:>5}-{lo + 250:<5} {'#' * max(1, round(60 * n / len(deaths)))} {n}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
