"""Bucket 2.6: reproduce a calculator frame dump in ViZDoom.

For each device dump (agentdumpN.tns) this starts E1M1, turns the player to the
dump's facing angle, idles until the same level tic, and writes a ViZDoom dump
in the same format (vz_agentdumpN.bin) for compare_frames.py.

Works for dumps where the player has only *turned* since spawning (not moved):
position is then the spawn point in both games, and only the angle needs matching.

Run on a compute node:
  srun --time=0:10:00 python capture_vizdoom.py <dir with agentdump*.tns>
"""
import glob
import os
import sys

import vizdoom as vzd

import dumpfile
import env as env_mod
import obs as obs_mod


def wrap180(deg):
    return (deg + 180.0) % 360.0 - 180.0


def capture(dev, out_path):
    e = env_mod.DoomEnv(
        seed=0,
        extra_buttons=[vzd.Button.TURN_LEFT_RIGHT_DELTA],
        game_variables=[vzd.GameVariable.POSITION_X, vzd.GameVariable.POSITION_Y,
                        vzd.GameVariable.ANGLE])
    g = e.game
    n = g.get_available_buttons_size()
    idle = [0] * n

    def press(bit=None, delta=0.0):
        a = [0] * n
        if bit is not None:
            a[bit] = 1
        a[-1] = delta   # ViZDoom: positive delta turns right = Doom angle decreases
        g.make_action(a, 1)

    def angle():
        return g.get_state().game_variables[2]

    g.new_episode()
    g.make_action(idle, 1)
    # Turn to the device's angle: real turn buttons while far away (~7 deg/tic),
    # then the analog delta button for the last few degrees.
    delta_worked = None
    for _ in range(200):
        diff = wrap180(dev.angle_deg - angle())
        if abs(diff) < 0.05:
            break
        if abs(diff) > 8:
            press(bit=2 if diff > 0 else 3)          # ACT_TURN_L / ACT_TURN_R
        else:
            before = angle()
            press(delta=-diff)
            if delta_worked is None:
                delta_worked = abs(wrap180(angle() - before)) > 0.01
            if not delta_worked:
                break
    if delta_worked is False:
        print("  NOTE: delta turning had no effect; angle left as close as turn buttons get")
    if g.get_episode_time() >= dev.leveltime:
        print("  WARNING: turning took past the device tic; animations may be out of phase")
    # Idle until the same level tic, so animated walls/lights are in the same phase.
    while g.get_episode_time() < dev.leveltime:
        g.make_action(idle, 1)

    s = g.get_state()
    px, py, ang = s.game_variables
    frame = s.screen_buffer.copy()
    ob = obs_mod.downsample(frame, e.lut)
    vz = dumpfile.Dump(g.get_episode_time(), 0, int(round(px * 65536)), int(round(py * 65536)),
                       int(round(ang / 360.0 * 2**32)) & 0xFFFFFFFF, frame, ob)
    dumpfile.write(out_path, vz)
    e.close()

    print(f"{os.path.basename(out_path)}")
    print(f"  tic     device {dev.leveltime:>6}       vizdoom {vz.leveltime:>6}")
    print(f"  pos     device ({dev.pos[0]:.1f}, {dev.pos[1]:.1f})   vizdoom ({px:.1f}, {py:.1f})")
    print(f"  angle   device {dev.angle_deg:7.2f} deg   vizdoom {ang:7.2f} deg")
    if abs(dev.pos[0] - px) > 1 or abs(dev.pos[1] - py) > 1:
        print("  WARNING: positions differ - did the player move before this dump?")


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(env_mod.DATA, "dumps")
    paths = sorted(glob.glob(os.path.join(src, "agentdump*.tns")))
    if not paths:
        sys.exit(f"no agentdump*.tns in {src}")
    for p in paths:
        dev = dumpfile.read(p)
        out = os.path.join(src, "vz_" + os.path.basename(p).replace(".tns", ".bin"))
        capture(dev, out)
    print("OK")


if __name__ == "__main__":
    main()
