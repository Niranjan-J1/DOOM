# Building nDoom from this repo (Bucket 2.2)

Source: `ndoom/` (vendored critor/ndoom @ deca012, nDoom 2.4, GPL-2.0; see ndoom/UPSTREAM.md).

## Build
From Windows (PowerShell):
```
wsl -d Ubuntu-24.04 -- bash -ic 'bash /mnt/c/Users/niran/Desktop/DOOM/phase2-agent/device/build-ndoom.sh'
```
or inside Ubuntu: `bash /mnt/c/Users/niran/Desktop/DOOM/phase2-agent/device/build-ndoom.sh`

Output: `build/ndoom_repo.tns` (gitignored). About 30 s build, about 205 warnings (normal for this old code).

## Deploy
CX II Connect → TRANSFER FILE → FROM COMPUTER → `C:\Users\niran\Desktop\DOOM\build\ndoom_repo.tns`.
It lands in My Documents next to `doom1.wad.tns`. Open `ndoom_repo` and pick the WAD.

## Local changes vs upstream
| # | File | Change | Why |
|---|---|---|---|
| 1 | source/Makefile | `GCCFLAGS += -fpermissive` | GCC 14 turns implicit declarations / int↔pointer conversions into errors; restores the pre-14 behaviour (safe on 32-bit ARM, where int and pointer are both 32 bits) |
| 2 | source/Makefile | `GCCFLAGS += -fcommon` | GCC ≥10 defaults to -fno-common, so duplicate global definitions (e.g. `tpreport`) fail to link |

| 3 | source/agent.h (new) | Action bitmask interface: FORWARD, BACK, TURN_L/R, STRAFE_L/R, FIRE, USE, RUN | D-011, bucket 2.3 |
| 4 | source/agent.c (new) | `agent_act(tic)`: scripted loop (fwd 2 s, turn R 0.5 s, fire 0.5 s, use 0.2 s) | Placeholder policy, bucket 2.3 |
| 5 | source/i_system.c | `I_StartTic()` movement/run/fire/use now goes keys → `I_ReadKeysAction()` → bitmask → `I_PostAction()`. **Z** toggles AI mode (only acts in a level, not in menus). esc still always quits. Contrast/map/save/load/weapon keys unchanged. | Bucket 2.3 |
| 6 | source/agent_obs.h/.c (new) | 320×200 palette frame → 64×40 grayscale (5×5 block mean, BT.601 luma LUT); x2 thumbnail drawn into the CX II LCD; RTC-based grab benchmark (with a timeout) | D-012, bucket 2.4 |
| 7 | source/i_video.c | `I_AgentOverlay()` after the CX2 blit: in AI mode grab obs, draw thumbnail top-right, and show `AI FPS n OBS nUS` on Doom's message line once per second. `agent_obs_init()` is called from `I_InitGraphics()` | Bucket 2.4 |
| 8 | agent.h/.c, i_system.c | `agent_mode` made global (was a static in I_StartTic) | Bucket 2.4 |

## Result
First build 2026-12-07: `ndoom_repo.tns` 518,580 bytes (prebuilt 2.4 was 536,024 bytes). On-device test PASSED: E1M1 playable (walk, shoot, doors), esc returns to OS.

### Bucket 2.4 measurements (2026-12-07, CX II CAS, AI mode, overlay on)
- FPS: **65–74** (≈14 ms per tic). nDoom has no 35 Hz limiter: 1 tic per rendered frame, so game time runs ≈2× real time and slow inference only lowers FPS, never changes game logic.
- 64×40 grab: **2257 µs** per frame.
- Thumbnail: recognisable, moves with the game; occasional visual glitch (likely tearing from drawing into the live single LCD buffer, display-only).

## Bucket 2.13: int8 network (agent_net.c)
Needs the generated headers in `ndoom/source/` (gitignored, D-025):
```bash
# cluster:  python tools/export_c.py /mnt/wato-drive2/niran12/nspire-doom/runs/full1-dr
# laptop:   scp .../runs/full1-dr/export/agent_net_*.h phase2-agent/device/ndoom/source/
```
`build-ndoom.sh` stops with a message if they're missing. The Makefile defines
`AGENT_NET_SELFTEST` (golden data + T key); drop it for the final build (saves ~41 KB).
Host check first: `tools/host_selftest.c` (see its header comment).
Build with the network: ndoom_repo.tns = 609,712 bytes (was 520,720).
