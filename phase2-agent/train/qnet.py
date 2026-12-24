"""Bucket 2.11 (D-023): integer-exact reference for the int8 policy.

This is the *specification* the calculator's C code must match bit for bit
(it becomes the golden reference in 2.13). Only numpy integers; no floats at run time.

Scheme (per layer, after quantisation by quantize.py):
  x_q   uint8 activations (input frames are already uint8, scale 1/255)
  w_q   int8 weights, one scale per output channel (per-tensor for the actor layer)
  b_q   int32 bias = round(b / (s_in * s_w))
  acc   = sum(x_q * w_q) + b_q                       int32 (fits: max ~2e7)
  y_q   = clamp((acc * m + 2^23) >> 24, 0, 255)       m = round(2^24 * s_in*s_w/s_out)
        (int64 multiply; clamping at 0 *is* the ReLU)
  actor: action = argmax(acc)  (shared scale, so the largest accumulator wins)
Flatten order before the first fc layer is (C, H, W), same as PyTorch.
"""
import numpy as np

SHIFT = 24
ROUND = 1 << (SHIFT - 1)
# (kind, kernel, stride) for the actor path; matches model.TinyActorCritic
LAYERS = [("conv", 5, 2), ("conv", 3, 2), ("conv", 3, 2), ("fc", None, None), ("actor", None, None)]


def _im2col(x, k, s):
    """x: (N, C, H, W) int -> (N, OH*OW, C*k*k) patches, ordered (C, ky, kx) like PyTorch."""
    n, c, h, w = x.shape
    oh, ow = (h - k) // s + 1, (w - k) // s + 1
    cols = np.empty((n, oh, ow, c, k, k), dtype=np.int64)
    for ky in range(k):
        for kx in range(k):
            cols[:, :, :, :, ky, kx] = x[:, :, ky:ky + s * oh:s, kx:kx + s * ow:s].transpose(0, 2, 3, 1)
    return cols.reshape(n, oh * ow, c * k * k), oh, ow


def requant(acc, m):
    """int32 accumulator -> uint8 activation (fixed-point multiply, round, ReLU, clamp)."""
    return np.clip((acc.astype(np.int64) * m + ROUND) >> SHIFT, 0, 255)


def forward(q, obs_u8, return_acc=False):
    """q: dict of quantised params (from quantize.py). obs_u8: (N, 4, 40, 64) uint8.
    Returns int actions (N,), and optionally the actor's int32 accumulators."""
    x = obs_u8.astype(np.int64)
    for i, (kind, k, s) in enumerate(LAYERS):
        w = q[f"w{i}"].astype(np.int64)          # conv: (OC, C, k, k); fc: (OUT, IN)
        b = q[f"b{i}"].astype(np.int64)
        if kind == "conv":
            cols, oh, ow = _im2col(x, k, s)
            acc = cols @ w.reshape(w.shape[0], -1).T + b          # (N, OH*OW, OC)
            y = requant(acc, q[f"m{i}"].astype(np.int64))
            x = y.reshape(x.shape[0], oh, ow, -1).transpose(0, 3, 1, 2)   # back to (N, C, H, W)
        else:
            if x.ndim > 2:
                x = x.reshape(x.shape[0], -1)                    # (C, H, W) flatten order
            acc = x @ w.T + b
            if kind == "actor":
                assert acc.max() < 2**31 and acc.min() >= -2**31, "int32 overflow"
                act = acc.argmax(-1)
                return (act, acc) if return_acc else act
            x = requant(acc, q[f"m{i}"].astype(np.int64))
    raise AssertionError("no actor layer")
