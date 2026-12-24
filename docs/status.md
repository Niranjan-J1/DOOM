Current phase:   2
Current bucket:  2.10 — Evaluation + robustness — in progress (eval.py written, awaiting run)
Last result:     full1 (50M tics, 2 chained jobs, resume OK): 1000/1000 exits in ViZDoom, 0 deaths, 112 decisions (12.8 s) per run; entropy ~0.03 (likely memorised route)
Next bucket:     2.11 — int8 quantisation + simulated eval of the int8 policy
Backlog:
- Auxiliary 'enemy visible' prediction task (Lample & Chaplot 2017) if monsters stall it
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
