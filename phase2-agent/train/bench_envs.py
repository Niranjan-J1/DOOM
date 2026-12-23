"""Measure training-environment speed: N games, random actions, D-019 frame skip.

Usage (compute node):  srun --cpus-per-task=18 --time=0:05:00 python bench_envs.py 8 16
"""
import sys
import time

import numpy as np

import agent_env
import vec_env



def main():
    for n in [int(a) for a in sys.argv[1:]] or [8]:
        v = vec_env.VecEnv(n)
        v.reset()
        steps = 300
        t = time.time()
        for _ in range(steps):
            v.step(np.random.randint(0, agent_env.N_ACTIONS, n))
        dt = time.time() - t
        v.close()
        print(f"{n:>3} games: {steps * n * agent_env.FRAME_SKIP / dt:7.0f} tics/s "
              f"({steps * n / dt:6.0f} decisions/s)", flush=True)


# Required with the "spawn" start method: each game process re-imports this file,
# and must not start games of its own.
if __name__ == "__main__":
    main()
