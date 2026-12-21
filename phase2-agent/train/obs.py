"""Agent observation (D-012): 320x200 palette-index frame -> 64x40 uint8 grayscale.

Integer-for-integer copy of phase2-agent/device/ndoom/source/agent_obs.c, so a
frame trained on here equals what the calculator computes from the same pixels:
  luma  = (77*R + 150*G + 29*B) >> 8          per palette entry (BT.601)
  obs   = (sum of 25 lumas * 41) >> 10        per 5x5 block (~ mean)
"""
import struct

import numpy as np

SRC_W, SRC_H = 320, 200
OBS_W, OBS_H = 64, 40
BLOCK = 5


def read_playpal(wad_path):
    """Return the base palette (PLAYPAL palette 0) as a (256, 3) uint8 array."""
    with open(wad_path, "rb") as f:
        data = f.read()
    _, count, dir_off = struct.unpack("<4sii", data[:12])
    for i in range(count):
        pos, size, raw = struct.unpack("<ii8s", data[dir_off + 16 * i: dir_off + 16 * i + 16])
        if raw.rstrip(b"\0") == b"PLAYPAL":
            return np.frombuffer(data, np.uint8, 768, pos).reshape(256, 3).copy()
    raise ValueError(f"no PLAYPAL lump in {wad_path}")


def luma_table(palette):
    """Palette index -> luma 0..255, same formula as agent_obs_init()."""
    p = palette.astype(np.uint32)
    return ((77 * p[:, 0] + 150 * p[:, 1] + 29 * p[:, 2]) >> 8).astype(np.uint8)


def downsample(frame, lut):
    """(200, 320) uint8 palette indices -> (40, 64) uint8 grayscale."""
    assert frame.shape == (SRC_H, SRC_W) and frame.dtype == np.uint8, frame.shape
    luma = lut[frame].astype(np.uint32)
    sums = luma.reshape(OBS_H, BLOCK, OBS_W, BLOCK).sum(axis=(1, 3))
    return ((sums * 41) >> 10).astype(np.uint8)
