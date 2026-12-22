# SID tester

A tester for the Commodore 64 SID sound chip (6581 and 8580), and an app that catalogues chips and shows the differences you can hear between them.

**Status:** the app works with simulated demo chips and with imported recordings. The board has not been built, and its firmware has not been started.

## The app

Download `SID-chip-compare.exe` from [Releases](../../releases) and run it. It needs 64-bit Windows 10 or 11. The exe is not signed, so Windows may warn the first time.

`software/sid-chip-compare.html` is the same app as one file that opens in Chrome or Edge. Its catalogue is separate from the exe's. Use the backup buttons to move chips between them.

The exe keeps its catalogue in `%LocalAppData%\SID chip compare`.

## What is where

| Folder | Contents |
|---|---|
| `hardware/easyeda` | EasyEDA schematic and 4-layer PCB, with previews |
| `hardware/kicad` | KiCad schematic, PDF and JLCPCB parts list |
| `hardware/source` | Scripts and SPICE decks that made the design. Paths inside need adjusting. |
| `software/src` | App source: `engine.js` (test sounds, simulator, analysis), `ui.js`, `app.html` |
| `software/windows` | Windows exe: `sh build.sh` builds it (needs Go and Python 3) |

## Recording format

Every chip plays the same 33 second list of SID register writes, starting with three 1 kHz beeps used for alignment. The list is `buildRun()` in `engine.js`, and the app exports it as CSV. The tester firmware needs to play this list and return the audio. Changing it makes older recordings incomparable.

## Check before ordering the board

- Import both EasyEDA files and run the design rule check there.
- Check the WeAct STM32G431 module and the SID socket against the real parts. The socket outline is an assumption.
- Check part rotations in JLCPCB's placement preview.
- On the first board, check the 9 V and 12 V supplies before fitting a SID. The CJ431 (U5) pinout differs between sources.

## Releasing

On GitHub, open Actions, choose Windows app, then Run workflow, and enter a version such as `v0.1.0`. GitHub builds the exe on Windows, opens it to check that it works, and attaches it to a release.
