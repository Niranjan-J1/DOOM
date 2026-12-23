# Nspire Neural Doom — Project Guide for Claude

Read this file fully at the start of every session. It is the project's memory.
If anything here conflicts with a casual request, ask before deviating.

---

## 1. Project Goal

A three-phase, hardware-constrained AI project on a **TI-Nspire CX II** running native
C/C++ via **Ndless**. Phases are strictly sequential. Never start work on a later phase
until the current phase's exit criteria are met and the user has signed off.

| Phase | Name | Goal | Exit criteria |
|---|---|---|---|
| 1 | Baseline | Run existing nDoom on the calculator via Ndless | nDoom launches and is playable on device (rebuild-from-repo moved to Phase 2 by D-007) ✅ passed 2026-12-06 |
| 2 | AI Doom Player | Train a tiny agent on PC; run inference on-calculator to beat Doom levels | Agent completes at least one level on-device with no PC in the loop |
| 3 | Neural Doom | Replace the engine with a tiny GameNGen-style net: (button input + past frames) → next low-res grayscale frame | Net runs on-device at an agreed frame rate and resolution, recognizably Doom-like |

---

## 2. Working Method: The Bucket Method

All work happens in **buckets**: small, sequential, testable units. One bucket at a time.

### Bucket protocol (follow every time)

1. **Plan first, no code.** Before touching files, present a plan using the template below.
2. **Wait for approval.** Do not execute until the user says go.
3. **Build only what the plan says.** No scope creep. If something new comes up, note it
   as a candidate future bucket in `docs/status.md`.
4. **Checkpoint.** Stop when the bucket is done. Tell the user exactly what to test on the
   calculator or PC and what result means pass vs. fail.
5. **Record.** After the user reports results:
   - Update `docs/status.md` (current bucket, result, next bucket).
   - Add any architectural decision to `docs/decisions.md`.
   - Suggest a commit message: `bucket <phase>.<n>: <short outcome>`.

### Bucket plan template

```
## Bucket <phase>.<n>: <name>
Goal:        <one sentence>
Why now:     <why this is the next simplest piece>
Steps:       <3–7 numbered steps>
Files:       <files to create/modify>
Pass:        <observable, specific result on calculator or PC>
Fail:        <what failure looks like + first debugging move>
Budget impact: <RAM/CPU/storage on calculator, or "none">
Risks:       <anything that could block this>
```

Keep buckets small enough to test in under ~30 minutes. If a bucket feels big, split it.

---

## 3. Decision Log: `docs/decisions.md`

Every architectural or tooling decision gets a numbered entry. Check this file before
proposing anything that might contradict an earlier decision. Never silently reverse one.
If a reversal is needed, propose it, and on approval add a new entry that supersedes the old.

Entry format:

```
### D-<nnn>: <decision title>
Date:        YYYY-MM-DD
Phase/Bucket: <e.g. 2.3>
Decision:    <what we chose>
Alternatives: <what we rejected>
Reason:      <why, especially CPU/RAM/accuracy trade-offs>
Status:      Active | Superseded by D-<nnn>
```

Things that ALWAYS need a decision entry:
- Toolchain, Ndless, or OS version choices
- Model architecture, input resolution, frame stack size, action space
- Number format (float vs. fixed-point vs. int8) and quantization scheme
- Anything that sets a RAM, flash, or frame-time budget
- Training environment, framework, and dataset format

---

## 4. Status Tracking: `docs/status.md`

Single source of truth for "where are we." Keep it short:

```
Current phase:   <1|2|3>
Current bucket:  <phase>.<n> — <name> — <planned | in progress | awaiting test | passed | failed>
Last result:     <one line>
Next bucket:     <phase>.<n+1> — <name>
Backlog:         <candidate future buckets, one line each>
```

At the start of each session, read `docs/status.md` and `docs/decisions.md`, then
summarize where we are in two or three lines before doing anything else.

---

## 5. Hardware Constraints (calculator)

Fill in confirmed values during Bucket 0 (interview). Mark anything unverified with `(?)`.

| Item | Value |
|---|---|
| Model | TI-Nspire CX II CAS |
| OS version | 6.2.0.333 — **do not update** (see D-001) |
| Ndless version | not installed yet (target: Ndless build supporting OS 6.2.0.333 (?)) |
| Free storage | 91.7 (MB ?) |
| CPU | ARM9-class (ARM926EJ-S), ~396 MHz (?) |
| Floating point | **No hardware FPU** — float is software-emulated and slow |
| RAM | ~64 MB SDRAM total, less usable for programs (?) |
| Screen | 320×240 color |
| Input | Keypad + touchpad |

### Design rules that follow from these limits
- **On-device inference uses integer / fixed-point math** (int8 weights, int16/int32
  accumulators) unless a decision entry says otherwise. Avoid `float` in hot loops.
