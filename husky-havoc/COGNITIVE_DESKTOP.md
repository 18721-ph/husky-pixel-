> Updated in 0.5.1: touch-to-move, virtual UI platforms and icon parkour are removed. See [current cleanup guide](CLEANUP_0_5_1.md); older descriptions below are historical.

# Husky Havoc 0.5.0

Launch the portable executable:

```powershell
& "C:\Users\user\Desktop\side projects\husky-havoc\dist\0.5.0\HuskyHavoc\HuskyHavoc.exe"
```

Single click leaves the Husky in place, including while sleeping. Pointer proximity no longer triggers semantic relocation. Use the explicit Move aside menu command when needed. Double/triple clicks retain stunts/zoomies. The character context menu adds Sit, Stay, Lie down, Stand, Stretch, Follow temporarily, Go away, Return to taskbar, Two-legged stunt and temporary hide. Ghost mode remains available through the tray. Sound and dragging remain off by default.

Local role/bounds-only perception avoids active controls. When no safe area is known the overlay intentionally hides while its process remains running. Desktop-awareness settings expose semantic avoidance and icon parkour.

Desktop organization is **preview-only** in this build: physical transport acceptance has not passed. Supported Shell coordinate APIs, journal/undo and schedule infrastructure exist, but no manual or scheduled request bypasses the gate. No desktop layout was rearranged during validation. Restore instructions and evidence are in [the report](reports/cognitive-desktop-upgrade/README.md), including [remaining limitations](reports/cognitive-desktop-upgrade/limitations.md).
