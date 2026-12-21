"""Read/write frame dumps (Bucket 2.6). Same layout as agent_obs_dump_pending()
in phase2-agent/device/ndoom/source/agent_obs.c, so device and ViZDoom dumps
are interchangeable:

  32-byte header, little-endian:
    "ADMP", u32 leveltime, u32 gametic, i32 x, i32 y (16.16 fixed),
    u32 angle (BAM: 2^32 = 360 deg), u16 320, u16 200, u16 64, u16 40
  then 320*200 palette indices, then 64*40 observation
"""
import struct
from dataclasses import dataclass

import numpy as np

HDR = struct.Struct("<4sIIiiIHHHH")   # 32 bytes


@dataclass
class Dump:
    leveltime: int
    gametic: int
    x: int          # 16.16 fixed point
    y: int
    angle: int      # BAM
    frame: np.ndarray   # (200, 320) uint8 palette indices
    obs: np.ndarray     # (40, 64) uint8

    @property
    def pos(self):
        return (self.x / 65536.0, self.y / 65536.0)

    @property
    def angle_deg(self):
        return self.angle * 360.0 / 2**32


def read(path):
    data = open(path, "rb").read()
    magic, lt, gt, x, y, ang, w, h, ow, oh = HDR.unpack_from(data)
    assert magic == b"ADMP", f"{path}: not a dump (magic {magic!r})"
    assert len(data) == HDR.size + w * h + ow * oh, f"{path}: wrong size {len(data)}"
    frame = np.frombuffer(data, np.uint8, w * h, HDR.size).reshape(h, w)
    obs = np.frombuffer(data, np.uint8, ow * oh, HDR.size + w * h).reshape(oh, ow)
    return Dump(lt, gt, x, y, ang, frame, obs)


def write(path, d):
    h, w = d.frame.shape
    oh, ow = d.obs.shape
    with open(path, "wb") as f:
        f.write(HDR.pack(b"ADMP", d.leveltime, d.gametic, d.x, d.y, d.angle & 0xFFFFFFFF,
                         w, h, ow, oh))
        f.write(np.ascontiguousarray(d.frame, np.uint8).tobytes())
        f.write(np.ascontiguousarray(d.obs, np.uint8).tobytes())
