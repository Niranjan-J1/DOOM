"""Bucket 2.9: N AgentEnv copies in parallel, one process each.

Why: ~N x more experience per second (RL needs millions of steps), and N games at
different moments give less correlated training batches than one long stretch.

Each worker auto-resets when its episode ends and reports the finished episode in
info["episode"] = {return, progress, exit, death, length}.
"""
import multiprocessing as mp

import numpy as np


def _worker(remote, seed, env_kwargs):
    import agent_env                       # imported in the child: ViZDoom per process
    e = agent_env.AgentEnv(seed=seed, **env_kwargs)
    ep = {"return": 0.0, "progress": 0.0, "length": 0}
    try:
        while True:
            cmd, data = remote.recv()
            if cmd == "reset":
                ep = {"return": 0.0, "progress": 0.0, "length": 0}
                remote.send(e.reset())
            elif cmd == "step":
                obs, r, term, trunc, info = e.step(data)
                ep["return"] += r
                ep["progress"] += info["parts"]["progress"]
                ep["length"] += 1
                out = {"final_obs": info.get("final_obs")}
                if term or trunc:
                    out["episode"] = dict(ep, exit=bool(info["exited"]), death=bool(info["dead"]),
                                          timeout=bool(trunc))
                    obs = e.reset()
                    ep = {"return": 0.0, "progress": 0.0, "length": 0}
                remote.send((obs, r, term, trunc, out))
            elif cmd == "close":
                break
    finally:
        e.close()
        remote.close()


class VecEnv:
    def __init__(self, n, seed=0, **env_kwargs):
        ctx = mp.get_context("spawn")      # fresh interpreter per worker (safe with ViZDoom)
        self.remotes, self.procs = [], []
        for i in range(n):
            parent, child = ctx.Pipe()
            p = ctx.Process(target=_worker, args=(child, seed + i, env_kwargs), daemon=True)
            p.start()
            child.close()
            self.remotes.append(parent)
            self.procs.append(p)
        self.n = n

    def reset(self):
        for r in self.remotes:
            r.send(("reset", None))
        return np.stack([r.recv() for r in self.remotes])

    def step(self, actions):
        for r, a in zip(self.remotes, actions):
            r.send(("step", int(a)))
        results = [r.recv() for r in self.remotes]
        obs, rew, term, trunc, infos = zip(*results)
        return (np.stack(obs), np.array(rew, np.float32), np.array(term), np.array(trunc),
                list(infos))

    def close(self):
        for r in self.remotes:
            try:
                r.send(("close", None))
            except (BrokenPipeError, EOFError):
                pass
        for p in self.procs:
            p.join(timeout=5)
