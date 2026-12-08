Current phase:   2
Current bucket:  2.4 — On-device frame grab + timing — passed
Last result:     nDoom ~65–74 FPS (~14 ms/tic) with overlay; 64×40 grab = 2257 µs; thumbnail recognisable (occasional flicker)
Next bucket:     2.4 — On-device frame grab + timing (FPS, downsample cost) — planned
Backlog:
- PC env: ViZDoom on cluster with doom1.wad E1M1 skill 1; check how closely its frames match nDoom's (sim-to-device gap)
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
