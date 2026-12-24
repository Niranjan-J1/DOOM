Current phase:   2
Current bucket:  2.12 — Export int8 policy to C headers — passed
Last result:     headers exported: 44.0 KB, parse-back 2400/2400, checksum -115930 matches in C, nspire-gcc -Wall -Wextra clean
Next bucket:     2.13 — C int8 inference engine (host + device self-test vs golden vectors) — planned
Backlog:
- Auxiliary 'enemy visible' prediction task (Lample & Chaplot 2017) if monsters stall it
- Learning experiment: no shaping + curiosity bonus vs shaped reward (compare)
- (minor) ARMS panel differs between ViZDoom and nDoom (D-015)
- (if needed) domain randomization if the policy is sensitive on device
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
