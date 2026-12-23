"""Bucket 2.9 (D-019): what the PPO agent actually sees and does.

Wraps env.DoomEnv with:
  - ACTIONS: 10 button combos (each one is a D-011 bitmask, so the calculator code
    stays the same) instead of all 512 masks: far fewer useless choices to explore.
  - FRAME_SKIP = 4: one decision per 4 tics; the action is held and the 4 rewards
    are summed. 2,625 decisions per 5-minute episode instead of 10,500.
  - FRAME_STACK = 4: observation = last 4 frames, shape (4, 40, 64) uint8, so the
    network can see motion (a single frame is a still photo: partial observability).
  - info["final_obs"] on truncation (time limit), so PPO can bootstrap the value of
    the state the clock cut off (terminated = real end, truncated = cut off).
"""
from collections import deque

import numpy as np

import env as env_mod

F, B, TL, TR, SL, SR, FIRE, USE, RUN = (1 << i for i in range(9))   # agent.h ACT_* bits

ACTIONS = [
    ("fwd",       F | RUN),
    ("fwd+left",  F | RUN | TL),
    ("fwd+right", F | RUN | TR),
    ("left",      TL),
    ("right",     TR),
    ("back",      B),
    ("strafe_l",  SL),
    ("strafe_r",  SR),
    ("fire",      FIRE),
    ("use",       USE),
]
N_ACTIONS = len(ACTIONS)
FRAME_SKIP = 4
FRAME_STACK = 4
OBS_SHAPE = (FRAME_STACK, 40, 64)


class AgentEnv:
    def __init__(self, seed=None, **env_kwargs):
        self.env = env_mod.DoomEnv(seed=seed, **env_kwargs)
        self.frames = deque(maxlen=FRAME_STACK)
        self.last_pos = None      # last known (x, y): where the episode ended (deaths map)

    def _stack(self):
        return np.stack(self.frames, axis=0)            # (4, 40, 64) uint8

    def reset(self):
        ob = self.env.reset()
        self.last_pos = None
        for _ in range(FRAME_STACK):                    # start with 4 copies of frame 1
            self.frames.append(ob)
        return self._stack()

    def step(self, action_index):
        bits = ACTIONS[action_index][1]
        total = 0.0
        parts = {"progress": 0.0, "exit": 0.0, "death": 0.0, "time": 0.0}
        for _ in range(FRAME_SKIP):
            ob, r, terminated, truncated, info = self.env.step(bits)
            total += r
            for k, v in info.get("parts", {}).items():
                parts[k] += v
            if info.get("pos") is not None:
                self.last_pos = info["pos"]
            if terminated or truncated:
                break
        if not (terminated or truncated):
            self.frames.append(ob)                      # episode over: no new frame to add
        info["parts"] = parts
        if terminated or truncated:
            info["end_pos"] = self.last_pos
            info["end_dist"] = self.env.shaper.prev if self.env.shaper else None
        obs = self._stack()
        if truncated:
            info["final_obs"] = obs
        return obs, total, terminated, truncated, info

    def close(self):
        self.env.close()
