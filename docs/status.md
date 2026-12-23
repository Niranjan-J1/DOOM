Current phase:   2
Current bucket:  2.9 — First PPO training run — in progress (smoke1 done; full1 next)
Last result:     smoke1 (3M tics, 13 min): progress 31/48 (pass target +10), deaths 0.92, no exits, KL tiny -> lr doubled (D-020)
Next bucket:     2.10 — Tune training until the agent exits E1M1 in ViZDoom
Backlog:
- Auxiliary 'enemy visible' prediction task (Lample & Chaplot 2017) if monsters stall it
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
