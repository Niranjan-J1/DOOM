Current phase:   2
Current bucket:  2.11 — int8 quantisation + int8 eval — passed (deployment model: full1-dr int8, D-024)
Last result:     full1-dr int8: 120/120 exits over all 6 robustness conditions, 99.5% held-out agreement, 44.0 KB
Next bucket:     2.12 — Export the int8 policy to C headers (weights + golden vectors) — planned
Backlog:
- Auxiliary 'enemy visible' prediction task (Lample & Chaplot 2017) if monsters stall it
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
