"""Bucket 2.9: learning curves from a run's progress.csv.

Usage:  python plot_curve.py <run-dir>      -> <run-dir>/curve.png

Panels:
  1. episode return (mean of last 100) vs the random baseline (~0)
  2. progress (shaped part; whole route ~ +48)
  3. how episodes end: exit / death / timeout rates
  4. learning health: policy entropy (starts ~2.3 = ln 10, should fall slowly)
     and approx KL per update (consistently > ~0.02 = updates too big)
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")                      # no display on the cluster
import matplotlib.pyplot as plt


def main():
    run = sys.argv[1]
    rows = list(csv.DictReader(open(os.path.join(run, "progress.csv"))))
    if not rows:
        sys.exit("progress.csv is empty")
    col = lambda k: [float(r[k]) for r in rows]
    x = [t / 1e6 for t in col("tics")]

    fig, ax = plt.subplots(2, 2, figsize=(11, 7))
    ax[0, 0].plot(x, col("ret_mean"), label="mean return (last 100 eps)")
    ax[0, 0].axhline(0, ls="--", c="gray", label="random baseline")
    ax[0, 0].set_title("Episode return")
    ax[0, 1].plot(x, col("progress_mean"), c="tab:green")
    ax[0, 1].axhline(48, ls=":", c="gray", label="whole route")
    ax[0, 1].set_title("Progress toward exit (shaped reward)")
    for k, c in [("exit_rate", "tab:green"), ("death_rate", "tab:red"),
                 ("timeout_rate", "tab:gray")]:
        ax[1, 0].plot(x, col(k), c=c, label=k.replace("_rate", ""))
    ax[1, 0].set_ylim(-0.05, 1.05)
    ax[1, 0].set_title("How episodes end")
    ax[1, 1].plot(x, col("entropy"), c="tab:purple", label="entropy")
    ax2 = ax[1, 1].twinx()
    ax2.plot(x, col("approx_kl"), c="tab:orange", alpha=0.6, label="approx KL")
    ax[1, 1].set_title("Learning health")
    for a in ax.flat:
        a.set_xlabel("million tics")
        a.legend(loc="best", fontsize=8)
    ax2.legend(loc="lower right", fontsize=8)
    last = rows[-1]
    fig.suptitle(f"{os.path.basename(run.rstrip('/'))}: {float(last['tics']) / 1e6:.1f}M tics, "
                 f"{float(last['hours']):.2f} h, {last['tics_per_s']} tics/s")
    fig.tight_layout()
    out = os.path.join(run, "curve.png")
    fig.savefig(out, dpi=100)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
