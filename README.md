# Doom-playing RL agent on a TI-Nspire CX II

A reinforcement learning agent that plays Doom (E1M1, "Hangar") **on a graphing calculator**.
It is trained on a GPU cluster in ViZDoom, converted to an 8-bit integer network, and run in
plain C inside nDoom on a TI-Nspire CX II CAS. The agent sees only a 64×40 grayscale image.
It never reads game state.

## Results so far

| | |
|---|---|
| Policy size | 44 KB (int8 weights), 44k parameters, 0.68 M multiply-adds per decision |
| Speed on the calculator | 15.6 ms per decision (budget: 114 ms; it decides every 4 game tics) |
| Accuracy of the C port | bit-exact with the Python reference, checked on the device |
| Simulation (ViZDoom), int8 policy | 120/120 exits across 6 robustness conditions (new seeds, random start delay, start angle, brightness changes, all combined) |
| On the calculator | beat E1M1 from the spawn with no input (formal 5-run trial pending) |
| Limitation | trained on E1M1 only. On E1M2 it wanders in circles. |

Next goal: a perfect run of E1M1 (100% kills, items and secrets, no damage).

## How it works

```
ViZDoom (PC/cluster)                         TI-Nspire CX II (nDoom + Ndless)
--------------------                         --------------------------------
320x200 palette frame                        320x200 palette frame (screens[0])
  -> 64x40 grayscale (obs.py)    identical      -> 64x40 grayscale (agent_obs.c)
  -> stack of last 4 frames                     -> stack of last 4 frames
  -> PPO training (ppo.py)                      -> int8 CNN in C (agent_net.c)
  -> int8 quantisation (quantize.py)            -> 1 of 10 button combos, held 4 tics
  -> C headers (tools/export_c.py)  ------->
```

Key choices (details and reasons in `docs/decisions.md`):

- **Observation:** 64×40 grayscale, a 5×5 block mean of the 320×200 frame, with the same
  integer maths on both sides. The last 4 frames are stacked so the network can see motion.
- **Actions:** 10 combinations of the calculator's movement buttons (forward, turn, strafe,
  fire, use). One decision every 4 tics (frame skip 4).
- **Reward:** progress along the *walking* distance to the exit switch, computed from the map
  with Dijkstra. It is potential-based, so running in circles earns nothing. Plus +50 at the
  exit, −10 on death and a small cost per tic.
- **Network:** 3 conv layers and 1 fully connected layer, plus a 10-way action head (and a value
  head used only in training). Trained with PPO on 8 parallel games.
- **Robustness:** fine-tuned with domain randomization (random start delay and angle, brightness
  jitter, sticky actions) because the calculator's Doom engine differs from ViZDoom in timing,
  randomness and rendering.
- **Deployment:** int8 weights, uint8 activations, int32 accumulators and fixed-point rescaling.
  No floating point runs on the calculator. Golden test vectors check the C code layer by layer.

## Repository layout

```
docs/
  status.md          current step and backlog
  decisions.md       numbered decision log (D-001 ...), with evidence
  rl-notes.md        the RL and engineering concepts used, tied to the code
phase1-baseline/     Ndless install and calculator file-transfer notes
phase2-agent/
  train/             Python: environment, reward, PPO, evaluation, quantisation
    cluster-setup.md exact cluster commands (venv, WADs, training, troubleshooting)
  device/
    ndoom/           vendored nDoom 2.4 source (GPL-2.0) + agent code (agent*.c)
    sdk-setup.md     Ndless SDK in WSL
    ndoom-build.md   building nDoom and all local changes to it
tools/               export to C, header checks, host tests, WAD comparison
```

## Reproducing it

You need: a TI-Nspire CX II with Ndless, Windows with WSL2 (for the calculator build), and a
Linux machine with a CUDA GPU (we used a Slurm cluster). Paths below use our cluster layout.
Change them to match yours.

### 1. Calculator

- OS 6.2.0.333 with Ndless r2023. Do not update the OS (see D-001).
  Steps: `phase1-baseline/ndless-install.md`.
- File transfer uses TI's free web app, CX II Connect (`phase1-baseline/link-setup.md`).
- Ndless is not persistent. After a reset, run the Ndless installer again before launching nDoom.

### 2. Doom data (WAD files are never committed)

| File | Used for | Check |
|---|---|---|
| `doom1.wad`, shareware v1.9 (IWAD) | training base game | 4,196,020 bytes, MD5 `f0cefca49926d00903cf57551d901abe` |
| `doom1_ndoom.wad`, nDoom's bundled `doom1.wad.tns` (shareware v1.8, sound removed) | loaded on top in training, and on the calculator | 3,399,094 bytes |

