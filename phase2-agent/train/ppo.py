"""Bucket 2.9: PPO for E1M1, one readable file (CleanRL style). See docs/rl-notes.md.

Loop:
  1. Rollout: N games x T decisions with the current policy, a ~ pi(a|o) (sampling = exploration)
  2. Truncation bootstrap: if the 5-min clock cut an episode, add gamma*V(final obs)
  3. Advantages with GAE: delta_t = r_t + gamma*V(o_t+1) - V(o_t);  A_t = sum (gamma*lam)^k delta_t+k
  4. PPO update: ratio = pi_new/pi_old;  loss = -min(ratio*A, clip(ratio,1-eps,1+eps)*A)
                 + vf_coef*(V - return)^2 - ent_coef*entropy
  5. Log to CSV; checkpoint every few minutes and on Slurm's time-up signal (D-002)

Usage:
  python ppo.py --run-dir <dir> [--total-tics 20000000] [--num-envs 8]
  Re-running with the same --run-dir resumes from <dir>/checkpoint.pt.
"""
import argparse
import csv
import os
import signal
import time
from collections import deque

import numpy as np
import torch
import torch.nn as nn
from torch.distributions import Categorical

import agent_env
from model import TinyActorCritic, budget
from vec_env import VecEnv

def _r(v):
    return "" if v is None else round(float(v), 1)


REWARD_SCALE = 10.0   # rewards / 10 inside PPO only (keeps value targets ~O(1)); logs stay raw


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--run-dir", required=True)
    p.add_argument("--total-tics", type=int, default=20_000_000)
    p.add_argument("--num-envs", type=int, default=8)
    p.add_argument("--rollout", type=int, default=128, help="decisions per env per update")
    p.add_argument("--lr", type=float, default=5e-4)   # D-020 (smoke1 KL ~0.0005: room to grow)
    p.add_argument("--gamma", type=float, default=0.99)
    p.add_argument("--lam", type=float, default=0.95)
    p.add_argument("--clip", type=float, default=0.1)
    p.add_argument("--ent-coef", type=float, default=0.01)
    p.add_argument("--vf-coef", type=float, default=0.5)
    p.add_argument("--epochs", type=int, default=4)
    p.add_argument("--minibatches", type=int, default=4)
    p.add_argument("--max-grad-norm", type=float, default=0.5)
    p.add_argument("--ckpt-minutes", type=float, default=10.0)
    p.add_argument("--seed", type=int, default=1)
    # Bucket 2.10: fine-tuning with domain randomization (all off by default)
    p.add_argument("--init-from", default=None,
                   help="start from this checkpoint's weights (fresh optimizer + lr schedule)")
    p.add_argument("--noop-max", type=int, default=0)
    p.add_argument("--start-turn", type=float, default=0.0)
    p.add_argument("--contrast", type=float, default=0.0)
    p.add_argument("--brightness", type=float, default=0.0)
    p.add_argument("--sticky", type=float, default=0.0)
    return p.parse_args()


class Stopper:
    """Slurm sends SIGUSR1 (sbatch --signal) / SIGTERM before killing the job."""
    def __init__(self):
        self.stop = False
        for s in (signal.SIGTERM, signal.SIGUSR1, signal.SIGINT):
            signal.signal(s, self._handle)

    def _handle(self, signum, frame):
        print(f"signal {signum}: will checkpoint and stop after this update", flush=True)
        self.stop = True


def save_checkpoint(path, model, opt, state):
    tmp = path + ".tmp"
    torch.save({"model": model.state_dict(), "opt": opt.state_dict(), **state}, tmp)
    os.replace(tmp, path)          # atomic: a crash mid-save never corrupts the checkpoint


