Current phase:   2
Current bucket:  2.7 — Walking-distance map of E1M1 (reward shaping) — awaiting test
Last result:     2.6 passed: with 4:3 view (D-015), ViZDoom vs device 64×40 mean diff 3.9 / 3.5 (spawn / turned), port check OK on real device frames
Next bucket:     2.8 — Shaped reward in env.py + exploit tests (spin, back-and-forth, random)
Backlog:
- First RL training run (PPO, single readable file), after 2.8
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
