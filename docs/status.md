Current phase:   2
Current bucket:  2.2 — Build nDoom 2.4 from this repo — passed
Last result:     ndoom_repo.tns built in WSL (GCC 14 + -fpermissive -fcommon) plays E1M1 on device
Next bucket:     2.3 — On-device input hook: scripted (non-AI) input — planned
Backlog:
- On-device FPS + frame-grab: capture nDoom's frame buffer, downsample, measure ms/frame
- PC env: ViZDoom on cluster with doom1.wad E1M1 skill 1; check how closely its frames match nDoom's (sim-to-device gap)
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
