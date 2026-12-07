# Ndless SDK setup (Bucket 2.1)

Build environment: **WSL2 + Ubuntu 24.04** (D-009). The toolchain lives in `~/ndless` inside WSL, not in this repo.

Source: Ndless wiki "Ndless SDK: C and assembly development introduction" + `ndless-sdk/toolchain/build_toolchain.sh`
(builds binutils 2.44, GCC 14.2.0, newlib 4.5.0, GDB 16.2).

## One-time setup
1. In PowerShell (as Administrator): `wsl --install -d Ubuntu-24.04`. Reboot if asked, open "Ubuntu", and create a user.
2. In Ubuntu:
   ```
   bash /mnt/c/Users/niran/Desktop/DOOM/phase2-agent/device/setup-sdk.sh 2>&1 | tee ~/sdk-build.log
   ```
3. Open a new Ubuntu window (so PATH is loaded) and run `nspire-gcc`.
   Expected: `arm-none-eabi-gcc: fatal error: no input files`

## Result
Passed 2026-12-07.
- Ndless commit: `37d61aa22762171ffc9b0abf2565f13d09aec70f`
- `nspire-gcc --version` → `arm-none-eabi-gcc (GCC) 14.2.0`
- Sample `ndless-sdk/samples/helloworld-sdl/helloworld-sdl.tns` built (253,140 bytes)
- Disk: ~3.6 GB in `~/ndless`
- Gotcha: the wiki's dependency list is missing **php-cli** (needed by `src/tools/MakeSyscalls`); it's now in the script.

## Check it from Windows
```
wsl -d Ubuntu-24.04 -- bash -ic 'nspire-gcc --version'
```
