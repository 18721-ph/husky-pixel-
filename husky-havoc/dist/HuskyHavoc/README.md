# Husky Havoc

A native Windows desktop Husky with original pixel-style artwork, autonomous personalities, movement, stunts and a system tray. **Version 0.1.0 is a development preview, not final acceptance of the full product specification.** See [known limitations](KNOWN_LIMITATIONS.md).

![Desktop-size character library](validation/desktop-scale.png)

## Launch the portable application

1. Extract `dist/HuskyHavoc-Windows-x64.zip`.
2. Keep the entire `HuskyHavoc` folder together.
3. Run `HuskyHavoc.exe`. No Python installation is needed for the portable build.
4. Right-click its Husky system-tray icon (possibly inside Windows' hidden-icons menu) for **Pause**, **Hide**, **Settings**, **Animation studio**, **Return to taskbar**, or **Exit**.

The character starts click-through and never requests keyboard focus. Enable **petting and dragging** in Settings to interact deliberately. **Notice nearby cursor** is independent and does not intercept clicks. Double-clicking the tray icon opens Settings. Closing a settings/preview window leaves the companion running; choose **Exit** to stop it.

Defaults: Chaotic Husky, 128px, activity 65%, stunt influence 80%, cursor awareness on, interaction and sound off. Settings persist in `%LOCALAPPDATA%\HuskyHavoc\settings.json`. Startup is opt-in; it uses only the application's own per-user Windows Run entry. Disable startup before moving/removing the portable folder. Reset defaults is available in Settings.

## Implemented

- Transparent, frameless, topmost, nonactivating Win32/Qt overlay with no taskbar entry.
- Manifest-driven animation playback, distinct animation/render clocks, cached nearest-neighbour sprites, per-frame anchors/events and interruptibility.
- Eighteen six-pose clips (108 distinct RGBA frames), including all fifteen core action identifiers, climbing, expression studies and peeking. Art and timing still need final polish.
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
.venv/Scripts/python.exe tools/validate_windows.py --seconds 60
.venv/Scripts/python.exe tools/build.py
```

The Python build command works without changing PowerShell execution policy. A short automatic-exit smoke run is available with `launch.py --smoke-seconds 8 --settings local-settings.json --seed 4`. Do not run that alongside the main companion: the production launcher enforces one instance.

Re-export artwork with `.venv/Scripts/python.exe tools/build_assets.py`. Source images and exact prompts live under `assets/source/`; the exporter writes frames, manifest, GIFs and contact sheets. Pillow/psutil/PyInstaller are development dependencies, not application runtime imports.

## Validation and review

The 13-test suite covers simulation boundaries, cooldown/history rules, personality influence, persistence recovery, frame alpha/clipping, distinct frames, animation timing/events and runtime stunt/fullscreen recovery. Native validation checks Win32 styles, click-through hit testing and focus preservation. Results and measured resource usage are in `validation/windows-report.json`; limitations of the measurement are recorded there.

Review `validation/desktop-scale.png`, `validation/*-contact.png`, `validation/*.gif`, `validation/settings.png`, and `validation/animation-studio.png`. The source and manifest allow animations to be refined without rewriting behaviour or desktop integration.

Only one Windows 11 display at 100% DPI was available. Physical mixed-DPI/hotplug, Windows 10, real fullscreen applications and a multi-hour soak remain release gates. No final performance or visual-quality certification is claimed.

Project map: [architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), [asset pipeline](ASSET_GUIDELINES.md), [provenance](assets/source/PROVENANCE.md), [limitations](KNOWN_LIMITATIONS.md), [third-party notices](THIRD_PARTY_NOTICES.md).
