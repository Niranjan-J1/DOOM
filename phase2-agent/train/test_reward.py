"""Bucket 2.8: try to cheat the shaped reward with scripted agents.

  spin        turn in place                 -> progress ~ 0
  backforth   1 s forward, 1 s back, repeat -> progress ~ net displacement only (loops pay 0)
  random      random buttons (baseline)     -> near 0
  suicide     console "kill"                -> death -10, no shaping bonus on the final tic
  oracle      walk downhill on the distance map ("greedy on V*") -> large progress, maybe exit

Run on a compute node:  srun --time=0:15:00 python test_reward.py
"""
import math
import time

import numpy as np
import vizdoom as vzd

import os

import env as env_mod
import mapgrid
import reward as reward_mod

F, B, TL, TR, USE, RUN = 1, 2, 4, 8, 128, 256


def run(e, name, policy, tics):
    e.reset()
    d0 = e.shaper.prev
    tot = {"progress": 0.0, "exit": 0.0, "death": 0.0, "time": 0.0}
    ret, why, t = 0.0, "running", 0
    t0 = time.time()
    for t in range(tics):
        _, r, term, trunc, info = e.step(policy(t, e))
        ret += r
        for k, v in info["parts"].items():
            tot[k] += v
        if term or trunc:
            why = "EXIT" if info["exited"] else "died" if info["dead"] else "timeout"
            break
    dt = time.time() - t0
    d1 = e.shaper.prev
    print(f"{name:<10} {t + 1:>5} tics  return {ret:8.3f} | progress {tot['progress']:8.3f} "
          f"exit {tot['exit']:5.1f} death {tot['death']:6.1f} time {tot['time']:7.3f} | "
          f"dist {d0:6.0f} -> {d1:6.0f}  ({why}, {(t + 1) / dt:.0f} tics/s)")
    return tot, ret, why, d0, d1


def main():
    e = env_mod.DoomEnv(seed=0, game_variables=[vzd.GameVariable.ANGLE])
    rng = np.random.default_rng(0)
    dm = e.shaper.dmap
    results = {}

    results["spin"] = run(e, "spin", lambda t, e: TR, 2000)
    results["backforth"] = run(e, "backforth", lambda t, e: F if (t // 35) % 2 == 0 else B, 2000)
    results["random"] = run(e, "random", lambda t, e: int(rng.integers(0, 512)), 2000)

    def suicide(t, e):
        if t == 5:
            e.game.send_game_command("kill")
        return 0
    results["suicide"] = run(e, "suicide", suicide, 200)

    trace = []

    def oracle(t, e):
        """Face the steepest-descent direction of the distance map, run + use."""
        s = e.game.get_state()
        if s is None:
            return 0
        x, y, ang = s.game_variables
        if t % 5 == 0:
            trace.append((x, y))
        cx, cy = dm.cell(x, y)
        best, bd = None, None
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                X, Y = cx + dx, cy + dy
                if (dx or dy) and 0 <= X < dm.w and 0 <= Y < dm.h:
                    d = dm.dist[Y * dm.w + X]
                    if d >= 0 and (bd is None or d < bd):
                        best, bd = (dx, dy), d
        if best is None:
            return F | RUN | (USE if t % 16 == 0 else 0)
        want = math.degrees(math.atan2(best[1], best[0]))
        err = (want - ang + 180) % 360 - 180
        # Tap USE (every 16 tics), don't hold it: Doom only acts on a USE *press*
        # (up -> down). Held from the start, the one press happened at the spawn and
        # the oracle stalled at the first door (Bucket 2.8).
        act = RUN | (USE if t % 16 == 0 else 0)
        if err > 10:
            act |= TL
        elif err < -10:
            act |= TR
        if abs(err) < 45:
            act |= F
        return act
    results["oracle"] = run(e, "oracle", oracle, 10500)
    e.close()

    # Draw the oracle's path on the distance map (cyan trail, magenta = where it ended)
    map_dir = reward_mod.default_map_dir()
    _, m, exits, start = mapgrid.build(env_mod.IWAD)
    png = os.path.join(map_dir, "oracle_trace.png")
    mapgrid.save_png(png, dm, m, exits, start, trace=trace)
    if trace:
        print(f"oracle ended at ({trace[-1][0]:.0f}, {trace[-1][1]:.0f}); trail -> {png}")

    # ---- verdicts
    sp, bf, rd, su, orc = (results[k] for k in ["spin", "backforth", "random", "suicide", "oracle"])
    checks = [
        ("spin earns ~0 progress", abs(sp[0]["progress"]) < 0.5),
        ("back-and-forth earns only its net displacement (loops pay 0)",
         abs(bf[0]["progress"] - (bf[3] - bf[4]) / reward_mod.PROGRESS_SCALE) < 0.01),
        ("suicide: died, death -10, no hidden bonus",
         su[2] == "died" and abs(su[0]["death"] + 10) < 1e-9 and abs(su[0]["progress"]) < 0.5),
        ("oracle makes clear progress", orc[0]["progress"] > 5),
        ("random stays small", abs(rd[0]["progress"]) < 5),
    ]
    print()
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print("\nRESULT:", "PASS" if all(ok for _, ok in checks) else "FAIL")


if __name__ == "__main__":
    main()
