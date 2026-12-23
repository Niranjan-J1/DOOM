Current phase:   2
Current bucket:  2.8 — Shaped reward in env.py + exploit tests — passed
Last result:     2.8 passed: spin 0.000, loops pay only net displacement, suicide -10 no bonus, random small; oracle walked to 187 units from exit (+46.3), then died to monsters
Next bucket:     2.9 — First PPO training run (frame stack, frame skip, action set)
Backlog:
- First RL training run (PPO, single readable file), after 2.8
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
