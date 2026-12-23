Current phase:   2
Current bucket:  2.8 — Shaped reward in env.py + exploit tests — awaiting test
Last result:     2.7 passed: cluster (official WAD) matches laptop exactly — 286×176 grid, 14,775 reachable, spawn→exit 4,765 units
Next bucket:     2.9 — First PPO training run (frame stack, frame skip, action set)
Backlog:
- First RL training run (PPO, single readable file), after 2.8
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
