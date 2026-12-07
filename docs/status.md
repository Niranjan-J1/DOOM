Current phase:   2
Current bucket:  2.0 — Define Phase 2 goal — passed
Last result:     Goal fixed (D-008): E1M1, skill 1, reach exit, pixels-only int8 agent, ≥1/5 wins on device within 5 min
Next bucket:     2.1 — Ndless SDK toolchain in WSL2 Ubuntu — planned (awaiting approval)
Backlog:
- 2.2 Build nDoom 2.4 from this repo and run it on device
- 2.3 On-device input hook: nDoom driven by scripted (non-AI) input
- On-device FPS + frame-grab: capture nDoom's frame buffer, downsample, measure ms/frame
- PC env: ViZDoom on cluster with doom1.wad E1M1 skill 1; check how closely its frames match nDoom's (sim-to-device gap)
- Model/budget proposal: tiny CNN, int8, params/KB/MACs/ms per decision
- Confirm cluster GPU model/VRAM and Python version
- Define Phase 3 targets: fps, resolution, quality (before Phase 3)
- (optional) Persistent Ndless install
