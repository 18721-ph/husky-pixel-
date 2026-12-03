# Persistence findings and limits

The packaged smoke test initially sampled at two seconds and found no overlay although the process remained alive and exited normally. The test now waits for native overlay readiness with a ten-second bound. The repeat observed the overlay after 2.01 seconds, verified singleton exit and normal shutdown. Both reports are retained; the initial observation is not discarded as a product pass.

The implementation previously conflated some maximized windows with fullscreen suppression and lacked a single native visibility repair policy. These are code-level failure mechanisms; the user's intermittent disappearance was not captured live, so a unique original root cause is not proven.

VisibilityGuard distinguishes user-hidden, temporary-hide, session-locked, fullscreen-hidden, fullscreen-paused, protected-region-clearance, visible, shell-cloaked, invalid-native-handle and lost-topmost. It restores unexpected native/Qt invisibility without activation, repairs lost topmost style with SWP_NOACTIVATE, and recreates invalid handles with refreshed system-event registration. Maximized windows are excluded from fullscreen detection. Secure desktop and DWM cloaking are respected.

Native synthetic maximized/fullscreen/minimized checks, independent overlay flags, auxiliary-window close, explicit tray Exit and parent-launcher exit are tested. Lost-HWND recreation, Explorer restart, real browser tabs, GPU applications, actual lock/unlock and virtual-desktop switching have not been physically validated. Topmost-bit repair does not prove recovery from every same-band z-order occlusion. Intentional protection hiding can still make the character disappear while the process remains healthy.
