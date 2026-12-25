Current phase:   2
Current bucket:  2.14 — Benchmark inference on the calculator — passed (pending T re-check on the -O3 build)
Last result:     15.6 ms/decision on device (was 60.6; -O3 + inlined layers), 37 tics/s, 9 decisions/s, 37 FPS in live mode
Next bucket:     2.15 — Wire the network into agent_act() (AI mode plays with the trained policy)
Backlog:
- (minor) Live-mode FPS 37 vs 65-74 in 2.4: find the extra cost (D-027)
- Auxiliary 'enemy visible' prediction task (Lample & Chaplot 2017) if monsters stall it
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
