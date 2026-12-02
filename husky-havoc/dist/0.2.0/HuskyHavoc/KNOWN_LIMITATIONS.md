# Release status: development preview, not final product acceptance

## 0.2.0 scope and validation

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
