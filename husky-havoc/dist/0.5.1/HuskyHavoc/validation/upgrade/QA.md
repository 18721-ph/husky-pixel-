# 0.2.0 validation ledger

## Frozen visuals

126 files were SHA-256 hashed before implementation: all original asset files (including reference sheets, sprites, icons, audio, prompts and manifest), plus animation.py, renderer.py and behaviour.py. All remain identical. See visual-baseline.json and visual-verification.json. No image-generation or asset-export tool was run during this upgrade.

## Automated tests

34 tests pass, including the original 13. Added coverage: normal maximized/fullscreen/minimized windows; auxiliary closure; exclusive single/double/triple click grouping; delayed polling boundaries; quick swipe versus hold; gentle petting versus fast cursor travel; Ghost; protected landings; bounded repeated-input queue; sleep interruption; chase deadline/distance; grab offset/drop; alpha hit testing across sizes and mirroring; Qt mouse event routing; preference roundtrip and retention in the original dialog.

## Actual native/process tests

- Real PowerShell and CMD test parents exited while their companions survived and completed independent lifetimes (parent-exit.json).
- Visible opaque pixel hits the overlay in Interactive, transparent pixels pass through, and opaque pixels pass through in Ghost.
- Native overlay owner is absent or belongs to the companion process; NOACTIVATE, TOOLWINDOW and LAYERED styles are present; WM_MOUSEACTIVATE returns MA_NOACTIVATE.
- Native own-window maximized/minimized classification rejected; true fullscreen geometry recognized.
- Closing settings and animation studio preserves the running overlay.
- Five-minute run remained visible and active; triggering the actual tray Exit QAction stopped timers and returned event-loop code 0.

These are automated native/process tests, not physical user gestures. The tool desktop had no foreground user window. Physical Explorer/VS Code closure, unrelated application switching/minimization, lock/unlock, mixed DPI, monitor hotplug and real fullscreen games remain unverified. The exact reported Explorer-close cause is not claimed as confirmed.

## Measurements

300.27-second run, one display; normal cursor sampling remained enabled. First 60% idle, final 40% repeated reaction sequences. Windows working-set trimming occurred, so decreasing RSS must not be interpreted as leak proof.

| Workload | Mean CPU, one-core percentage | Peak RSS |
| --- | ---: | ---: |
| Interactive idle | 0.73% | 72.64 MiB |
| Repeated reactions | 2.45% | 62.66 MiB |

The historical baseline was 0.93% idle CPU / 82 MiB peak. This run stayed below the requested 2% idle / 150 MiB targets locally, but is not a hardware-independent guarantee or multi-hour soak. Full per-second samples are in native-performance.json. Late-poll gesture and capture-cancellation refinements were covered by the final regression suite after this measurement began; they do not change the idle sampling workload.

## Packaged artifact

The final clean build's embedded Python modules match current source (packaged-code.json). A launch without a smoke timeout reached visible startup and survived twelve seconds after its short-lived parent exited (normal-package-persistence.json); only that diagnostic child was terminated for cleanup.

See packaged-smoke.json for isolated packaged launch/exit and singleton results. The diagnostic instance namespace avoids disturbing the user's currently running old companion. Normal launches retain the original singleton lock. Versioned packaging preserves the old distribution. Portable and source archive hashes are in `dist/SHA256SUMS-0.2.0.txt` in the source workspace.
