Current phase:   2
Current bucket:  2.10 — Evaluation + robustness — passed (D-021 bar met)
Last result:     eval full1: b 20/20, c 17/20, d 20/20, e 20/20, f 14/20 (pass: >=80% b-e, >=50% f); failures mostly timeouts
Next bucket:     2.11 — int8 quantisation + simulated eval of the int8 policy
Backlog:
- Auxiliary 'enemy visible' prediction task (Lample & Chaplot 2017) if monsters stall it
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
