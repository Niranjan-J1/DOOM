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

No .c/.h files changed.

## Result
First build 2026-12-07: `ndoom_repo.tns` 518,580 bytes (prebuilt 2.4 was 536,024 bytes). On-device test PASSED: E1M1 playable (walk, shoot, doors), esc returns to OS.
