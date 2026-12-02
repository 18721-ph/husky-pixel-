# Architecture

Python and PySide6 provide transparent native windows, tray integration and DPI-aware logical coordinates. A small ctypes Win32 boundary handles nonactivation and foreground fullscreen detection. Qt's work-area geometry is authoritative for movement; native physical coordinates are used only within Win32 checks.

Pure Python model, physics, navigation, personality and behaviour are independent of Qt. A manifest-driven controller emits animation events. Rendering owns cached images; the behaviour engine selects action identifiers and never reads image files. The application layer coordinates these systems.

Rendering and animation clocks are separate. The overlay covers only the character rectangle. Preferences use atomic replacement. Startup registration is opt-in.

## Module boundaries

| Module | Responsibility |
| --- | --- |
| model.py | Character anchor/velocity/surface and logical work-area records |
| physics.py | Fixed 120 Hz integration, gravity, acceleration, attachment and bounds rescue |
| personality.py / behaviour.py | Six evolving influences, weighted decisions, history/cooldowns |
| animation.py | Validated manifest, frame timing, events, loops and interruption |
| renderer.py | Bounded image cache, nearest-neighbour rendering and facing |
| windows.py | Pointer-safe ctypes bindings, native styles, fullscreen geometry, opt-in startup |
| monitors.py | QScreen work areas and display-change notifications |
| overlay.py | Small transparent window, nonactivation, explicit mouse interactions |
| settings.py / ui.py | Validated atomic JSON preferences, settings and animation studio |
| app.py | Lifecycle, tray, action/physics coordination and adaptive timers |

The animation controller emits takeoff events; the application asks physics to jump. Physics emits landing/hanging events; the application requests the corresponding clip. No animation code touches a window handle and no behaviour code opens artwork.

The simulation uses a 120 Hz accumulator with a 100ms elapsed-time cap after stalls. Active movement requests ~60 Hz rendering, stationary activity ~12 Hz, sleeping ~10 Hz and suspended visibility 4 Hz. Grounded stationary frames skip physics integration; painting happens only when the frame, facing, size or effect changes. Sprite timing is manifest-driven. Fullscreen/cursor proximity is checked once per second; only cursor position and foreground geometry are read, never window titles or pixels.

Qt logical coordinates are used end to end for desktop placement. Win32 fullscreen checks compare physical rectangles to physical monitor rectangles in the same API. Monitor removal falls back to primary and clamps the anchor. Roaming currently relocates at boundaries; continuous crossing is an explicit remaining limitation.

Packaging uses an onedir build so native shared libraries and notices remain visible and replaceable. The app has no network client, telemetry, global key hooks or shell startup side effects unless the user enables its own startup option.

References: https://doc.qt.io/qtforpython-6/PySide6/QtCore/Qt.html and https://learn.microsoft.com/en-us/windows/win32/winmsg/window-features (layered click-through); https://learn.microsoft.com/en-us/windows/win32/winmsg/extended-window-styles (NOACTIVATE and TOOLWINDOW).
