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

### D-013: Training WAD = official shareware v1.9 IWAD + nDoom's WAD loaded on top
Date:        2026-12-21
Phase/Bucket: 2.5
Decision:    ViZDoom loads the official shareware doom1.wad v1.9 (IWAD, 4,196,020 B, MD5 f0cefca49926d00903cf57551d901abe) as the base game and nDoom's bundled doom1.wad.tns (PWAD, 3,399,094 B, stored on the cluster as doom1_ndoom.wad) on top via the scenario/PWAD path, so every graphic comes from the calculator's copy. The calculator keeps using nDoom's file unchanged. Refines D-005.
Evidence:    tools/wad_compare.py: PLAYPAL, COLORMAP and all 10 E1M1 map lumps are byte-identical. nDoom's WAD is shareware v1.8 with sound/music removed (DEMO1 version byte 108 vs 109; 124 sound/music lumps only in the official WAD). 33 shared lumps differ: demos, status-bar graphics (STBAR, STARMS, STTNUM*), intermission digits (WI*), and floor textures FLOOR4_8, FLOOR5_1, FLOOR5_2 (all used in E1M1, ~every pixel different) and FLOOR5_3 (not used). nDoom's FLOOR5_1 is 4,680 B instead of 4,096.
Alternatives: Official v1.9 alone (E1M1 floors and status bar would differ from the device); nDoom's WAD alone (PWAD header, no IWAD for ViZDoom to identify the game); finding an official v1.8 shareware IWAD (extra download, same result as the overlay).
Reason:      The overlay gives training exactly the calculator's pixels with no extra downloads. Bucket 2.6 confirms the rendered frames match, including how ViZDoom handles the odd-sized FLOOR5_1.
Status:      Active

