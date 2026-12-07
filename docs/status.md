Current phase:   2
Current bucket:  2.1 — Ndless SDK toolchain in WSL2 Ubuntu — passed
Last result:     nspire-gcc (GCC 14.2.0) works in WSL; Ndless sample helloworld-sdl.tns builds
Next bucket:     2.2 — Build nDoom 2.4 from this repo — planned
Backlog:
- 2.2 Build nDoom 2.4 from this repo and run it on device
- 2.3 On-device input hook: nDoom driven by scripted (non-AI) input
- On-device FPS + frame-grab: capture nDoom's frame buffer, downsample, measure ms/frame
- PC env: ViZDoom on cluster with doom1.wad E1M1 skill 1; check how closely its frames match nDoom's (sim-to-device gap)
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
