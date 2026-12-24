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
import vizdoom as vzd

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
    """Perturbations (Bucket 2.10, all off by default), to test and train robustness:
      noop_max        wait a random 0..noop_max tics at the start (out-of-step timing)
      start_turn_deg  start facing a random +-deg off the spawn angle
      contrast, brightness  per-episode obs' = clip(a*obs + b), a in 1+-contrast, b in +-brightness
      sticky          with this probability, repeat the previous action instead (input timing)
    """
    def __init__(self, seed=None, noop_max=0, start_turn_deg=0.0, contrast=0.0, brightness=0.0,
                 sticky=0.0, **env_kwargs):
        if start_turn_deg:
            env_kwargs = dict(env_kwargs, extra_buttons=[vzd.Button.TURN_LEFT_RIGHT_DELTA])
        self.env = env_mod.DoomEnv(seed=seed, **env_kwargs)
        self.frames = deque(maxlen=FRAME_STACK)
        self.last_pos = None      # last known (x, y): where the episode ended (deaths map)
        self.rng = np.random.default_rng(None if seed is None else seed + 7919)
        self.noop_max, self.start_turn_deg, self.sticky = noop_max, start_turn_deg, sticky
        self.contrast, self.brightness = contrast, brightness
        self.gain, self.offset, self.prev_action = 1.0, 0.0, 0

    def _look(self, ob):
        """Apply this episode's brightness/contrast change to a 64x40 frame."""
        if self.gain == 1.0 and self.offset == 0.0:
            return ob
        return np.clip(ob.astype(np.float32) * self.gain + self.offset, 0, 255).astype(np.uint8)

    def _stack(self):
        return np.stack(self.frames, axis=0)            # (4, 40, 64) uint8

    def reset(self):
        ob = self.env.reset()
        self.last_pos = None
        self.prev_action = 0
        g = self.env.game
        if self.start_turn_deg:                         # random facing, one tic
            a = [0] * g.get_available_buttons_size()
            a[-1] = float(self.rng.uniform(-self.start_turn_deg, self.start_turn_deg))
            g.make_action(a, 1)
        if self.noop_max:                               # random wait before acting
            k = int(self.rng.integers(0, self.noop_max + 1))
            if k:
                g.make_action([0] * g.get_available_buttons_size(), k)
        if self.start_turn_deg or self.noop_max:
            ob = self.env._observe()[0]
        self.gain = 1.0 + float(self.rng.uniform(-self.contrast, self.contrast)) if self.contrast else 1.0
        self.offset = float(self.rng.uniform(-self.brightness, self.brightness)) if self.brightness else 0.0
        ob = self._look(ob)
        for _ in range(FRAME_STACK):                    # start with 4 copies of frame 1
            self.frames.append(ob)
        return self._stack()

    def step(self, action_index):
        if self.sticky and self.rng.random() < self.sticky:
            action_index = self.prev_action             # sticky action: repeat the last one
        self.prev_action = action_index
        bits = ACTIONS[action_index][1]
        # Frame skip inside ViZDoom: one engine call holds the action for 4 tics and
        # renders only the last frame (the 3 in-between frames were never used).
        ob, total, terminated, truncated, info = self.env.step(bits, tics=FRAME_SKIP)
        parts = dict(info.get("parts", {"progress": 0.0, "exit": 0.0, "death": 0.0, "time": 0.0}))
        if info.get("pos") is not None:
            self.last_pos = info["pos"]
        if not (terminated or truncated):
            self.frames.append(self._look(ob))          # episode over: no new frame to add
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