def main():
    a = parse_args()
    os.makedirs(a.run_dir, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(a.seed)
    np.random.seed(a.seed)
    N, T = a.num_envs, a.rollout
    batch = N * T
    mb_size = batch // a.minibatches
    total_decisions = a.total_tics // agent_env.FRAME_SKIP
    n_updates = total_decisions // batch

    model = TinyActorCritic().to(device)
    opt = torch.optim.Adam(model.parameters(), lr=a.lr, eps=1e-5)
    budget(TinyActorCritic())

    ckpt_path = os.path.join(a.run_dir, "checkpoint.pt")
    state = {"update": 0, "decisions": 0, "train_seconds": 0.0}
    if os.path.exists(ckpt_path):
        ck = torch.load(ckpt_path, map_location=device)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        state = {k: ck[k] for k in state}
        print(f"resumed from {ckpt_path}: update {state['update']}, "
              f"{state['decisions'] * agent_env.FRAME_SKIP:,} tics", flush=True)
    elif a.init_from:
        ck = torch.load(a.init_from, map_location=device)
        model.load_state_dict(ck["model"] if "model" in ck else ck)
        print(f"initialised weights from {a.init_from} (fine-tune)", flush=True)

    prog_f = open(os.path.join(a.run_dir, "progress.csv"), "a", newline="")
    ep_f = open(os.path.join(a.run_dir, "episodes.csv"), "a", newline="")
    prog_w, ep_w = csv.writer(prog_f), csv.writer(ep_f)
    if prog_f.tell() == 0:
        prog_w.writerow(["update", "tics", "hours", "tics_per_s", "episodes", "ret_mean",
                         "progress_mean", "exit_rate", "death_rate", "timeout_rate", "len_mean",
                         "pg_loss", "v_loss", "entropy", "approx_kl", "clipfrac", "lr"])
        ep_w.writerow(["tics", "return", "progress", "exit", "death", "timeout", "length",
                       "x", "y", "dist"])

    print(f"device {device} | {N} envs x {T} decisions = {batch} per update | "
          f"{n_updates} updates for {a.total_tics:,} tics", flush=True)
    perturb = dict(noop_max=a.noop_max, start_turn_deg=a.start_turn, contrast=a.contrast,
                   brightness=a.brightness, sticky=a.sticky)
    if any(perturb.values()):
        print(f"domain randomization: {perturb}", flush=True)
    envs = VecEnv(N, seed=a.seed * 1000, **perturb)
    stopper = Stopper()

    obs_buf = torch.zeros((T, N) + agent_env.OBS_SHAPE, dtype=torch.uint8, device=device)
    act_buf = torch.zeros((T, N), dtype=torch.long, device=device)
    logp_buf = torch.zeros((T, N), device=device)
    rew_buf = torch.zeros((T, N), device=device)
    done_buf = torch.zeros((T, N), device=device)
    val_buf = torch.zeros((T, N), device=device)

    next_obs = torch.as_tensor(envs.reset(), device=device)
    next_done = torch.zeros(N, device=device)
    recent = deque(maxlen=100)          # last 100 finished episodes, for logging
    last_ckpt = time.time()
    t_start = time.time() - state["train_seconds"]

    while state["update"] < n_updates and not stopper.stop:
        u0 = time.time()
        frac = 1.0 - state["update"] / n_updates
        for g in opt.param_groups:
            g["lr"] = frac * a.lr           # linear learning-rate decay to 0

        # ---- 1. rollout
        new_eps = 0
        for t in range(T):
            obs_buf[t] = next_obs
            done_buf[t] = next_done
            with torch.no_grad():
                logits, value = model(next_obs)
                dist = Categorical(logits=logits)
                action = dist.sample()
            act_buf[t], logp_buf[t], val_buf[t] = action, dist.log_prob(action), value

            o, r, term, trunc, infos = envs.step(action.cpu().numpy())
            r = r / REWARD_SCALE
            # ---- 2. truncation bootstrap: the clock cut it off, the future isn't 0
            for i in np.nonzero(trunc)[0]:
                fo = torch.as_tensor(infos[i]["final_obs"], device=device).unsqueeze(0)
                with torch.no_grad():
                    r[i] += a.gamma * model(fo)[1].item()
            rew_buf[t] = torch.as_tensor(r, device=device)
            next_obs = torch.as_tensor(o, device=device)
            next_done = torch.as_tensor(term | trunc, dtype=torch.float32, device=device)
            for info in infos:
                if "episode" in info:
                    e = info["episode"]
                    recent.append(e)
                    new_eps += 1
                    ep_w.writerow([(state["decisions"] + (t + 1) * N) * agent_env.FRAME_SKIP,
                                   round(e["return"], 3), round(e["progress"], 3), int(e["exit"]),
                                   int(e["death"]), int(e["timeout"]), e["length"],
                                   _r(e["x"]), _r(e["y"]), _r(e["dist"])])

        # ---- 3. advantages with GAE (lambda trades bias vs variance)
        with torch.no_grad():
            next_value = model(next_obs)[1]
            adv = torch.zeros_like(rew_buf)
            lastgae = 0
            for t in reversed(range(T)):
                if t == T - 1:
                    nonterminal, nextv = 1.0 - next_done, next_value
                else:
                    nonterminal, nextv = 1.0 - done_buf[t + 1], val_buf[t + 1]
                delta = rew_buf[t] + a.gamma * nextv * nonterminal - val_buf[t]
                adv[t] = lastgae = delta + a.gamma * a.lam * nonterminal * lastgae
            returns = adv + val_buf

        # ---- 4. PPO update: several passes, small clipped steps
        b_obs = obs_buf.reshape((-1,) + agent_env.OBS_SHAPE)
        b_act, b_logp = act_buf.reshape(-1), logp_buf.reshape(-1)
        b_adv, b_ret, b_val = adv.reshape(-1), returns.reshape(-1), val_buf.reshape(-1)
        stats = []
        for _ in range(a.epochs):
            perm = torch.randperm(batch, device=device)
            for s in range(0, batch, mb_size):
                idx = perm[s:s + mb_size]
                logits, v = model(b_obs[idx])
                dist = Categorical(logits=logits)
                logp = dist.log_prob(b_act[idx])
                logratio = logp - b_logp[idx]
                ratio = logratio.exp()
                with torch.no_grad():
                    approx_kl = ((ratio - 1) - logratio).mean()     # how far the policy moved
                    clipfrac = ((ratio - 1).abs() > a.clip).float().mean()
                mb_adv = b_adv[idx]
                mb_adv = (mb_adv - mb_adv.mean()) / (mb_adv.std() + 1e-8)
                pg_loss = torch.max(-mb_adv * ratio,
                                    -mb_adv * ratio.clamp(1 - a.clip, 1 + a.clip)).mean()
                v_loss = 0.5 * ((v - b_ret[idx]) ** 2).mean()
                entropy = dist.entropy().mean()
                loss = pg_loss - a.ent_coef * entropy + a.vf_coef * v_loss
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), a.max_grad_norm)
                opt.step()
                stats.append([pg_loss.item(), v_loss.item(), entropy.item(),
                              approx_kl.item(), clipfrac.item()])

        # ---- 5. log + checkpoint
        state["update"] += 1
        state["decisions"] += batch
        state["train_seconds"] = time.time() - t_start
        tics = state["decisions"] * agent_env.FRAME_SKIP
        tps = batch * agent_env.FRAME_SKIP / (time.time() - u0)
        m = lambda k: float(np.mean([e[k] for e in recent])) if recent else 0.0
        s = np.mean(stats, axis=0)
        prog_w.writerow([state["update"], tics, round(state["train_seconds"] / 3600, 4), round(tps),
                         len(recent), round(m("return"), 3), round(m("progress"), 3),
                         round(m("exit"), 3), round(m("death"), 3), round(m("timeout"), 3),
                         round(m("length"), 1)] + [round(float(x), 5) for x in s]
                        + [opt.param_groups[0]["lr"]])
        prog_f.flush()
        ep_f.flush()
        if state["update"] % 10 == 0 or state["update"] == 1:
            print(f"upd {state['update']:>5}/{n_updates} | {tics / 1e6:6.2f}M tics | "
                  f"{tps:5.0f} tics/s | ret {m('return'):7.2f} prog {m('progress'):6.2f} "
                  f"exit {m('exit'):.2f} death {m('death'):.2f} | ent {s[2]:.2f} kl {s[3]:.4f}",
                  flush=True)
        if time.time() - last_ckpt > a.ckpt_minutes * 60 or stopper.stop:
            save_checkpoint(ckpt_path, model, opt, state)
            last_ckpt = time.time()
            print(f"checkpoint saved (update {state['update']})", flush=True)

    save_checkpoint(ckpt_path, model, opt, state)
    if state["update"] >= n_updates:
        torch.save(model.state_dict(), os.path.join(a.run_dir, "model_final.pt"))
        print("training complete", flush=True)
    envs.close()
    prog_f.close()
    ep_f.close()


if __name__ == "__main__":
    main()
