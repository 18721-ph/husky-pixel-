# Local QA record

Windows 11 build 22000 session, Python 3.14.7, PySide6 6.12.1. One 1366×768 display at 100% DPI; available work area equals full monitor geometry.

## Automated

13 tests pass: animation clock independence, takeoff events/noninterruptibility, distinct RGBA frames/clear margins, valid airborne decisions, history/cooldowns, all six personality influences, jump landing, randomized bounds over 25,000 steps, settings roundtrip/corruption, wall climb/drop, runtime jump/backflip/drag recovery, runtime climb/hang/drop recovery, fullscreen pause/recovery.

## Native integration

Verified: layered/NOACTIVATE/TOOLWINDOW styles, APPWINDOW absent, click-through style and native WindowFromPoint pass-through, input-style toggling, foreground preservation when showing, pause freeze, hide/show, native fullscreen rectangle detection on our own window, quiet-mode response to a true detector result.

Unverified: OS refused to foreground our synthetic fullscreen window, so the full real-foreground detection chain is not accepted. No physical multi-monitor/DPI, real taskbar variants, Windows 10 or startup registry mutation test was performed.

## Resource measurement

Final retained 60.23-second source-runtime run after eliminating redundant stationary painting:

| Workload | Mean CPU (one-core percentage) | Peak process working set |
| --- | ---: | ---: |
| Idle | 0.93% | 78.68 MiB |
| Sprint/edge-turn workload | 7.68% | 81.91 MiB |

Raw one-second samples are in windows-report.json and windows-report-60s.json. Startup and each workload's first samples are excluded from means. The process had opened settings/preview during validation. Other build activity shared the host; short runs varied. This is not a multi-hour leak test or a guaranteed hardware-independent target. FPS is a timer target, not a measured achieved rendering rate.

## Visual review

Canonical anatomy/markings, generated sources, dark-background alpha composition, 128px gallery, backflip/climb contact sheets and app settings/animation studio inspected. Discovered source row overlap was corrected; stray components are removed reproducibly. RGBA margins and unique frame bytes are automated checks, not proof of polished animation. All-frames contact sheet and per-clip GIFs are included for review.

## Packaging

PyInstaller portable folder with replaceable shared libraries, source build script and license notices. The final binary ran for 9.15 seconds including startup, exposed the expected native overlay styles, and exited with code 0. A second instance exited cleanly in 0.84 seconds. See packaged-smoke.json and ../dist/SHA256SUMS.txt. Never move the executable away from its `_internal` directory.
