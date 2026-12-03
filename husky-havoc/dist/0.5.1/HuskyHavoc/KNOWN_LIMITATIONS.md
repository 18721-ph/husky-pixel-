> Updated in 0.5.1: touch-to-move, virtual UI platforms and icon parkour are removed. See [current cleanup guide](CLEANUP_0_5_1.md); older descriptions below are historical.

# Release status: development preview, not final product acceptance

## 0.3.0 desktop-awareness boundaries

- The tool desktop exposes no Explorer/taskbar/desktop-icon windows. Actual auto-hide taskbar behavior, icon discovery/carrying, Explorer closure/restart, physical USB, lock/unlock and network/battery transitions are **not physically verified**. Native synthetic platform tests and mocked state transitions are reported separately in DESKTOP_AWARENESS.md.
- Bottom taskbars use their live upper surface. Top/side taskbars currently use the physical screen floor fallback; they are not moving walking platforms. Native geometry is normalized using the matching monitor origin and DPI, but physical mixed-DPI and Windows 10 need acceptance testing.
- Shell/UIA metadata may be absent, inaccessible, localized differently, stale or blocked by Windows policy. Icon mischief requires the desktop to be foreground, exposed target geometry, and a local desktop .lnk/.url match. It is skipped otherwise. Network/battery targets without reliable geometry receive an in-place reaction. No fake icon positions are invented.
- The isolated Windows PowerShell helper uses Shell automation, UI Automation and SHGetFileInfo; it may take up to eight seconds and may be blocked by policy. No execution-policy changes are made. UIA target refresh is normally every 30 seconds, and approximately three seconds during mischief; icon moves can be detected with this delay.
- Carrying uses a separate click-through temporary icon and an approximate mouth offset. Sniff/bite/dig/bark/drop use the closest existing peek/expression/sit/chase poses. No new anatomical mouth rig or animation is added. The real icon remains visible and unchanged. Desktop traversal is a visual walk over the desktop plane; it is not a physical floor at every shortcut.
- Window exploration is conservative: sufficiently wide, unoccluded upper edges on the current monitor; jump reach is limited. It can walk/sit on a surface, jump to nearby reachable edges, fall when support disappears, and return to the taskbar. It does not plan arbitrary routes across all windows.
- Device broadcasts provide generic arrival/removal reactions and may include non-USB devices. Network state is the OS aggregate, including VPN routing; individual Ethernet/Wi-Fi/VPN scenarios are mocked, not physically exercised. There are no active internet probes.
- Five-minute measurements cover the available desktop, not every provider or a long-term leak soak. UIA helper startup/peak memory is reported separately; the helper runs only for visible shell targets. All artwork and the original animation, renderer and autonomous selection modules remain frozen.

## Historical 0.2.0 scope and validation

The existing character appearance is user-approved and frozen byte-for-byte. This upgrade changes persistence and interactions only. No artwork, animation manifest/timing, renderer module or autonomous weighting was changed. The older broad product roadmap below does not authorize an artwork redesign.

The confirmed persistence defect was normal maximized windows being misclassified as fullscreen; see PERSISTENCE_REPORT.md. The precise user-reported Explorer-close incident was not observed on the user's desktop. Real PowerShell/CMD parent-exit tests passed, but physical Explorer/VS Code closure, unrelated app switching and Windows lock/unlock were not exercised. Lifecycle logging provides evidence for a recurrence.

New interactions use existing clips exclusively. Single/double-click responses wait for the system double-click interval to distinguish triples. Pettable head/back regions use a relative height band within the current alpha silhouette. Chasing stays on the bottom surface; pickup is deferred/ignored during protected stunts and landings. No toss momentum, new barrel-roll/somersault art, pupil rig or anatomical segmentation was added. Existing saved Ghost preference remains respected even though fresh installations default to Interactive.

The five-minute local run is evidence of short background stability, not proof of no long-term memory leaks or all physical hardware configurations. Native hit testing and mouse-activation return values were checked; the tool desktop had no foreground user window, so real keyboard-focus continuity through physical gestures remains a manual acceptance item.

This is a working packaged desktop companion. It is **not yet the fully polished final release described in PRODUCT_SPECIFICATION.md**. No geometric or emoji stand-in is used for the dog; the original generated character artwork is integrated. Remaining artwork issues are animation polish and consistency, not a missing character.

## Partial implementations

- Eighteen clips have six distinct generated poses each. The fifteen requested core action identifiers are present, plus climb, expression studies and peek. These are short keyframe sequences; six frames are insufficient to establish exceptionally polished acrobatics. Backflip uses articulated poses, not rotating an unchanged sprite. Additional in-between poses, gait registration and cross-clip proportion refinement remain needed.
- Blinking, ears, tail and chest changes remain baked into approved frames. Independent pupil tracking and a layered facial/secondary-animation rig are not implemented. Cursor reactions now sequence existing animations; petting produces the existing heart and happiness change. No spinning/dizzy detection.
- Bottom traversal, jumping, wall climbing, top hanging and falling work. Continuous traversal around corners, wall slides/bounces, upside-down walking, natural monitor-to-monitor leaps and all expanded stunts remain planned. Roaming relocates at a monitor edge; it is not a continuous crossing animation.
- Effects are small text glyphs (heart, curiosity, sleep and landing dots), not a complete pixel-particle library. Optional sounds are short original synthesized cues, not a designed sound library.
- Position uses a normalized bottom anchor and conservative collision box. Sitting and sleeping do not yet use pose-specific physical collision volumes. Per-frame visual anchors are manifest-driven.
- Stunt timing follows animation speed; extreme speed settings can cause the physics landing to interrupt the last stunt poses. Gravity remains real-time.
- Frame caches are bounded. Performance was measured locally, but no multi-hour leak/soak test has been completed.

## Unverified on physical hardware

- Windows 10, taskbar placements/auto-hide variants, physical multi-monitor hotplug and mixed DPI. The available Windows 11 session has one 1366×768 display at 100%, with work area equal to screen geometry.
- The OS did not foreground the synthetic fullscreen test window. Native fullscreen geometry and quiet-mode logic can be tested separately, but real-game foreground behaviour still needs acceptance testing.
- Startup registry logic is implemented but has not been enabled or exercised against the user's Windows startup configuration. It is off by default.
- Optional audio output has not been audibly inspected.

## Distribution

The portable folder must remain intact, including `_internal` and `licenses`. The executable is not code-signed. The package is a local development build; public release requires the remaining acceptance work above.
# 0.5.0 acceptance status

See [current limitations](reports/cognitive-desktop-upgrade/limitations.md). Real organization is gated to preview-only. Actual ChatGPT/Spotify behavior is unverified. Measured idle CPU exceeds 2%; transient UIA subprocess memory can push combined usage above 150 MiB. Earlier release notes below remain historical context.
