"""Bucket 2.6: compare calculator dumps with their ViZDoom reproductions.

For each agentdumpN.tns + vz_agentdumpN.bin pair, prints:
  - port check: obs.py on the device's own frame == the device's 64x40 obs
  - full frame: % identical palette indices, mean grayscale difference
  - 64x40 obs: mean / max difference, % of pixels within 8 levels
split into the 3D view and the status bar, with the status-bar face masked
(it animates randomly). Saves side-by-side PNGs: device | ViZDoom | difference.

Run (no Doom engine needed):  python compare_frames.py <dir with the dumps>
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

import dumpfile
import env as env_mod
import obs as obs_mod

VIEW_ROWS = 168                      # rows 0..167 = 3D view, 168..199 = status bar
FACE = (slice(168, 200), slice(143, 168))            # status-bar face box (full frame)
FACE_OBS = (slice(33, 40), slice(28, 34))            # blocks touching it (64x40)
PASS_MEAN = 8.0                      # proposed pass threshold, obs mean diff in the view


def stats(a, b, mask):
    d = np.abs(a.astype(int) - b.astype(int))[mask]
    return d.mean(), d.max(), (d <= 8).mean() * 100


def side_by_side(imgs, scale):
    ims = [Image.fromarray(i).resize((i.shape[1] * scale, i.shape[0] * scale), Image.NEAREST)
           for i in imgs]
    out = Image.new("RGB", (sum(i.width for i in ims) + 8 * (len(ims) - 1), ims[0].height), "white")
    x = 0
    for i in ims:
        out.paste(i.convert("RGB"), (x, 0))
        x += i.width + 8
    return out


def heat(diff):
    """Absolute difference as red-on-black, x4 brighter so small gaps show up."""
    r = np.clip(diff * 4, 0, 255).astype(np.uint8)
    return np.stack([r, np.zeros_like(r), np.zeros_like(r)], -1)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(env_mod.DATA, "dumps")
    pal = obs_mod.read_playpal(env_mod.PWAD)
    lut = obs_mod.luma_table(pal)
    pairs = [(p, os.path.join(src, "vz_" + os.path.basename(p).replace(".tns", ".bin")))
             for p in sorted(glob.glob(os.path.join(src, "agentdump*.tns")))]
    pairs = [(d, v) for d, v in pairs if os.path.exists(v)]
    if not pairs:
        sys.exit(f"no agentdumpN.tns + vz_agentdumpN.bin pairs in {src}")

    worst = 0.0
    for dpath, vpath in pairs:
        dev, vz = dumpfile.read(dpath), dumpfile.read(vpath)
        name = os.path.basename(dpath).replace(".tns", "")
        print(f"\n== {name}  (device tic {dev.leveltime}, vizdoom tic {vz.leveltime}, "
              f"angle {dev.angle_deg:.1f} vs {vz.angle_deg:.1f} deg)")

        port_ok = np.array_equal(obs_mod.downsample(dev.frame, lut), dev.obs)
        print(f"  port check (obs.py == agent_obs.c on device frame): {'OK' if port_ok else 'MISMATCH'}")

        full_mask = np.ones((200, 320), bool); full_mask[FACE] = False
        obs_mask = np.ones((40, 64), bool); obs_mask[FACE_OBS] = False
        dl, vl = lut[dev.frame], lut[vz.frame]
        for label, rows, orows in [("3D view", slice(0, VIEW_ROWS), slice(0, 33)),
                                   ("status bar", slice(VIEW_ROWS, 200), slice(33, 40))]:
            fm = np.zeros_like(full_mask); fm[rows] = full_mask[rows]
            om = np.zeros_like(obs_mask); om[orows] = obs_mask[orows]
            same = (dev.frame == vz.frame)[fm].mean() * 100
            fmean, _, _ = stats(dl, vl, fm)
            omean, omax, within = stats(dev.obs, vz.obs, om)
            print(f"  {label:<10}  full: {same:5.1f}% identical, mean diff {fmean:5.1f}"
                  f"   | 64x40: mean {omean:5.1f}, max {omax:3d}, {within:5.1f}% within 8")
            if label == "3D view":
                worst = max(worst, omean)

        rgb = lambda f: pal[f]
        side_by_side([rgb(dev.frame), rgb(vz.frame), heat(np.abs(dl.astype(int) - vl))], 2) \
            .save(os.path.join(src, f"cmp_{name}_full.png"))
        side_by_side([dev.obs, vz.obs, heat(np.abs(dev.obs.astype(int) - vz.obs))], 6) \
            .save(os.path.join(src, f"cmp_{name}_obs.png"))

    print(f"\nWorst 3D-view obs mean diff: {worst:.1f}  (proposed pass: <= {PASS_MEAN})")
    print("RESULT:", "PASS" if worst <= PASS_MEAN else "GAP TOO BIG - look at cmp_*.png")


if __name__ == "__main__":
    main()
