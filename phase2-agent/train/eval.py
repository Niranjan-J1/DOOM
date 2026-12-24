"""Bucket 2.10: evaluate a trained policy the way the calculator will run it.

Greedy actions (argmax pi), new seeds, and perturbations the agent never trained on.
Training return measures how well the agent exploits its training situations;
this measures whether it generalises (the RL version of a held-out test set).

Usage (compute node, CPU is enough):
  srun --cpus-per-task=10 --time=0:30:00 python eval.py <run-dir> [--episodes 20] [--only b,c]
Writes <run-dir>/eval/summary.csv and eval/fail_<cond>.png (where failed runs ended).
"""
import argparse
import csv
import os

import numpy as np
import torch

import agent_env
import mapgrid
import qnet
import reward as reward_mod
from model import TinyActorCritic
from vec_env import VecEnv

# name -> (description, base seed, AgentEnv perturbation kwargs)
CONDITIONS = {
    "a": ("training conditions", 1000, {}),
    "b": ("20 new seeds", 50000, {}),
    "c": ("random 0-35 tic wait", 60000, {"noop_max": 35}),
    "d": ("random +-10 deg start", 70000, {"start_turn_deg": 10.0}),
    "e": ("brightness/contrast jitter", 80000, {"contrast": 0.15, "brightness": 15.0}),
    "f": ("b+c+d+e combined", 90000, {"noop_max": 35, "start_turn_deg": 10.0,
                                       "contrast": 0.15, "brightness": 15.0}),
}


def run_condition(policy, seed, kwargs, n_episodes, n_envs):
    """policy: (N,4,40,64) uint8 numpy -> (N,) actions. Play until n_episodes have
    finished; episodes in flight at the end are dropped."""
    envs = VecEnv(n_envs, seed=seed, **kwargs)
    obs = envs.reset()
    done_eps = []
    started = n_envs                     # episodes started so far (one per env)
    active = [True] * n_envs             # env still allowed to contribute an episode
    while len(done_eps) < n_episodes:
        o, _, _, _, infos = envs.step(policy(obs))
        for i, info in enumerate(infos):
            if "episode" in info and active[i]:
                done_eps.append(info["episode"])
                if started >= n_episodes:
                    active[i] = False    # this env's next episode won't be counted
                else:
                    started += 1
        obs = o
    envs.close()
    return done_eps[:n_episodes]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--checkpoint", default=None, help="default: <run-dir>/checkpoint.pt")
    ap.add_argument("--episodes", type=int, default=20)
    ap.add_argument("--envs", type=int, default=8)
    ap.add_argument("--only", default="a,b,c,d,e,f")
    ap.add_argument("--sample", action="store_true", help="sample actions instead of greedy")
    ap.add_argument("--int8", default=None,
                    help="qparams.npz: act with the integer-only network (qnet.py) instead")
    a = ap.parse_args()

    if a.int8:
        q = dict(np.load(a.int8))
        policy = lambda obs: qnet.forward(q, obs)
        tag = "eval_int8"
        print(f"policy: int8 integer-only network ({a.int8})")
    else:
        model = TinyActorCritic()
        ck = torch.load(a.checkpoint or os.path.join(a.run_dir, "checkpoint.pt"),
                        map_location="cpu", weights_only=False)
        model.load_state_dict(ck["model"] if "model" in ck else ck)
        model.eval()

        def policy(obs):
            with torch.no_grad():
                logits = model(torch.as_tensor(obs))[0]
            if a.sample:
                return torch.distributions.Categorical(logits=logits).sample().numpy()
            return logits.argmax(-1).numpy()
        tag = "eval"
        print("policy: float network (PyTorch)")
    out_dir = os.path.join(a.run_dir, tag)
    os.makedirs(out_dir, exist_ok=True)

    dmap = mapgrid.load(reward_mod.default_map_dir())
    data = os.environ.get("NSPIRE_DOOM_DATA", "/mnt/wato-drive2/niran12/nspire-doom")
    _, m, exits, start = mapgrid.build(os.path.join(data, "wads", "doom1.wad"))

    rows = []
    print(f"{'cond':<5}{'description':<28}{'exit':>7}{'death':>7}{'timeout':>9}{'mean s (exits)':>16}")
    for c in a.only.split(","):
        desc, seed, kw = CONDITIONS[c]
        eps = run_condition(policy, seed, kw, a.episodes, a.envs)
        n = len(eps)
        ex = sum(e["exit"] for e in eps)
        de = sum(e["death"] for e in eps)
        to = sum(e["timeout"] for e in eps)
        secs = [e["length"] * agent_env.FRAME_SKIP / 35 for e in eps if e["exit"]]
        mean_s = f"{np.mean(secs):.1f}" if secs else "-"
        print(f"{c:<5}{desc:<28}{ex:>3}/{n:<3}{de:>7}{to:>9}{mean_s:>16}", flush=True)
        rows.append([c, desc, n, ex, de, to, mean_s])
        fails = [(e["x"], e["y"], (255, 40, 40) if e["death"] else (255, 255, 255))
                 for e in eps if not e["exit"] and e["x"] is not None]
        if fails:
            mapgrid.save_png(os.path.join(out_dir, f"fail_{c}.png"), dmap, m, exits, start,
                             points=fails)
    with open(os.path.join(out_dir, "summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cond", "description", "episodes", "exits", "deaths", "timeouts", "mean_s"])
        w.writerows(rows)
    worst_bcde = min((r[3] / r[2] for r in rows if r[0] in "bcde"), default=None)
    f_rate = next((r[3] / r[2] for r in rows if r[0] == "f"), None)
    print(f"\nworst of b-e: {worst_bcde:.0%}" if worst_bcde is not None else "")
    if f_rate is not None:
        print(f"combined f:   {f_rate:.0%}")
    if worst_bcde is not None and f_rate is not None:
        ok = worst_bcde >= 0.8 and f_rate >= 0.5
        print("RESULT:", "ROBUST (pass)" if ok else "NOT ROBUST: fine-tune with domain randomization")
    print(f"wrote {out_dir}/summary.csv")


if __name__ == "__main__":
    main()
