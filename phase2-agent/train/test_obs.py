"""Check obs.py against a literal, loop-by-loop port of agent_obs.c.

Run:  python test_obs.py      (no Doom engine needed; takes a few seconds)
"""
import numpy as np

import env as env_mod
import obs

pal = obs.read_playpal(env_mod.PWAD)
lut = obs.luma_table(pal)

# agent_obs_init(): luma per palette entry
ref_lut = [(77 * int(r) + 150 * int(g) + 29 * int(b)) >> 8 for r, g, b in pal]
assert list(lut) == ref_lut, "luma table differs"

rng = np.random.default_rng(1)
for trial in range(5):
    f = rng.integers(0, 256, (200, 320), dtype=np.uint8)
    if trial == 0:
        f[:] = int(np.argmax(lut))      # brightest colour everywhere: max-sum case
    # agent_obs_grab(): 5x5 block sum, then (sum * 41) >> 10
    ref = np.zeros((40, 64), np.uint8)
    for oy in range(40):
        for ox in range(64):
            s = sum(ref_lut[f[oy * 5 + dy, ox * 5 + dx]] for dy in range(5) for dx in range(5))
            ref[oy, ox] = (s * 41) >> 10
    assert (obs.downsample(f, lut) == ref).all(), f"frame {trial} differs"

print(f"obs.py matches agent_obs.c on 5 frames (max luma {lut.max()}) - OK")
