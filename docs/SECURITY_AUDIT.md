# Security audit of NNNNzs/ha-vcx-knob

Checked on 2026-12-28: version 1.0.7 (commit `8d99aec`), before writing this project.

**Result: no malicious code and no remote logging found.** The original integration talks to the toilet over Bluetooth only.

## What was checked

| Check | Result |
| --- | --- |
| All integration source files, read in full | No network code, no hidden or encoded code |
| Web and IP addresses | Only documentation links, plus the author's home server in developer scripts |
| Release downloads 1.0.2 to 1.0.7 | Identical to the source code at each tag |
| Git history | No network libraries, tracking or access tokens found in any commit |
| Hidden Unicode characters | None |
| Release workflow | Only packs the folder and publishes it |

Releases 1.0.0 and 1.0.1 were not compared. This was a review of the source, not a network capture. It does not cover the toilet's firmware or the vendor's phone app.

## Weak points, none of them malicious

- It runs the system program `bluetoothctl` to pair, using an address that is not validated. It does so without a shell, so this does not allow running other programs.
- It prints the toilet's Bluetooth address to the local log on every start.
- It asks for `bleak>=0.21.0` without an upper limit, instead of using the version that Home Assistant ships.
- Factory reset is a normal button, active from the start.
- The "water level" setting sends the command that opens the seat.

This project removes all five. `tests/test_local_only.py` keeps network code, external programs and new dependencies out.