ViZDoom loads both, so training uses exactly the calculator's graphics (D-013).
`tools/wad_compare.py` shows the differences between the two.

### 3. Training environment (cluster)

```bash
git clone <this repo> ~/nspire-doom/repo
# venv + requirements: see phase2-agent/train/cluster-setup.md
cd ~/nspire-doom/repo/phase2-agent/train
python mapgrid.py                    # E1M1 walking-distance map, needed by the reward
srun --time=0:15:00 python test_reward.py   # reward exploit tests (spin, loops, suicide, oracle)
```

### 4. Train, evaluate and quantise

Anything that runs the game needs a compute node. Wrap the Python commands in `srun` or
`sbatch --wrap`. `train.sbatch` asks for 1 GPU, 10 CPUs and 2 hours.

```bash
# main run: 50M tics (about 2 h on one GPU, resumes from its checkpoint if stopped)
sbatch train.sbatch full1 --total-tics 50000000
# robustness fine-tune (domain randomization)
sbatch train.sbatch full1-dr --init-from <runs>/full1/checkpoint.pt --total-tics 15000000 \
  --lr 2.5e-4 --noop-max 35 --start-turn 10 --contrast 0.15 --brightness 15 --sticky 0.25

python plot_curve.py <runs>/full1-dr                         # learning curves
python eval.py <runs>/full1-dr                               # 6 conditions x 20 episodes
python quantize.py <runs>/full1-dr                           # int8 + action agreement
python eval.py <runs>/full1-dr --int8 <runs>/full1-dr/int8/qparams.npz
```

### 5. Export to C and build for the calculator

```bash
# cluster: write agent_net_weights.h and agent_net_golden.h
python tools/export_c.py <runs>/full1-dr
# copy both headers into phase2-agent/device/ndoom/source/ (they are gitignored)

# laptop, in WSL with the Ndless SDK (phase2-agent/device/sdk-setup.md):
phase2-agent/device/build-ndoom.sh          # -> build/ndoom_repo.tns
```

Optional host check before the calculator (bit-exactness against the golden vectors):

```bash
S=phase2-agent/device/ndoom/source
gcc -O3 -DAGENT_NET_SELFTEST -I$S $S/agent_net.c tools/host_selftest.c -o /tmp/hst && /tmp/hst
```

### 6. Run it on the calculator

Send `build/ndoom_repo.tns` with CX II Connect. Open it, pick `doom1.wad`, then start E1M1.

| Key | What it does |
|---|---|
| Z | AI mode on/off: the network plays. The overlay shows the current action and FPS. |
| T | self-test: runs the golden vectors. Should show `NET SELFTEST PASS 4/4`. |
| N | benchmark: ms per decision (the game freezes for about 8 s while it measures). |
| M | live mode: runs the network every 4 tics without acting, and shows FPS and tics/s. |
| P | saves the current frame to `agentdumpN.tns` (used to compare against ViZDoom). |

Start E1M1, press Z immediately, and let go of the keys.

## How it was tested

Each step has a pass/fail check. Many of them are recorded in `docs/decisions.md`:

- **Observation:** the Python downsample matches the calculator's C code on real device frames.
- **Simulator vs calculator:** frames captured on the calculator are reproduced in ViZDoom at
  the same position, angle and tic. The mean 64×40 difference is 3.9/255 after fixing a
  field-of-view mismatch (D-015).
- **Reward:** scripted agents try to farm it. Spinning, walking back and forth and dying all
  score about zero. A map-following "oracle" walks almost to the exit (D-017).
- **Robustness:** 6 conditions, with the pass bar fixed before seeing results (D-021).
- **Quantisation:** action agreement on held-out frames (99.5%), then the int8 policy plays (D-023).
- **C port:** golden vectors at every layer, on the laptop and on the calculator (D-025, D-026).
- **Speed:** measured on the device, 60.6 → 15.6 ms after optimisation (D-027).

## Credits and licenses

- nDoom 2.4 by Critor (https://github.com/critor/ndoom), GPL-2.0. The vendored source in
  `phase2-agent/device/ndoom/` stays under GPL-2.0. Local changes are listed in `ndoom-build.md`.
- Ndless (https://github.com/ndless-nspire/Ndless).
- ViZDoom (https://github.com/Farama-Foundation/ViZDoom) and PyTorch.
- Doom shareware data © id Software. Not included in this repository.
- Training ran on the WATcloud cluster.
