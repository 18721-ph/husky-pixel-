# Husky Havoc

**Current release: 0.5.0.** See [cognitive desktop guide](COGNITIVE_DESKTOP.md) and [acceptance report](reports/cognitive-desktop-upgrade/README.md). Single click no longer moves the Husky; use the explicit Move aside menu command. Semantic avoidance and an additive short bipedal stunt are available. Real organization is preview-only pending physical transport validation. Use `dist/HuskyHavoc-0.5.0-Windows-x64.zip`; the 0.4.0 notes below describe the retained previous release.

A native Windows desktop Husky with original pixel-style artwork, autonomous personalities, movement, stunts and a system tray. **Version 0.4.0 adds predictive braking, stationary turns, and smooth departure while preserving persistence, interactions, and desktop awareness. Approved artwork and manifests are unchanged; runtime locomotion timing is improved. See [locomotion guide](LOCOMOTION.md).** See [persistence report](PERSISTENCE_REPORT.md), [interaction guide](INTERACTIONS.md), and [known limitations](KNOWN_LIMITATIONS.md).

![Desktop-size character library](validation/desktop-scale.png)

## Launch the portable application

1. Exit any old Husky instance using its tray menu, then extract `dist/HuskyHavoc-0.4.0-Windows-x64.zip`.
2. Keep the entire `HuskyHavoc` folder together.
3. Run `HuskyHavoc.exe`. No Python installation is needed for the portable build.
4. Right-click its Husky system-tray icon (possibly inside Windows' hidden-icons menu) for **Pause**, **Hide**, **Settings**, **Animation studio**, **Return to taskbar**, or **Exit**.

New installations start in **Interactive** mode: only the character silhouette accepts input. Switch to **Ghost** using the tray toggle for complete click-through. Existing saved interaction preferences are respected. Double/triple clicks select reactions; gentle hover strokes pet the dog; optional pickup (off by default) uses a roughly 350ms hold. **Interaction preferences…** in the tray configures sensitivity, chasing, dragging, click stunts and frequency without redesigning the original settings window. Double-clicking the tray icon opens Settings. Closing a settings/preview window leaves the companion running; choose **Exit** to stop it.

Desktop Awareness in the tray controls taskbar ground, simulated icon mischief, network/power reactions, window platforms and system-event reactions. Pause Desktop Interactions pauses these behaviors while retaining boundary tracking. See [desktop feature and test report](DESKTOP_AWARENESS.md).

Defaults: dragging off, sound off, cursor/petting sensitivity 60%. Migrating pre-0.3 preferences applies these explicitly requested defaults once; later choices persist. Ghost remains respected. Chaotic Husky, 128px, activity 65%, stunt influence 80%, cursor awareness and interaction on, sound off. Settings persist in `%LOCALAPPDATA%\HuskyHavoc\settings.json`; a bounded lifecycle log beside them records app visibility/shutdown reasons only. Startup remains opt-in; no startup or registry setting was changed by this upgrade. Disable startup before moving/removing the portable folder. Reset defaults is available in Settings.

Exact local launch command:

```powershell
& 'C:\Users\user\Desktop\side projects\husky-havoc\dist\0.4.0\HuskyHavoc\HuskyHavoc.exe'
```

## Implemented

- Transparent, frameless, topmost, nonactivating Win32/Qt overlay with no taskbar entry.
- Manifest-driven animation playback, distinct animation/render clocks, cached nearest-neighbour sprites, per-frame anchors/events and interruptibility.
- Eighteen six-pose clips (108 distinct RGBA frames), including all fifteen core action identifiers, climbing, expression studies and peeking. Approved art and timing are preserved unchanged.
- Fixed-step jump/landing physics, acceleration, bounded taskbar traversal, climbing, hanging, falling and recovery after dragging/display changes.
- Weighted decisions, history suppression, cooldowns, six evolving personality influences and five presets.
- Settings/tray, animation studio with stepping, optional cursor proximity/petting/dragging, quiet/fullscreen policy, optional synthesized cues and monitor selection.
- No runtime network requests, keyboard capture or user-screen capture. Visual validation images contain only the app's own rendered content.

## Develop and test

Python 3.11+ is the source target. The isolated build environment uses an already installed Python 3.14.7; initial system Python was 3.13.3. Exact dependency versions are recorded in requirements-dev.lock.

From this directory, with uv installed:

```powershell
uv venv --python 3.14 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements-dev.lock
.venv/Scripts/python.exe launch.py
.venv/Scripts/python.exe launch.py --preview
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe tools/validate_desktop.py --seconds 300
.venv/Scripts/python.exe tools/build.py
```

The Python build command works without changing PowerShell execution policy. A short automatic-exit smoke run is available with `launch.py --smoke-seconds 8 --settings local-settings.json --seed 4`. Do not run that alongside the main companion: the production launcher enforces one instance.

The historical asset exporter is retained for provenance; do not run it for this visually frozen upgrade. Source images and exact prompts live under `assets/source/`; the exporter writes frames, manifest, GIFs and contact sheets. Pillow/psutil/PyInstaller are development dependencies, not application runtime imports.

## Validation and review

The 56-test suite includes all 13 original regressions, gesture timing, state arbitration, dragging, settings preservation and the maximized-window persistence regression. New native checks and a five-minute measurement are in `validation/desktop/native-performance.json`; all frozen asset hashes are checked in `validation/desktop/visual-verification.json`. See `validation/desktop/QA.md` for physical versus automated coverage. The old `validation/windows-report.json` is retained as historical baseline evidence.

Review `validation/desktop-scale.png`, `validation/*-contact.png`, `validation/*.gif`, `validation/settings.png`, and `validation/animation-studio.png`. The source and manifest allow animations to be refined without rewriting behaviour or desktop integration.

Only one Windows 11 display at 100% DPI was available. Physical mixed-DPI/hotplug, Windows 10, real fullscreen applications and a multi-hour soak remain release gates. No final performance or visual-quality certification is claimed.

Project map: [architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), [asset pipeline](ASSET_GUIDELINES.md), [provenance](assets/source/PROVENANCE.md), [limitations](KNOWN_LIMITATIONS.md), [third-party notices](THIRD_PARTY_NOTICES.md).
