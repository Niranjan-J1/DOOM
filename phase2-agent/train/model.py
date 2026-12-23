"""Bucket 2.9 (D-019): tiny actor-critic CNN, sized for the calculator.

  input  (4, 40, 64) uint8 frame stack, scaled to [0, 1]
  conv 4->8   5x5 s2  -> (8, 18, 30)
  conv 8->16  3x3 s2  -> (16, 8, 14)
  conv 16->32 3x3 s2  -> (32, 3, 6)  = 576 features
  fc 576->64
  actor  64->10  (action logits -> pi(a|o))     <- deployed on the calculator
  critic 64->1   (value V(o))                    <- training only

Run `python model.py` to print the budget (params, KB at int8, MACs per decision).
"""
import numpy as np
import torch
import torch.nn as nn

from agent_env import N_ACTIONS, OBS_SHAPE


def layer_init(layer, std=np.sqrt(2), bias=0.0):
    nn.init.orthogonal_(layer.weight, std)     # standard PPO init: stable early training
    nn.init.constant_(layer.bias, bias)
    return layer


class TinyActorCritic(nn.Module):
    def __init__(self, n_actions=N_ACTIONS):
        super().__init__()
        c = OBS_SHAPE[0]
        self.body = nn.Sequential(
            layer_init(nn.Conv2d(c, 8, 5, stride=2)), nn.ReLU(),
            layer_init(nn.Conv2d(8, 16, 3, stride=2)), nn.ReLU(),
            layer_init(nn.Conv2d(16, 32, 3, stride=2)), nn.ReLU(),
            nn.Flatten(),
            layer_init(nn.Linear(32 * 3 * 6, 64)), nn.ReLU(),
        )
        # small std -> near-uniform action probabilities at the start (even exploration)
        self.actor = layer_init(nn.Linear(64, n_actions), std=0.01)
        self.critic = layer_init(nn.Linear(64, 1), std=1.0)

    def forward(self, obs_uint8):
        h = self.body(obs_uint8.float() / 255.0)
        return self.actor(h), self.critic(h).squeeze(-1)


def budget(model=None):
    """Params, int8 KB and multiply-accumulates per decision (actor path only)."""
    model = model or TinyActorCritic()
    x = torch.zeros(1, *OBS_SHAPE, dtype=torch.uint8).float()
    macs, rows = 0, []
    for layer in list(model.body) + [model.actor]:
        if isinstance(layer, nn.Conv2d):
            y = layer(x)
            k = layer.kernel_size[0] * layer.kernel_size[1] * layer.in_channels
            m = y.numel() * k
            rows.append((f"conv {layer.in_channels}->{layer.out_channels} {layer.kernel_size[0]}x"
                         f"{layer.kernel_size[1]} s{layer.stride[0]}", tuple(y.shape[1:]),
                         sum(p.numel() for p in layer.parameters()), m))
            macs += m
            x = y
        elif isinstance(layer, nn.Linear):
            x = x.flatten(1) if x.dim() > 2 else x
            y = layer(x)
            m = layer.in_features * layer.out_features
            rows.append((f"fc {layer.in_features}->{layer.out_features}", tuple(y.shape[1:]),
                         sum(p.numel() for p in layer.parameters()), m))
            macs += m
            x = y
        else:
            x = layer(x)
    actor_params = sum(r[2] for r in rows)
    print(f"{'layer':<22}{'output':<16}{'params':>8}{'MACs':>10}")
    for name, shape, p, m in rows:
        print(f"{name:<22}{str(shape):<16}{p:>8}{m:>10}")
    print(f"actor path: {actor_params} params = {actor_params / 1024:.1f} KB at int8, "
          f"{macs / 1e6:.2f} M MACs per decision")
    print(f"critic head (training only): {sum(p.numel() for p in model.critic.parameters())} params")
    return actor_params, macs


if __name__ == "__main__":
    budget()
