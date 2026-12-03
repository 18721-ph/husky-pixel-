# Husky Havoc 0.5.1 - movement cleanup

Exit the old Husky through its tray menu, then launch the new executable:

```powershell
& "C:\Users\user\Desktop\side projects\husky-havoc\dist\0.5.1\HuskyHavoc\HuskyHavoc.exe"
```

Cursor proximity and single clicks no longer relocate the Husky. The cursor is never an obstacle or a platform.

Removed from runtime:
- Elevated resting points above controls, hidden teleportation, and unsupported mid-air holds.
- Walking on imaginary input-field rims and automatic desktop-icon parkour.
- Scripted sideways sliding during the two-legged stunt; it is stationary now.
- Diagonal walking toward elevated icons. Icon mischief skips unreachable targets.
- The disabled organization transport playback through unsupported space. Organization remains preview-only.

Move aside and Follow temporarily use ordinary horizontal ground walking. Blocked destinations are rejected. Standing commands do not freeze an airborne character. Gravity, normal jumps, supported window-edge exploration, taskbar support and improved turning remain.

Semantic awareness may stop movement or hide the overlay when a control overlaps it, without selecting a new position. It reappears after the obstruction clears. Avoid active controls can be disabled in Desktop Awareness.

Original artwork and renderer/animation files are unchanged. Earlier 0.5.0 reports are historical evidence. See reports/cleanup-0.5.1/ for final checks.