- **Every model proposal must include a budget line:** parameter count, weight size in KB,
  peak activation memory, and estimated MACs per frame → estimated ms per frame.
- **Prefer small inputs:** downsampled grayscale frames (e.g. 64×48 or smaller) until a
  decision says otherwise.
- **Measure, don't guess.** When a timing or memory claim matters, add a benchmark bucket
  that measures it on-device.
- Training happens on the PC; the calculator only runs inference.

---

## 6. PC / Training Environment

Fill in during Bucket 0.

| Item | Value |
|---|---|
| OS | Windows 11 Home (laptop: transfers, light dev) |
| CPU / RAM | Intel Core Ultra 7 155H (16 cores) / 31.5 GB (laptop) |
| GPU / VRAM | Laptop: Intel Arc iGPU only (no CUDA). Training: WATcloud Slurm cluster: RTX 3090 24 GB (also 4090 24 GB, 2080 Ti 11 GB), CUDA 13.0 — see D-002 |
| Python version | Laptop: 3.14.3 (likely too new for ViZDoom/PyTorch wheels (?)); cluster: 3.10.12 (Ubuntu 22.04) |
| Cluster usage | Slurm (`srun`/`sbatch`); install from the login node only (compute nodes have unreliable internet); code in /home (own folder), venv on /mnt/wato-drive2 symlinked to ~/nspire-doom/.venv (PyTorch exceeds the /home quota, see D-018), big data on /mnt/wato-drive2; headless (no display); needs UW WiFi/VPN |
| Calc build env | WSL2 Ubuntu 24.04, Ndless SDK in ~/ndless (D-009) |
| ML framework | PyTorch 2.5.1 on the cluster GPU (D-018) |
| Doom env for training | ViZDoom 1.2.4, official doom1.wad + nDoom WAD on top, 4:3 view (D-013, D-014, D-015) |

---

## 7. Repository Layout

```
CLAUDE.md               ← this file
README.md               ← human-facing overview + setup steps
docs/
  status.md             ← current bucket + backlog
  decisions.md          ← numbered decision log
  interview.md          ← Bucket 0 answers
  buckets/              ← one file per completed bucket plan + result (optional)
phase1-baseline/        ← nDoom build, Ndless setup notes, deploy scripts
phase2-agent/
  train/                ← PC-side Python: env, training, export
  device/               ← calculator-side C: inference + game hook
phase3-neural/
  train/
  device/
tools/                  ← shared scripts: model export, quantization, transfer helpers
```

Don't create folders for a phase before that phase starts.

---

## 8. Conventions

- **Calculator code:** C (C99) unless a decision says C++. Ndless toolchain. No dynamic
  allocation in per-frame loops; allocate once at startup.
- **PC code:** Python, with dependencies pinned in `requirements.txt` per phase.
- **Model export:** a single script turns a trained model into a C header or binary blob
  of quantized weights. The calculator code never parses framework formats.
- **Every bucket that changes calculator code** must say how to build and how to transfer
  the `.tns` to the device.
- **Git:** one commit (or more) per bucket, message `bucket <phase>.<n>: <outcome>`.
  Never commit WADs, datasets, recorded frames, checkpoints, or build outputs.

### `.gitignore` must cover
`*.wad`, `*.WAD`, `*.tns`, `*.elf`, `*.o`, `build/`, `data/`, `datasets/`, `frames/`,
`checkpoints/`, `runs/`, `*.pt`, `*.pth`, `*.onnx`, `*.npz`, `__pycache__/`, `.venv/`

---

## 9. Rules for Claude

- Do not skip ahead to a later phase, even if asked casually. Confirm first.
- Do not download, install, or flash anything to the calculator without an approved bucket plan.
- Do not add dependencies without saying why, in the plan.
- When unsure about a hardware fact, Ndless/OS compatibility, or a tool version, say so and
  propose a way to verify it. Don't state it as fact.
- Prefer the simplest thing that could pass the bucket's criteria.
- Keep explanations short. The user tests on real hardware; give exact commands and
  expected output.
- Doom game data (WAD files) is never committed; document where the user gets it instead.

---

## 10. Bucket 0: Interview (do this first)

Before any code, ask the user and record answers in `docs/interview.md`, then fill §5 and §6:

1. Exact calculator model and OS version (Settings → Status / About).
2. Is Ndless installed? Which version? Has the OS been updated recently?
3. Computer OS for transfers, and is TI-Nspire Computer Link / Student Software installed?
4. Which Doom WAD do you have (shareware DOOM1.WAD, full DOOM.WAD, Freedoom)?
5. PC training hardware: GPU model + VRAM, RAM, OS.
6. Python / ML experience and preferred framework.
7. Phase 2 definition of "beat a level": which map(s), difficulty, time limit?
8. Phase 3 targets: frame rate, resolution, acceptable quality.
9. Time budget per week and preferred bucket size.

After the interview, propose the Phase 1 bucket list for approval.