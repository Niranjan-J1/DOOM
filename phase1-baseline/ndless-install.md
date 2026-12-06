# Ndless Install (Bucket 1.3)

Installed 2026-12-05 on TI-Nspire CX II CAS, OS 6.2.0.333.

- Release: **Ndless r2023**, asset `Ndless-r2023.zip` from https://github.com/ndless-nspire/Ndless/releases/latest
- SHA-256: `05fc53692b9795fc98e84daf8e42c743aa764e82c83d70459d1c7d060dfe1f5e` (matched)
- Type: **standard (non-persistent) install** (D-004)

## Files on the calculator
```
My Documents/
  ndless/
    ndless_installer_4.5.5-6.2.0-6.4.0.tns   ← open this to (re)install
    ndless_resources.tns                     ← never open (opening it = uninstall)
```

## Steps
1. Send both files with CX II Connect (TRANSFER FILE → FROM COMPUTER). Send them **one at a time**
   and check each one arrives. Our first attempt ended up with 3 installer copies and no
   resources file.
2. On the calculator, in My Documents: menu → New Folder → `ndless`.
3. Move both files into `ndless` (ctrl+X, open folder, ctrl+V). The names must be exact, with no `(1)` suffix.
4. Open the installer and press any letter or number key. Result: "Ndless installed".

## Gotchas
- "Could not load" = the installer can't find `ndless_resources` in `My Documents/ndless/`,
  or you opened `ndless_resources` directly (it is raw ARM code, not a TI document).
- After a reset or a drained battery, just reopen the installer.
- Persistent install (`persistent/persistent_6.2.0-6.4.0.tns`) not used. The README warns it can cause reboot loops.
