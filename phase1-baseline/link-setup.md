# PC ↔ Calculator Link (Bucket 1.2)

Verified 2026-12-05.

- Tool: **TI-Nspire CX II Connect** web app, https://nspireconnect.ti.com, in Chrome (v158 tested). No install, free.
- Windows sees the calculator as `TI-Nspire(tm) CX II Handheld` (USB VID_0451 PID_E022, driver: WinUSB, Microsoft). No extra driver needed.
- The user's USB charging cable carries data.

## Steps
1. Plug in the calculator, turn it on, open nspireconnect.ti.com in Chrome.
2. Click **Connect**, then **click the device name in the popup** (the second Connect button stays greyed out until a device is selected), then Connect.
3. The home page shows: Capture Screen / Transfer File / Update OS / Exit Press-to-Test.

## Warnings
- **Never click UPDATE OS.** It will push OS 6.3, which Ndless does not support (D-001).
- CX II Connect can only send files to My Documents root, not into subfolders (per TI docs).
- Press-to-Test was on at first; it was exited using this app.

## Not tested
PC→calculator file transfer was not tested in 1.2. It will be proven by sending the Ndless files in 1.3.

## Not used
- TI-Nspire Computer Link: not compatible with CX II.
- TI-Nspire CX Student Software 5.4: needs a purchased licence key.
