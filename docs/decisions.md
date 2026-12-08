# Decision Log

### D-001: Freeze calculator OS at 6.2.0.333
Date:        2026-12-05
Phase/Bucket: 0
Decision:    Do not update the calculator OS. Install Ndless for 6.2.0.333.
Alternatives: Update to newer OS (6.3+).
Reason:      Ndless only works on specific OS versions; ndless.me lists 6.2.0.333 as supported, newer versions may not be, and TI OS updates generally cannot be rolled back. Also disable/ignore auto-update prompts in TI software.
Status:      Active

### D-002: Training compute = remote GPU cluster with 2-hour sessions
Date:        2026-12-05
Phase/Bucket: 0
Decision:    All training runs on the user's GPU cluster. Every training script must checkpoint regularly and resume cleanly, since sessions are capped at 2 hours. Laptop is for transfers, builds, and light testing only.
Alternatives: Train on laptop (no CUDA GPU; too slow for Phase 3).
Reason:      Only option with real GPU; session limit makes resumability a hard requirement.
Note (2026-12-07): Cluster = WATcloud Slurm, RTX 3090 24 GB, Python 3.10.12. The 2-hour limit is a self-chosen `--time`, not a cluster cap (compute partition allows 1 day). Checkpoint/resume stays required anyway.
Status:      Active

### D-003: Use TI-Nspire CX II Connect for file transfer
Date:        2026-12-05
Phase/Bucket: 1.2
Decision:    Transfer files with the free TI-Nspire CX II Connect web app (nspireconnect.ti.com, Chrome). Never use its Update OS button.
Alternatives: TI-Nspire Computer Link (not CX II compatible); Student Software 5.4 (needs a licence key / trial); WebTILP or N-Link (third-party; kept as fallbacks).
Reason:      Free, no install, and already verified working on this laptop. Limitation: it can only send to My Documents root, so files that need a subfolder have to be moved on the calculator.
Status:      Active

### D-004: Ndless r2023, standard (non-persistent) install
Date:        2026-12-05
Phase/Bucket: 1.3
Decision:    Use Ndless r2023 with the standard installer `ndless_installer_4.5.5-6.2.0-6.4.0.tns`. Reinstall manually after a reset.
Alternatives: Persistent installer (auto-loads at boot).
Reason:      Simplest option; the README warns the persistent install can cause reboot loops. Reinstalling takes seconds.
Status:      Active

