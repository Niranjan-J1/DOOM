Current phase:   2
Current bucket:  2.13 — C int8 inference engine — awaiting test (host PASS 4/4; device T-key test pending)
Last result:     host self-test PASS 4/4 (bit-exact vs qnet.py), 550 us/decision on laptop; device build OK, 609,712 B
Next bucket:     2.14 — Benchmark inference on the calculator (ms per decision)
Backlog:
- Auxiliary 'enemy visible' prediction task (Lample & Chaplot 2017) if monsters stall it
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
