"""Bucket 2.11 (D-023): post-training int8 quantisation of the actor network.

  1. collect calibration frames (float policy, condition-f perturbations, 10% random
     actions for variety) + a held-out set with different seeds
  2. activation scales: 99.99th percentile of each post-ReLU layer / 255
  3. weights int8 (per output channel; per-tensor for the actor), biases int32,
     fixed-point requant multipliers m = round(2^24 * s_in * s_w / s_out)
  4. agreement: does qnet.forward (integer-only) pick the same action as the float net?
  5. save <run-dir>/int8/qparams.npz + report.txt

Usage (compute node):  srun --cpus-per-task=10 --time=0:30:00 python quantize.py <run-dir>
"""
import argparse
import os

import numpy as np
import torch

import qnet
from model import TinyActorCritic
from vec_env import VecEnv

PERTURB = {"noop_max": 35, "start_turn_deg": 10.0, "contrast": 0.15, "brightness": 15.0}


def collect(model, n_steps, seed, n_envs=8, eps=0.1):
    """Play the float policy (greedy + eps random) and keep every observation."""
    envs = VecEnv(n_envs, seed=seed, **PERTURB)
    obs = envs.reset()
    out = []
    rng = np.random.default_rng(seed)
    for _ in range(n_steps):
        out.append(obs.copy())
        with torch.no_grad():
            act = model(torch.as_tensor(obs))[0].argmax(-1).numpy()
        rnd = rng.random(n_envs) < eps
        act[rnd] = rng.integers(0, 10, rnd.sum())
        obs = envs.step(act)[0]
    envs.close()
    return np.concatenate(out)


def float_layers(model):
    """The actor path as (torch layer, kind) in qnet.LAYERS order."""
    convs = [l for l in model.body if isinstance(l, torch.nn.Conv2d)]
    fc = [l for l in model.body if isinstance(l, torch.nn.Linear)][0]
    return convs + [fc, model.actor]


def activation_scales(model, obs, pct=99.99):
    """Scale of each post-ReLU activation (layers 0..3) from calibration frames."""
    acts = []
    hooks = [m.register_forward_hook(lambda mod, i, o: acts.append(o.detach()))
             for m in model.body if isinstance(m, torch.nn.ReLU)]
    per_layer = [[] for _ in range(4)]
    with torch.no_grad():
        for k in range(0, len(obs), 512):
            acts.clear()
            model(torch.as_tensor(obs[k:k + 512]))
            for j, a in enumerate(acts):
                per_layer[j].append(a.flatten().numpy())
    for h in hooks:
        h.remove()
    return [max(float(np.percentile(np.concatenate(v), pct)), 1e-6) / 255.0 for v in per_layer]


def quantise(model, s_act):
    q, report = {}, []
    layers = float_layers(model)
    s_in = 1.0 / 255.0                                   # input frames: uint8, scale 1/255
    for i, layer in enumerate(layers):
        w = layer.weight.detach().numpy().astype(np.float64)
        b = layer.bias.detach().numpy().astype(np.float64)
        flat = w.reshape(w.shape[0], -1)
        if i == len(layers) - 1:                         # actor: one shared scale -> argmax on acc
            s_w = np.full(w.shape[0], max(np.abs(flat).max(), 1e-12) / 127.0)
        else:                                            # per output channel
            s_w = np.maximum(np.abs(flat).max(axis=1), 1e-12) / 127.0
        w_q = np.clip(np.round(w / s_w.reshape((-1,) + (1,) * (w.ndim - 1))), -127, 127).astype(np.int8)
        b_q = np.round(b / (s_in * s_w)).astype(np.int64)
        assert np.abs(b_q).max() < 2**31, f"layer {i}: bias overflows int32"
        q[f"w{i}"], q[f"b{i}"] = w_q, b_q.astype(np.int32)
        q[f"s_w{i}"] = s_w.astype(np.float32)            # for documentation / debugging only
        if i < len(layers) - 1:
            m = np.round((1 << qnet.SHIFT) * s_in * s_w / s_act[i]).astype(np.int64)
            assert m.max() < 2**31 and m.min() > 0, f"layer {i}: multiplier out of range"
            q[f"m{i}"] = m.astype(np.int32)
            q[f"s_a{i}"] = np.float32(s_act[i])
            s_in = s_act[i]
        err = np.abs(w - w_q * s_w.reshape((-1,) + (1,) * (w.ndim - 1))).max() / np.abs(w).max()
        report.append(f"layer {i}: weights {w.shape} -> int8, max rounding error {err:.2%} of max |w|")
    return q, report


def agreement(model, q, obs):
    with torch.no_grad():
        f_act = np.concatenate([model(torch.as_tensor(obs[k:k + 512]))[0].argmax(-1).numpy()
                                for k in range(0, len(obs), 512)])
    i_act = np.concatenate([qnet.forward(q, obs[k:k + 256]) for k in range(0, len(obs), 256)])
    return float((f_act == i_act).mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--checkpoint", default=None)
    ap.add_argument("--calib-steps", type=int, default=600)   # x 8 envs = 4,800 frames
    ap.add_argument("--holdout-steps", type=int, default=300)  # x 8 envs = 2,400 frames
    a = ap.parse_args()

    model = TinyActorCritic()
    ck = torch.load(a.checkpoint or os.path.join(a.run_dir, "checkpoint.pt"),
                    map_location="cpu", weights_only=False)
    model.load_state_dict(ck["model"] if "model" in ck else ck)
    model.eval()
    out = os.path.join(a.run_dir, "int8")
    os.makedirs(out, exist_ok=True)

    print("collecting calibration frames ...", flush=True)
    calib = collect(model, a.calib_steps, seed=123000)
    hold = collect(model, a.holdout_steps, seed=456000)
    np.savez_compressed(os.path.join(out, "frames.npz"), calib=calib, holdout=hold)
    print(f"calibration {calib.shape}, held-out {hold.shape}", flush=True)

    s_act = activation_scales(model, calib)
    q, report = quantise(model, s_act)
    np.savez(os.path.join(out, "qparams.npz"), **q)

    agree_cal = agreement(model, q, calib)
    agree_hold = agreement(model, q, hold)
    n_w = sum(q[f"w{i}"].size for i in range(5))
    n_b = sum(q[f"b{i}"].size for i in range(5))
    n_m = sum(q[f"m{i}"].size for i in range(4))
    lines = report + [
        f"activation scales (post-ReLU, 99.99th pct): {[f'{s * 255:.3f}' for s in s_act]} (max real value)",
        f"weights {n_w} B int8 + biases {4 * n_b} B int32 + multipliers {4 * n_m} B int32 "
        f"= {(n_w + 4 * n_b + 4 * n_m) / 1024:.1f} KB on the calculator",
        f"action agreement int8 vs float: calibration {agree_cal:.2%}, held-out {agree_hold:.2%}",
        "RESULT: " + ("OK (>= 98% held-out)" if agree_hold >= 0.98 else "LOW: try a lower percentile "
                      "or quantisation-aware training"),
    ]
    with open(os.path.join(out, "report.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"wrote {out}/qparams.npz, report.txt, frames.npz")


if __name__ == "__main__":
    main()