### D-005: Shareware Doom Episode 1 (doom1.wad) as the game data
Date:        2026-12-06
Phase/Bucket: 1.4
Decision:    Use shareware DOOM1.WAD (Episode 1). On the calculator, use the `doom1.wad.tns` bundled with nDoom 2.4. Never commit WADs.
Alternatives: Freedoom (fully open, but not listed as supported by nDoom); registered DOOM.WAD / DOOM2.WAD (must be bought, can't be shared).
Reason:      Freely distributable, explicitly supported by nDoom, verified working on device. E1 maps are also a standard set for later agent training.
Status:      Active

### D-006: nDoom 2.4 (critor) as the baseline Doom engine
Date:        2026-12-06
Phase/Bucket: 1.4
Decision:    Use nDoom 2.4 by Critor (TI-Planet archive id=3889; source github.com/critor/ndoom, GPL-2.0).
Alternatives: nDoom 3.0 alpha (TI-Planet says nDoom 2 is more stable); other ports.
Reason:      Only maintained port with CX II screen support; prebuilt verified on device.
Status:      Active

### D-007: Close Phase 1 at "playable"; move toolchain + source build into Phase 2
Date:        2026-12-06
Phase/Bucket: 1 → 2
Decision:    Phase 1 exit criteria amended to "nDoom launches and is playable on device". The Ndless SDK toolchain, building nDoom from this repo, and an on-device input hook become the first Phase 2 buckets (after 2.0, goal definition).
Alternatives: Finish the original Phase 1 (toolchain, hello world, nDoom from source) before Phase 2.
Reason:      User decision. The build work is still required, because Phase 2 needs a modified nDoom running the agent on device. It is just filed under Phase 2, where it directly serves the agent.
Status:      Active

### D-008: Phase 2 goal definition
Date:        2026-12-06
Phase/Bucket: 2.0
Decision:    The agent must beat **E1M1 (shareware doom1.wad)** on **skill 1 ("I'm Too Young To Die")**. A win means **reaching and pressing the exit switch**; kills are optional. The agent sees **pixels only**: a downsampled grayscale screen, no game-state or memory reads, running int8 on device. **Pass = at least 1 of 5 on-device runs wins within 5 minutes of game time, with no PC connected.**
Alternatives: E1M2 or all of Episode 1; pixels plus game variables; game-state-only MLP; skill 3; kill requirements; higher success bars (3/5, 5/5).
Reason:      Smallest goal that is still an honest vision-based agent, and it builds directly toward Phase 3's frame-based net. E1M1 is short and linear, and skill 1 keeps the combat simple.
Status:      Active

### D-009: Calculator build environment = WSL2 Ubuntu 24.04 + Ndless SDK (master)
Date:        2026-12-07
Phase/Bucket: 2.1
Decision:    Build calculator code inside WSL2 Ubuntu 24.04 with the Ndless SDK built from source in ~/ndless (outside this repo) by phase2-agent/device/setup-sdk.sh. Toolchain: GCC 14.2.0, binutils 2.44, newlib 4.5.0.
Alternatives: Third-party Docker images with a prebuilt SDK (unverified source); Cygwin/MSYS on Windows (not the primary platform in the Ndless docs).
Reason:      Official, documented Linux path; reproducible from a script in the repo.
Status:      Active

### D-010: Vendor nDoom 2.4 source into the repo; build with GCC 14 compatibility flags
Date:        2026-12-07
Phase/Bucket: 2.2
Decision:    Copy critor/ndoom @ deca012 (GPL-2.0) into phase2-agent/device/ndoom/ and build it with build-ndoom.sh. Use `-fpermissive -fcommon` instead of patching old C code. List every local change in ndoom-build.md.
Alternatives: Git submodule (harder to patch); fix every warning in source (large diff for no gain); keep using the prebuilt (can't add the agent).
Reason:      The agent hook and inference must live inside nDoom. Flags restore the 2020 compiler behaviour with zero source changes. That subfolder stays GPL-2.0.
Status:      Active

### D-011: Agent action interface = 9-bit action bitmask, one per tic
Date:        2026-12-07
Phase/Bucket: 2.3
Decision:    The agent controls nDoom through `agent_action_t agent_act(int tic)` returning bits FORWARD, BACK, TURN_L, TURN_R, STRAFE_L, STRAFE_R, FIRE, USE, RUN. It is applied every game tic via the same path as manual keys. Z toggles AI mode. Which subset/combinations the neural net outputs gets decided with the model.
Alternatives: Injecting fake keypresses at the Ndless keyboard level; writing ticcmd_t directly.
Reason:      Same code path for human and agent, so the game can't tell them apart. Bitmask maps 1:1 onto ViZDoom's button list for training.
Status:      Active

### D-012: Agent observation = 64×40 grayscale from screens[0], 5×5 block mean
Date:        2026-12-07
Phase/Bucket: 2.4
Decision:    Each tic the agent gets a 64×40 uint8 grayscale image. It is downsampled from Doom's 320×200 8-bit palette frame (`screens[0]`, which includes the status bar and HUD text) by 5×5 block averaging of BT.601 luma from the base PLAYPAL palette. Integer-only.
Alternatives: Point sampling (cheaper, but aliased/noisy); 80×50 or 40×25; cropping out the status bar; reading the 16-bit LCD output.
Reason:      An exact integer factor (5), cheap with a LUT, and the same transform is easy to reproduce on ViZDoom's 320×200 frames for training. Revisable after the sim-to-device comparison and once the grab cost is measured.
Status:      Active
