"""Bucket 2.5 smoke test: a random agent plays E1M1 for a fixed number of tics.

Prints speed and per-episode return (the random baseline), and saves a few
frames as PNGs: the full 320x200 frame in Doom's palette, and the 64x40 agent
observation (raw and enlarged x4 for viewing).

Run on a compute node:  srun --time=0:15:00 python smoke_env.py
"""
import argparse
import os
import time

import numpy as np
from PIL import Image

import env as env_mod
import obs as obs_mod


def save_pngs(out_dir, n, frame, ob, palette):
    full = Image.fromarray(frame, "P")
    full.putpalette(palette.flatten().tolist())
    full.convert("RGB").save(os.path.join(out_dir, f"frame{n}_full.png"))
    small = Image.fromarray(ob, "L")
    small.save(os.path.join(out_dir, f"frame{n}_obs64x40.png"))
    small.resize((ob.shape[1] * 4, ob.shape[0] * 4), Image.NEAREST).save(
        os.path.join(out_dir, f"frame{n}_obs_x4.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tics", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(env_mod.DATA, "runs", "2.5"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    rng = np.random.default_rng(args.seed)
    env = env_mod.DoomEnv(seed=args.seed)
    palette = obs_mod.read_playpal(env_mod.PWAD)
    print(f"vizdoom {env_mod.vzd.__version__} | map=E1M1 skill=1 | "
          f"obs {obs_mod.OBS_W}x{obs_mod.OBS_H} | {env_mod.N_BITS} buttons")

    save_at = {1, args.tics // 2, args.tics - 1}   # tics at which to save PNGs
    saved = 0
    ob = env.reset()
    ep, ep_return, ep_tics, returns = 1, 0.0, 0, []
    t0 = time.time()
    for t in range(args.tics):
        action = int(rng.integers(0, 1 << env_mod.N_BITS))   # random 9-bit mask
        ob, reward, terminated, truncated, info = env.step(action)
        ep_return += reward
        ep_tics += 1
        if t in save_at and env.last_frame is not None and not (terminated or truncated):
            saved += 1
            save_pngs(args.out, saved, env.last_frame, ob, palette)
        if terminated or truncated:
            why = "EXIT" if info["exited"] else "died" if info["dead"] else "timeout"
            print(f"episode {ep}: {ep_tics} tics, return {ep_return:.1f} ({why})")
            returns.append(ep_return)
            ob = env.reset()
            ep, ep_return, ep_tics = ep + 1, 0.0, 0
    dt = time.time() - t0
    print(f"episode {ep} (unfinished): {ep_tics} tics, return {ep_return:.1f}")
    env.close()

    print(f"{args.tics} tics in {dt:.1f} s = {args.tics / dt:.0f} tics/s "
          f"({args.tics / dt / env_mod.TIC_RATE:.1f}x real time)")
    print(f"finished episodes: {len(returns)}, saved {saved} frame sets to {args.out}")
    print("OK")


if __name__ == "__main__":
    main()
