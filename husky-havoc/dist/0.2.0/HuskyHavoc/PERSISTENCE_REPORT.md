# Persistence investigation — 0.2.0

## Evidence before changes

- Baseline: all 13 tests passed. The launcher already used `setQuitOnLastWindowClosed(False)`, held strong references to the companion/tray/overlay, and created an independent Qt top-level overlay. Closing animation studio preserved its visibility. There was no Explorer handle passed into window construction and no normal-launch auto-exit timer.
- An existing user-launched HuskyHavoc process was running with Explorer as its parent and no smoke-test arguments. It was left untouched. The tool desktop could not enumerate that process's windows or obtain the user's foreground window, so the exact reported Explorer-close incident could not be observed directly.
- A reproducible defect was found: on the available display, a **normal maximized captioned window** was classified as fullscreen because its outer bounds covered the monitor. Quiet mode then hid the overlay while its process and Qt event loop remained alive. Baseline evidence: `validation/upgrade/persistence-before.json`.

## Changes and scope of conclusion

Fullscreen detection now rejects invisible/minimized windows, the shell desktop, and ordinary maximized captioned windows. Borderless/fullscreen windows still use same-monitor native rectangle checks. Existing hide/pause/continue and quiet settings are unchanged. The maximized false positive is a confirmed defect, **not a confirmed diagnosis of the user's exact Explorer-close event**.

Normal packaged launches have no timeout and no console dependency. Source launches from `python.exe launch.py` now start a detached `pythonw.exe` companion; `--foreground` remains available for diagnostics. Existing single-instance locking remains active, with a separate explicit diagnostic-instance namespace used only by tests. No service, task, automatic startup change or registry modification was made.

An app-local rotating `lifecycle.log` records startup, visibility reason and requested shutdown. It contains no pointer coordinates, screenshots, keys, window titles or user activity history. Default location is `%LOCALAPPDATA%\HuskyHavoc\lifecycle.log`; a diagnostic `--settings` path places the log beside that file. It distinguishes intentional hiding/fullscreen suppression from a future process-lifetime failure.

## Actual testing versus remaining physical checks

Real PowerShell and Command Prompt test parents exited; their independently launched companions remained alive and completed their seven-second smoke lifetimes. See `validation/upgrade/parent-exit.json`. Native tests cover own-window ownership, auxiliary closure, maximized/minimized/fullscreen classification, transparent hit testing and the actual tray Exit QAction.

Not physically tested: closing the user's Explorer or VS Code, switching/minimizing unrelated user applications, locking/unlocking Windows, or real-game fullscreen transitions. Those would disrupt the active session and cannot be inferred from simulation. No claim is made that all possible launcher job-object policies have been bypassed.

The final packaged executable was also launched without a smoke timeout by a short-lived test parent. It reached visible startup and remained alive throughout twelve seconds after that parent exited; only the isolated diagnostic child was then terminated for cleanup. See `validation/upgrade/normal-package-persistence.json`. Embedded package code matches current source (`packaged-code.json`).

## Launch the upgrade

The old running executable is not overwritten. Exit the old Husky through its tray menu before launching the new one (normal single-instance protection intentionally prevents duplicates):

```powershell
& 'C:\Users\user\Desktop\side projects\husky-havoc\dist\0.2.0\HuskyHavoc\HuskyHavoc.exe'
```

Keep the entire portable folder, including `_internal`, together. Source launch: `.venv\Scripts\python.exe launch.py` from the project directory.
