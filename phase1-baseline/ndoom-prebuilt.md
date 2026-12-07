# Prebuilt nDoom (Bucket 1.4)

Verified 2026-12-06 on TI-Nspire CX II CAS, OS 6.2.0.333, Ndless r2023.

- Source: TI-Planet archive https://tiplanet.org/forum/archives_voir.php?id=3889, file `ndoom2.zip`
  - SHA-256: `fb68cdb3de69a0c4ade7f5441957031fa3e86ec1d86bffaec7d057c8758c9ab4`
  - readme: "nDoom 2.4 by Critor" (readme dated 2020-09-19; CX II screen support)
  - The zip also contains the source (with stale .o/.elf files) and `nspire_wad/doom1.wad.tns`
- WAD: the bundled shareware `doom1.wad.tns` (3,399,094 bytes, SHA-256 `84205d28…de06e`).
  Its header says **PWAD**, not IWAD (stripped/repacked by the author), but it loads fine.
- Upstream source repo: https://github.com/critor/ndoom (GPL-2.0, no prebuilt releases)

## Layout on the calculator
```
My Documents/
  ndless/        ← Ndless installer + resources only
  ndoom.tns      ← open this
  doom1.wad.tns  ← pick in nDoom's file browser
```
Send each file separately via CX II Connect (TRANSFER FILE → FROM COMPUTER).

## Run
Open `ndoom`, select `doom1.wad.tns`, press enter, choose skill with +/−, then press enter.

## Controls
| Action | Keys |
|---|---|
| Move / turn | 8 2 4 6 or arrows; diagonals 7 9 1 3 |
| Strafe L / R | tab, scratchpad / menu, doc |
| Shoot | ctrl, del, 5 |
| Use | shift, space, 0, enter |
| Weapons 1–7 | A–G |
| Map | home |
| Run | click (touchpad centre) |
| Brightness | + / − |
| Quicksave / load | var / library |
| Quit | esc |

## Result
E1M1 loads and is playable (walk, shoot, fight), and esc returns to the OS cleanly. Frame rate not measured yet.
