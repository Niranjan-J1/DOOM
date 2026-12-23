"""E1M1 as an RL environment (Bucket 2.5).

The agent/environment loop:   obs = env.reset()
                              while not done:
                                  action = agent(obs)
                                  obs, reward, terminated, truncated, info = env.step(action)
step() returns the same 5-tuple as the Gymnasium API, the standard interface
most RL code expects, without depending on Gymnasium itself.

Decisions used: D-008 (E1M1, skill 1, 5 min, pixels only), D-011 (9-bit action
bitmask, one per tic), D-012 (64x40 observation), D-013 (WADs), D-014 (ViZDoom).
"""
import os

import numpy as np
import vizdoom as vzd

import obs as obs_mod
import reward as reward_mod

DATA = os.environ.get("NSPIRE_DOOM_DATA", "/mnt/wato-drive2/niran12/nspire-doom")
IWAD = os.path.join(DATA, "wads", "doom1.wad")         # official v1.9 (base game)
PWAD = os.path.join(DATA, "wads", "doom1_ndoom.wad")   # nDoom's graphics on top

# Same order as the ACT_* bits in agent.h: bit i <-> BUTTONS[i]
BUTTONS = [
    vzd.Button.MOVE_FORWARD,   # ACT_FORWARD   bit 0
    vzd.Button.MOVE_BACKWARD,  # ACT_BACK      bit 1
    vzd.Button.TURN_LEFT,      # ACT_TURN_L    bit 2
    vzd.Button.TURN_RIGHT,     # ACT_TURN_R    bit 3
    vzd.Button.MOVE_LEFT,      # ACT_STRAFE_L  bit 4
    vzd.Button.MOVE_RIGHT,     # ACT_STRAFE_R  bit 5
    vzd.Button.ATTACK,         # ACT_FIRE      bit 6
    vzd.Button.USE,            # ACT_USE       bit 7
    vzd.Button.SPEED,          # ACT_RUN       bit 8
]
N_BITS = len(BUTTONS)
TIC_RATE = 35
TIMEOUT_TICS = 5 * 60 * TIC_RATE   # D-008: 5 minutes of game time


class DoomEnv:
    def __init__(self, seed=None, extra_buttons=(), game_variables=(), reward="shaped",
                 map_dir=None):
        """reward: "shaped" (D-017, training default) or "sparse" (+1 at the exit only;
        for comparison experiments). extra_buttons / game_variables: for tools like
        capture_vizdoom.py; they come after POSITION_X, POSITION_Y in game_variables.
        The agent's observation never includes game variables (D-008)."""
        g = vzd.DoomGame()
        g.set_doom_game_path(IWAD)
        g.set_doom_scenario_path(PWAD)
        g.set_doom_map("E1M1")
        g.set_doom_skill(1)                                    # I'm Too Young To Die
        g.set_screen_resolution(vzd.ScreenResolution.RES_320X200)
        g.set_screen_format(vzd.ScreenFormat.DOOM_256_COLORS8)  # palette indices
        g.set_window_visible(False)
        g.set_sound_enabled(False)
        # Match nDoom's screen: full status bar + weapon + pickup messages,
        # none of ZDoom's extras that vanilla Doom doesn't draw.
        g.set_render_hud(True)
        g.set_render_minimal_hud(False)
        g.set_render_weapon(True)
        g.set_render_messages(True)
        g.set_render_crosshair(False)
        g.set_render_decals(False)
        g.set_render_particles(False)
        g.set_render_all_frames(False)     # with tics > 1, render only the last frame (speed)
        # Vanilla Doom shows 320x200 stretched to 4:3. ZDoom treats 320x200 as
        # 16:10 and widens the field of view (Bucket 2.6 found pillars squeezed
        # toward the centre). Force 4:3 so the view matches nDoom.
        g.add_game_args("+vid_aspect 3 +vid_nowidescreen 1")
        g.set_available_buttons(BUTTONS + list(extra_buttons))
        # Position: used only by the reward (PC side), never shown to the agent.
        for v in [vzd.GameVariable.POSITION_X, vzd.GameVariable.POSITION_Y] + list(game_variables):
            g.add_available_game_variable(v)
        g.set_episode_timeout(TIMEOUT_TICS)
        g.set_mode(vzd.Mode.PLAYER)
        if seed is not None:
            g.set_seed(seed)
        g.init()
        self.game = g
        self.lut = obs_mod.luma_table(obs_mod.read_playpal(PWAD))
        self.last_frame = None
        self.reward_mode = reward
        self.shaper = reward_mod.ShapedReward(map_dir or reward_mod.default_map_dir()) \
            if reward == "shaped" else None

    def _observe(self):
        """Returns (obs, (x, y) or None)."""
        state = self.game.get_state()
        if state is None:                      # episode over: no new frame
            return np.zeros((obs_mod.OBS_H, obs_mod.OBS_W), np.uint8), None
        self.last_frame = state.screen_buffer  # (200, 320) palette indices
        x, y = state.game_variables[0], state.game_variables[1]
        return obs_mod.downsample(self.last_frame, self.lut), (x, y)

    def reset(self):
        self.game.new_episode()
        ob, pos = self._observe()
        self.dist = self.shaper.reset(*pos) if self.shaper else None
        return ob

    def step(self, action_bits, tics=1):
        """Hold one action bitmask (D-011) for `tics` tics in a single engine call.
        tics > 1 is frame skip done inside ViZDoom: only the last frame is rendered."""
        buttons = [(action_bits >> i) & 1 for i in range(N_BITS)]
        buttons += [0] * (self.game.get_available_buttons_size() - N_BITS)
        self.game.make_action(buttons, tics)
        done = self.game.is_episode_finished()
        dead = self.game.is_player_dead()
        timed_out = done and self.game.get_episode_time() >= TIMEOUT_TICS
        exited = done and not dead and not timed_out
        ob, pos = self._observe()
        info = {"exited": exited, "dead": dead, "tic": self.game.get_episode_time()}
        if self.shaper:
            reward, parts = self.shaper.step(pos[0] if pos else None, pos[1] if pos else None,
                                             exited, dead, tics=tics)
            info["parts"] = parts
            info["dist"] = self.shaper.prev          # walking distance to exit (units)
        else:
            reward = 1.0 if exited else 0.0          # sparse (Bucket 2.5 placeholder)
        info["pos"] = pos
        terminated = exited or dead            # the episode really ended
        truncated = timed_out                  # cut off by the time limit
        return ob, reward, terminated, truncated, info

    def close(self):
        self.game.close()