### D-014: Training environment = ViZDoom 1.2.4 on the cluster, palette-index frames
Date:        2026-12-21
Phase/Bucket: 2.5
Decision:    Train against ViZDoom 1.2.4 (pip wheel, Python 3.10, numpy 1.26.4, pinned in phase2-agent/train/requirements.txt). Frames come as RES_320X200 + DOOM_256_COLORS8 (raw palette indices, same format as nDoom's screens[0]) and go through obs.py, an integer-exact port of agent_obs.c. Buttons map 1:1 onto D-011's bits (MOVE_FORWARD, MOVE_BACKWARD, TURN_LEFT, TURN_RIGHT, MOVE_LEFT, MOVE_RIGHT, ATTACK, USE, SPEED). Rendering matches nDoom: full HUD, weapon, messages; no crosshair, decals or particles. Episode timeout 10,500 tics (D-008). env.py exposes reset()/step() with the Gymnasium 5-tuple but does not subclass Gymnasium.
Alternatives: ViZDoom 1.3.3 (newer; 1.2.4 installed cleanly and was verified first, upgrade can be its own decision); RGB/GRAY8 screen formats (would need a different grayscale conversion than the device); Gymnasium wrapper class (extra layer we don't need yet).
Reason:      Verified on compute node delta-slurm1: runs headless, loads both WADs, player spawns at E1M1's start (1056, -3616). Palette-index frames let training reuse the calculator's exact downsample.
Status:      Active

### D-015: ViZDoom renders 4:3 to match nDoom; measured sim-to-device gap accepted
Date:        2026-12-22
Phase/Bucket: 2.6
Decision:    env.py passes "+vid_aspect 3 +vid_nowidescreen 1" so ViZDoom renders 320x200 with vanilla Doom's 4:3 field of view. With that, the remaining ViZDoom-vs-nDoom difference is accepted for training. Pass threshold for this comparison: 3D-view 64x40 mean difference <= 8 (of 255).
Evidence:    Two device dumps (P key, agentdumpN.tns) reproduced in ViZDoom at the same position, angle and tic (capture_vizdoom.py), compared with compare_frames.py:
             - Before the fix (16:10 field of view): spawn view 64x40 mean diff 13.8, 25.5% of full-frame 3D pixels identical. FAIL.
             - After: spawn view (tic 377, 90.00 deg) 64x40 mean 3.9, max 32, 87.4% within 8; turned view (tic 1290, 146.25 deg) mean 3.5, max 33, 91.7% within 8. Status bar 64x40 mean 1.0-1.2.
             - obs.py == the calculator's own 64x40 obs on both real device frames (port check OK).
             Remaining difference: 1-pixel edge rasterization between the two engines (mostly averaged away at 64x40) and the ARMS panel (ViZDoom lights weapon numbers 2-7, nDoom shows only 2).
Alternatives: Accept the 16:10 view (agent would train on a wider view than it plays); fix the ARMS panel now (small area, not worth it yet); domain randomization (kept in reserve if the policy proves sensitive on device).
Reason:      The gap is now a few gray levels at the resolution the agent actually sees, well under the threshold.
Status:      Active

### D-016: Shaped reward = potential-based progress along E1M1's walking distance to the exit
Date:        2026-12-22
Phase/Bucket: 2.7
Decision:    The training reward (wired up in 2.8) uses Phi(s) = -walking_distance_to_exit(player position), with shaping term Phi(s') - Phi(s) per step. The distance map comes from phase2-agent/train/mapgrid.py: 16-unit grid (offset 5.3 units off Doom's 8/16 lattice), 8 neighbours, Dijkstra run once from the exit switch (line special 11) over reversed edges. Walkable moves: no one-sided or impassable wall crossed, step-up <= 24, headroom >= 56; door sectors and remotely moved sectors count as open. PC-side only: the agent still sees pixels only (D-008); the calculator never uses the map.
Evidence:    E1M1: grid 286x176, 14,775 reachable cells, spawn (1056, -3616) -> exit walking distance 4,765 units; picture shows the real route (start room -> nukage room -> zigzag room -> stairs -> exit room), no leaks outside the map.
Alternatives: Straight-line distance to the exit (pulls the agent into walls); hand-placed waypoints (cruder, gets stuck between checkpoints); curiosity/exploration bonus with no shaping (kept as a later comparison experiment); BFS with 4 neighbours (staircase paths, distorts diagonal progress); Bellman-Ford (only needed for negative costs; slower).
Reason:      Potential-based shaping (Ng, Harada & Russell 1999) gives a dense signal without changing which policy is optimal and can't be farmed by looping: any path back to the same cell nets zero shaping reward.
Note (2026-12-23, Bucket 2.8): added player-radius clearance (grid points within 16 units of a solid wall are off-limits), because the 2.8 oracle agent stalled where the map allowed gaps narrower than the player's 32-unit body. New E1M1 numbers: 12,956 reachable cells, spawn -> exit 4,813 units. The spawn room's east side into the big room is a window (line 29, impassable flag), so the route correctly goes via the north corridor.
Note (2026-12-23, Bucket 2.8): solid decorations placed on skill 1 (18 on E1M1: barrels, lamps, columns, candelabras) are obstacles too, with Doom's square collision boxes. The oracle had stalled against a barrel at (1312, -3264) blocking the walkway beside the window; the route now passes it with 17 units to spare. Monsters are ignored (they move and die). 12,784 reachable cells, spawn -> exit still 4,813 units.
Status:      Active

### D-017: Training reward weights and shaping form
Date:        2026-12-23
Phase/Bucket: 2.8
Decision:    env.py default reward = progress + exit + death + time, per tic:
             progress = (dist_before - dist_after) / 100 (whole route ~ +47.7);
             exit = +50; death = -10; time = -0.0005 (full timeout -5.25).
             Shaping uses the gamma=1 form Phi(s') - Phi(s) with Phi = -dist/100, and no shaping on the final tic.
             Distance is a bilinear blend of the reachable surrounding grid points (smooth next to walls).
             env.py also offers reward="sparse" (+1 at exit) for comparison experiments.
             Reward parts are returned in info["parts"] for logging.
Alternatives: Textbook gamma*Phi(s') - Phi(s) (pays (gamma-1)*Phi per tic for being far away, and with Phi(terminal)=0 pays ~+47.7 for dying at spawn: policy-invariant in theory, confusing in practice);
              nearest-grid-point lookup (up to ~30-unit jumps next to walls);
              larger time penalty (could make dying early look attractive vs. a long timeout).
Reason:      Loops net exactly 0 (telescoping), dying has no hidden bonus, the exit is worth more than merely getting close, and a gentle time cost prefers faster routes.
             Laptop unit tests: out-and-back path nets 0.000000000; death tic = -10.0005; in-map 4-unit steps change distance by at most 7.9 units.
Status:      Active (weights may be retuned during training; any change gets a new entry)

### D-018: ML framework = PyTorch 2.5.1 on the cluster GPU
Date:        2026-12-23
Phase/Bucket: 2.9
Decision:    Train with PyTorch 2.5.1 (PyPI build, bundles the CUDA 12.4 runtime) on WATcloud's RTX 3090, via sbatch jobs (train.sbatch: 1 GPU, 10 CPUs, 16 GB, 2 h, checkpoint on Slurm's USR1 warning). matplotlib 3.9.2 for learning curves. The calculator never sees PyTorch: a later export script turns weights into an int8 C header (CLAUDE.md convention).
Alternatives: JAX (fast but less readable for learning); Stable-Baselines3 (a black box, against the learning goal); TensorFlow.
Reason:      Standard, readable, autograd for the PPO loss, and CUDA on the cluster. The CUDA 12.4 build should run on the 13.0 driver (to verify at install).
Note (2026-12-23): verified: torch 2.5.1 sees the GPU (cuda True, RTX 2080 Ti assigned). PyTorch + CUDA libs (~4-5 GB) exceeded the /home quota (home already ~18 GB), so the venv now lives at /mnt/wato-drive2/niran12/nspire-doom/venv with a symlink at ~/nspire-doom/.venv (all commands unchanged); pip cache at /mnt/wato-drive2/niran12/pip-cache. This amends CLAUDE.md §6's 'venv in /home' rule for this project.
Status:      Active

### D-019: Agent interface and first PPO setup
Date:        2026-12-23
Phase/Bucket: 2.9
Decision:    Actions: 10 combos, each a D-011 bitmask: fwd+run, fwd+run+left, fwd+run+right, left, right, back, strafe L, strafe R, fire, use.
             Frame skip 4 (action held 4 tics, rewards summed); frame stack 4 -> observation (4, 40, 64) uint8.
             Network (TinyActorCritic): conv 4->8 5x5 s2, conv 8->16 3x3 s2, conv 16->32 3x3 s2, fc 576->64, actor 64->10, critic 64->1 (training only).
             Budget (actor path, estimate): ~44k params ~ 44 KB int8, ~0.7 M MACs per decision, ~9 KB peak activations, ~10-15 ms per decision on the calculator (?) against a 114 ms decision interval (4 tics at 35 Hz). To be measured in a benchmark bucket.
             PPO: 8 envs x 128 decisions per update, gamma 0.99, GAE lambda 0.95, clip 0.1, entropy 0.01, value coef 0.5, 4 epochs x 4 minibatches, Adam lr 2.5e-4 decaying linearly, grad clip 0.5, rewards / 10 inside PPO, truncation bootstrap gamma*V(final obs). Checkpoint every 10 min and on time-up.
Alternatives: all 512 bitmasks (mostly useless combos, slow exploration); frame skip 1 (4x more decisions, harder credit assignment, USE needs press/release); single frame (can't see motion); recurrent network (more state on device, harder to quantise); bigger CNN (budget).
Reason:      Smallest setup that can see motion, act sensibly and fit the calculator, using PPO's standard, well-tested defaults so the first run isolates "does it learn" from tuning questions.
Note (2026-12-23): frame skip now runs inside ViZDoom (make_action(buttons, 4), render_all_frames off): same observations, and progress telescopes so rewards are identical, except that an episode ending mid-skip charges the full 4-tic time cost (~0.001) and drops that skip's partial progress (<= ~0.5). Done for speed (the 3 skipped frames were rendered and downsampled, then discarded).
Status:      Active

### D-020: PPO learning rate 2.5e-4 -> 5e-4; first full run = 50M tics over two chained 2 h jobs
Date:        2026-12-23
Phase/Bucket: 2.9
Decision:    ppo.py default lr = 5e-4 (still decays linearly to 0). Full run "full1": --total-tics 50,000,000, two sbatch jobs chained with --dependency=afterany, same run name, so job 2 resumes from job 1's checkpoint (tests D-002 resume for real). episodes.csv now logs each episode's end position and walking distance to the exit; plot_deaths.py maps them.
Evidence:    smoke1 (3M tics, lr 2.5e-4): approx KL ~0.0005-0.001 per update (PPO typically runs 0.005-0.02), so updates were very conservative; progress 15 -> 31 of ~48, deaths 0.65 -> 0.92, no exits, still improving when lr reached 0.
Alternatives: keep 2.5e-4 (slow); 1e-3 (risk of unstable updates in one jump); one 2 h job (~28M tics, no resume test).
Reason:      Doubling is a moderate step with lots of KL headroom; watch that KL stays below ~0.02. Death locations decide the 2.10 fix (monster reward, auxiliary enemy task, or just more training).
Status:      Active

### D-021: Robustness evaluation protocol (set before seeing results)
Date:        2026-12-24
Phase/Bucket: 2.10
Decision:    eval.py plays greedy (argmax) episodes, 20 per condition: a) training seeds; b) new seeds; c) random 0-35 tic wait at start; d) random +-10 deg start angle; e) per-episode brightness/contrast jitter (gain 1+-0.15, offset +-15 levels); f) b+c+d+e combined. Pass = exit rate >= 80% in each of b-e and >= 50% in f. If not met: fine-tune from the trained checkpoint with the same perturbations during training (ppo.py --init-from + perturbation flags; domain randomization, plus sticky actions), then re-evaluate.
Alternatives: trust training return (measures exploitation of the training distribution, not robustness); evaluate only on the device (slow, few trials, hard to diagnose); sampled-action evaluation (the calculator will act greedily).
Reason:      The device differs from training in RNG (vanilla P_Random table vs ZDoom's generator), start timing, and pixels (measured gap 3.9/255; jitter uses ~4x margin). A memorised button sequence fails these; a real policy shouldn't. Thresholds fixed in advance so results can't move the goalposts.
Result (2026-12-24, full1 checkpoint): a 20/20, b 20/20, c 17/20 (1 death, 2 timeouts), d 20/20, e 20/20 (slower: 15.5 s vs 12.8 s), f 14/20 (1 death, 5 timeouts, 23.6 s). Worst of b-e 85% >= 80%, f 70% >= 50%: PASS.
Status:      Active

### D-022: Domain-randomization fine-tune "full1-dr" (run in parallel with 2.11)
Date:        2026-12-24
Phase/Bucket: 2.10
Decision:    Fine-tune from full1/checkpoint.pt for 15M tics with all perturbations on during training: random 0-35 tic wait, +-10 deg start, gain 1+-0.15 / offset +-15 brightness, sticky actions p=0.25; lr 2.5e-4 (half of D-020: starting from a good policy, avoid knocking it over), other PPO settings unchanged. Keep whichever of full1 / full1-dr scores better on eval.py (D-021) for quantisation and the device.
Alternatives: stop at full1 (passes D-021, but only 70% on combined perturbations and slower when perturbed); retrain from scratch with randomization (hours instead of ~45 min).
Reason:      The device differs in timing, RNG and pixels all at once (like condition f), plus int8 rounding still to come. Extra margin is cheap. Sticky actions are only used in training (the device acts every decision).
Status:      Active

### D-023: int8 quantisation scheme (post-training, integer-only inference)
Date:        2026-12-24
Phase/Bucket: 2.11
Decision:    Actor path only (critic not deployed). Weights int8 symmetric (-127..127), per output channel for conv/fc layers, per-tensor for the actor layer (so argmax over its int32 accumulators is the action). Activations uint8 (post-ReLU, zero point 0), per-layer scale = 99.99th percentile on ~4,800 calibration frames / 255. Input frames used as-is (uint8, scale 1/255). Biases int32 = round(b / (s_in * s_w)). Requantisation: y = clamp((acc * m + 2^23) >> 24, 0, 255) with per-channel int32 m = round(2^24 * s_in * s_w / s_out); int64 product; the clamp is the ReLU. Flatten order (C, H, W). qnet.py is the bit-exact reference the C code must match.
Alternatives: float on device (no FPU: software float far too slow); int16 (2x memory, not needed if int8 agrees); per-tensor weight scales everywhere (crushes small filters); quantisation-aware training first (more work; only if post-training agreement < 98% or int8 eval drops).
Reason:      Integer-only, cheap on an ARM926 (SMULL for the 64-bit product), standard scheme (TFLite/gemmlowp style), ~45 KB total. Pass for 2.11: >= 98% action agreement on held-out frames and int8 eval meets the D-021 bar.
Result (2026-12-24, full1): rounding error 0.39% of max |w| per layer (= half an int8 step, as expected); activation ranges 4.2 / 5.3 / 8.6 / 27.3; 44,064 B weights + 520 B biases + 480 B multipliers = 44.0 KB. Action agreement 98.77% calibration, 98.88% held-out. int8 eval: a 20/20, b 20/20, c 17/20, d 20/20, e 18/20, f 15/20 (float: 20, 20, 17, 20, 20, 14) -> meets D-021. PASS.
Status:      Active

### D-024: Deployment model = full1-dr, int8
Date:        2026-12-24
Phase/Bucket: 2.11
Decision:    The policy exported to the calculator is runs/full1-dr/int8/qparams.npz (full1 fine-tuned 15M tics with domain randomization per D-022, quantised per D-023). 44.0 KB.
Evidence:    full1-dr int8: 120/120 exits over conditions a-f (20 each), 0 deaths, 0 timeouts; mean 13.5 s (training conditions) to 18.3 s (all perturbations). Float full1-dr also 20/20 everywhere. Held-out action agreement 99.50% (full1: 98.88%); activation ranges smaller (21.1 vs 27.3 in the fc layer). full1 int8 for comparison: c 17/20, e 18/20, f 15/20.
Alternatives: full1 int8 (passes D-021 but weaker on timing and combined perturbations); more fine-tuning (no failures left to fix at n=20).
Reason:      Strictly better on every robustness condition, in float and int8; costs ~0.7 s per run versus full1 (13.5 vs 12.8 s), well inside the 5-minute limit.
Status:      Active

### D-025: Model export format = generated C headers + golden vectors (not committed)
Date:        2026-12-24
Phase/Bucket: 2.12
Decision:    tools/export_c.py turns <run>/int8/qparams.npz into agent_net_weights.h (static const int8 weights in qnet layout: conv [out][in][ky][kx], fc [out][in]; int32 biases and requant multipliers; shape #defines; SHIFT 24; action -> D-011 bitmask table; source path + sha256 in a comment) and agent_net_golden.h (#ifdef AGENT_NET_SELFTEST: 4 held-out frame stacks with expected action, 10 actor accumulators and per-layer activation sums). The script re-parses its own header text and must reproduce qnet.forward exactly on the golden inputs and all held-out frames. tools/check_headers.c compiles both headers with host gcc (prints sizes + weight checksum, must match the script) and nspire-gcc -Wall -Wextra. The generated headers are gitignored model artifacts; they are produced on the cluster and copied into phase2-agent/device/ndoom/source/.
Alternatives: binary blob loaded at runtime from a .tns file (needs a file-format parser on device and a second file to transfer); committing generated headers (model artifacts, like checkpoints, against CLAUDE.md); no golden data (no way to localise a C-engine bug on the calculator).
Reason:      Simplest path that matches CLAUDE.md ("a single script turns a trained model into a C header... the calculator never parses framework formats"), self-verifying, and gives 2.13 a layer-by-layer answer key. Size: ~44 KB of network data; golden ~41 KB, dropped from the final build by not defining AGENT_NET_SELFTEST.
Result (2026-12-24, full1-dr int8, qparams sha256 4be4be7bc1d0a7a9): parse-back 2400/2400 held-out + golden identical; 44,064 B int8 + 250 int32 = 45,064 B (44.0 KB); weight checksum -115930 in Python and C; golden actions 0, 2, 7, 1 (fwd, fwd+right, strafe_r, fwd+left); nspire-gcc -Wall -Wextra clean; without AGENT_NET_SELFTEST the golden arrays are absent (as intended). PASS.
Status:      Active

### D-026: On-device inference engine = plain C, direct convolution, static buffers
Date:        2026-12-24
Phase/Bucket: 2.13
Decision:    phase2-agent/device/ndoom/source/agent_net.c implements qnet.py in C99: conv layers as direct nested loops (no im2col), int32 multiply-accumulate, int64 only for the requant product ((acc*m + 2^23) >> 24, clamp 0..255 = ReLU), fc + actor as dot products, action = first index of the max actor accumulator. Activations channel-major (C, H, W). All buffers static (~6.8 KB), no allocation. agent_net_selftest() (only with -DAGENT_NET_SELFTEST) checks the 4 golden inputs at every layer and reports the first mismatch; in nDoom the T key runs it, shows the result as a game message and writes agentnet_selftest.tns next to the WAD. build-ndoom.sh stops with a clear message if the generated headers are missing. The same agent_net.c is built on the laptop (tools/host_selftest.c) before the device.
Alternatives: im2col + matrix multiply (extra copy and memory, no speed benefit without SIMD); hand-written ARM assembly (premature: measure first in 2.14); fixed-point float emulation (not needed: the scheme is already integer).
Reason:      Simplest code that is bit-exact with the reference; integer sums are order-independent so loop order can't change results; no dynamic memory (CLAUDE.md).
Result (2026-12-24): host self-test PASS 4/4; on the calculator (TI-Nspire CX II, nspire-gcc -Os, ndoom_repo.tns 609,712 B) the T key shows NET SELFTEST PASS 4/4: bit-exact with qnet.py on the device. PASS.
Status:      Active

### D-027: Measured on-device inference cost; build agent_net.c with -O3
Date:        2026-12-24
Phase/Bucket: 2.14
Decision:    agent_net.c is compiled with -O3 -funroll-loops (rest of nDoom stays -Os) and its layer functions are always_inline, so kernel sizes/strides are compile-time constants. Measured on the TI-Nspire CX II: 15.6 ms per decision (128 in 2 s), i.e. 14% of the 114 ms decision interval. Live mode (net every 4 tics on the real screen): game 37 tics/s (nominal 35), 9 decisions/s, 37 FPS.
Evidence:    Before (all -Os, out-of-line layers): 60.6 ms/decision (33 in 2 s), ~35 CPU cycles per multiply-add. After: ~9 cycles per MAC; 3.9x faster on device vs 1.6x on the laptop host. Host self-test PASS 4/4 after the change.
Alternatives: hand-written ARM assembly / DSP (SMLABB) kernels (not needed: already well under the 40 ms bar); frame skip 6-8 or a smaller net (would need retraining).
Reason:      Pass bar (<= 40 ms, game speed intact) met with a two-line build change; arithmetic unchanged so results stay bit-exact. Open item: FPS 37 with live mode vs 65-74 in 2.4 is more than the net's ~14% CPU share explains; game logic is unaffected (FPS >= tics/s), investigate later if smoothness matters.
Status:      Active

### D-028: The trained int8 policy drives nDoom in AI mode
Date:        2026-12-24
Phase/Bucket: 2.15
Decision:    agent_act(tic) (agent.c) replaces the 2.3 scripted agent: once per 4-tic block (tic >> 2 changes) it pushes the latest agent_obs into a rolling 4-frame stack (oldest first; first decision fills all 4 slots), runs agent_net_act() and holds that action's D-011 bitmask for the block. Z switching AI mode on calls agent_reset(); the agent waits for a frame grabbed after the reset (agent_obs_seq). The AI overlay shows the current action name, FPS and tics/s; the 2.4 grab benchmark no longer blocks AI start. Live mode (M) doesn't run the net again while AI mode is on.
Evidence:    tools/host_agent_test.c (stub network): decisions at tics 1, 4, 8, 12, 16; stacks 1111, 1114, 1148, 14812, 481216 (oldest->newest, 4 tics apart, matching ViZDoom frame skip 4); buttons held between decisions; stale pre-reset frame ignored. Engine host self-test still PASS 4/4. ndoom_repo.tns 614,904 B.
Alternatives: decide every tic (4x CPU, not what the policy was trained for); run the net in I_Flip (couples decisions to frame rate instead of game tics).
Reason:      Reproduces the training interface exactly (D-019): same decision rate, frame spacing, frame order and episode start.
Status:      Active
