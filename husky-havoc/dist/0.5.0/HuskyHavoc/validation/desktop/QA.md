# 0.3.0 validation ledger

## Preflight

All 34 preceding tests passed before implementation. The original 126-file baseline covers all artwork, source sheets, sounds, manifest, and the original animation.py, renderer.py and behaviour.py. Those files remain frozen; no generation/export tool was invoked.

## Automated and native coverage

- 56 regression tests: original behavior, persistence, gestures, settings; repeated taskbar rise/descent with walking/sleep/sit preserved; airborne separation and current-surface landing; hidden activation strip and multiple-monitor separation; negative origins and DPI conversion; window support movement/removal/departure; network state bits, debounce and restoration; power thresholds/charger/full; bounded coalescing; preference migration; props, route cancellation, direct input priority and pause; protected activation edges.
- Native synthetic moving platform: 99 samples, all aligned, all pose progress preserved. This uses our own frameless test HWND and actual native rectangle reads. It is not a physical Explorer taskbar test.
- Actual OS observations: Network List Manager internet status, battery presence/percentage/AC, one monitor at 100% DPI. The isolated Shell/UIA helper compiled and returned successfully with no accessible shell targets.
- Runtime native checks: interactive/transparent/Ghost hit testing, no-activate/toolwindow/layered flags, independent ownership, maximized/fullscreen/minimized classification, closing auxiliary dialogs, five-minute visibility and explicit tray Exit.
- Package checks: embedded source comparison, frozen bundled asset hashes, isolated executable launch/singleton/exit, and normal launch without a smoke timeout surviving its parent exit. Final reports are adjacent JSON files.

## Physical tests not performed

The tool desktop exposes no taskbar, Explorer shell, desktop shortcut or foreground user window. Physical Explorer/VS Code closure, actual auto-hide taskbar movement, real icon carrying, actual application switching/minimization, lock/unlock, USB changes, charger transitions, Ethernet/Wi-Fi/VPN disruptions, Explorer restart, Windows 10 and mixed-DPI hotplug were not performed. Real shortcut positions/files were not changed. Mocked icon targets remain identical after carrying, but no real shortcut inventory/hash audit was possible without accessible shell metadata.

## Performance scope

`native-performance.json` records a 300-second run: first 60% interactive idle, final 40% repeated click reactions, with desktop observers active. CPU uses one-core percentages and RSS is the process working set. No real Shell targets were exposed, so the normal run did not invoke a UIA helper. `helper-performance.json` separately records forced helper startup (including compiler children) with no targets. Provider-dependent workload and a multi-hour leak soak remain unverified. Working-set reduction is not evidence of leak freedom.

The final build is clean, versioned separately from 0.2.0, and checked against current source. See DESKTOP_AWARENESS.md and KNOWN_LIMITATIONS.md for fallback behavior and acceptance boundaries.


## Measured results

Final 300.65-second run: interactive idle averaged **0.42% of one core**, peak **73.68 MiB** RSS; repeated reactions averaged **3.50%**, peak **87.40 MiB**. All native checks passed, including visibility throughout and tray Exit. The separate helper startup took **1.19 seconds**, peaked at **95.15 MiB** across helper/compiler processes and **147.86 MiB combined** with that cold companion instance. Real Shell providers could cost more; no universal memory cap is claimed.

The native snapshot in native-performance.json was taken before the first asynchronous network result, hence its initial unknown state. The separate actual OS observation in observations.json returned internet connectivity. Neither observation changed network state.

One final regression prevents the virtual icon's own overlay from being treated as target occlusion. It was added after the benchmark started; the measured idle workload is unchanged. The final 56-test suite covers that correction, and packaged code is compared against the final source.
