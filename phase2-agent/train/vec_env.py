"""Bucket 2.9: N AgentEnv copies in parallel, one process each.

Why: ~N x more experience per second (RL needs millions of steps), and N games at
different moments give less correlated training batches than one long stretch.

Each worker auto-resets when its episode ends and reports the finished episode in
info["episode"] = {return, progress, exit, death, length}.
"""
import multiprocessing as mp
import time

import numpy as np

START_GAP_S = 1.1     # start games one at a time: simultaneous starts can draw the same
                      # ViZDoom instance id -> two games share one channel and both hang
TIMEOUT_S = 60        # a game that doesn't answer in this long is treated as hung


def _worker(remote, seed, env_kwargs):
    import agent_env                       # imported in the child: ViZDoom per process
    e = agent_env.AgentEnv(seed=seed, **env_kwargs)
    remote.send("ready")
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
                    pos = info.get("end_pos") or (None, None)
                    out["episode"] = dict(ep, exit=bool(info["exited"]), death=bool(info["dead"]),
                                          timeout=bool(trunc), x=pos[0], y=pos[1],
                                          dist=info.get("end_dist"))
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
        self.n = n
        for i in range(n):
            if i:
                time.sleep(START_GAP_S)
            parent, child = ctx.Pipe()
            p = ctx.Process(target=_worker, args=(child, seed + i, env_kwargs), daemon=True)
            p.start()
            child.close()
            self.remotes.append(parent)
            self.procs.append(p)
            msg = self._recv(i, "startup", timeout=120)    # wait until this game is up
            assert msg == "ready", msg
        print(f"{n} games started", flush=True)

    def _recv(self, i, what, timeout=TIMEOUT_S):
        r = self.remotes[i]
        if not r.poll(timeout):
            raise RuntimeError(f"game {i} gave no answer to '{what}' in {timeout} s "
                               f"(hung ViZDoom instance? alive={self.procs[i].is_alive()})")
        return r.recv()

    def reset(self):
        for r in self.remotes:
            r.send(("reset", None))
        return np.stack([self._recv(i, "reset") for i in range(self.n)])

    def step(self, actions):
        for r, a in zip(self.remotes, actions):
            r.send(("step", int(a)))
        results = [self._recv(i, "step") for i in range(self.n)]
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
