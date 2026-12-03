# Husky Havoc 0.3.0 — desktop awareness

The approved character, all original assets, animation timings, renderer, and autonomous selection engine remain unchanged. The original persistence fix was verified before integration: all 34 preceding tests passed and all 126 frozen files matched their original SHA-256 hashes. This release adds read-only observers and optional environmental behavior around that foundation.

## Features and defaults

| Feature | Behavior and boundaries |
| --- | --- |
| Dynamic taskbar ground | Reads real taskbar HWND rectangles and appbar state, including auto-hide queries per monitor. The visible upper edge supports grounded paws; the physical screen bottom is the fallback. Ground movement preserves walk/sit/sleep animation progress. Airborne motion lands against current supports without being attached to the taskbar. Bottom taskbars are supported; top/side taskbars use the screen-floor fallback. |
| Desktop icon mischief | When the desktop is foreground and target regions are exposed, locate local desktop shortcuts and the localized Recycle Bin through Shell/UIA metadata. Walk, investigate, circle/paw using existing clips. Optional thief sequence creates a separate click-through icon copy, carries it with a mouth-offset approximation, drops/hides it near the Bin or another icon, celebrates and returns. No real icon is hidden, moved or modified. |
| Internet watchdog | Uses Network List Manager's aggregate connectivity bits to distinguish disconnected, local-only, internet and unknown. Eight-second stabilization, coalescing and a three-minute outage revisit interval. Walk toward reliable notification geometry when available; otherwise react in place. Existing expression/peek poses substitute for a silent bark. Restoration triggers a jump. |
| Battery guardian | Reads battery presence, percentage and AC state. Threshold crossings below 20% and 10%, charger changes, and full charge produce bounded reactions. Critical unplugged power suppresses ordinary activity while retaining explicit input. |
| Window exploration | Visible, unminimized, uncloaked, unoccluded top edges become optional supports. Current-process windows are excluded. Walk, pause on edges, jump to nearby reachable supports, fall when support disappears, and return to ground. No foreign parenting or window manipulation. |
| System events | Out-of-context geometry/foreground notifications, display changes, session lock/unlock, power/device broadcasts, idle-return detection and time-period transitions. Notifications only mark observations dirty or enter a bounded inbox; user input has priority. |

Desktop Awareness preferences independently control taskbar ground, mischief, virtual carrying, Recycle Bin comedy, network, battery, window exploration, device reactions, idle-return reactions, frequency and sound. All requested features default on, frequency is 50 (medium), and sound is off. The tray's **Pause Desktop Interactions** stops environmental sequences and clears pending reactions while retaining safe ground tracking.

Cursor reactions, click-triggered stunts, petting and occasional chasing remain enabled. Pickup/dragging defaults **off**; cursor/petting sensitivity defaults to **60%**. The first pre-0.3 settings load applies those requested defaults once; subsequent choices persist. An existing Ghost preference is retained. No startup or Windows setting is changed.

## Safety, scheduling and graceful degradation

There are no filesystem mutations in the icon adapter, no UIA action/invoke patterns, no Explorer injection, no input synthesis, no screenshots, no window-title collection, and no network probes. Desktop shortcut paths and icon bytes exist only in transient memory. The observer does not enumerate USB files, adapter identifiers, Wi-Fi names or private application contents. The existing lifecycle log remains limited to app startup, visibility and shutdown reasons.

Taskbar/window geometry normally polls at 4 Hz with faster 33ms updates during transitions; native geometry notifications invalidate the cache. Application window enumeration is bounded. Shell/UIA queries run in a separate, hidden, timeout-limited Windows PowerShell helper. There is one outstanding worker request. Metadata normally refreshes every 30 seconds, or approximately three seconds during icon mischief. The helper is terminated on app shutdown if still active; it never changes execution policy. Explorer handle changes invalidate icon targets. Unsupported providers return unavailable data and skip that feature.

Each environmental sequence has at most 12 stages and a 50-second deadline. The coalescing event inbox has at most 12 entries and 30-second expiry. Critical battery/network events rank ahead of ordinary event reactions. Direct input, hiding, quiet/fullscreen suppression, locking and pausing cancel routes and props. Landings and noninterruptible stunts defer new reactions. Real taskbar pixels, monitor activation edges and observed window title-bar bands remain click-through.

Icon traversal is a theatrical walk across the desktop plane, independent of gravity while the sequence owns its position. Cancellation above ordinary ground restores a natural fall. It never teleports or relocates a real desktop object. Exact sniff/bite/dig/bark poses are not present in the approved library, so existing actions are intentionally reused.

## Verification

See [validation ledger](validation/desktop/QA.md), [native observations](validation/desktop/observations.json), [runtime measurements](validation/desktop/native-performance.json), [helper cost](validation/desktop/helper-performance.json), and [hash verification](validation/desktop/visual-verification.json).

The automated suite contains 56 tests, including the original regressions. Native synthetic platform testing moved **our own test window**, not Explorer's taskbar, through 99 position/pose samples: every sample aligned paws and preserved animation progress. Real OS observations returned internet connectivity and battery/AC status. The tool desktop exposed no Explorer/taskbar/desktop-icon windows. Consequently actual auto-hide taskbar behavior, icon discovery/carrying, physical Explorer closure/restart, lock/unlock, Ethernet/Wi-Fi/VPN changes, USB changes and charging transitions are **not physically verified**. No adapter, battery, desktop shortcut or Windows configuration was changed for testing.

The final five-minute run averaged 0.42% idle CPU (one-core percentage), with 73.68 MiB peak idle RSS; reaction workload averaged 3.50% and peaked at 87.40 MiB. A separate forced helper startup took 1.19 seconds, with a 95.15 MiB helper/compiler peak and 147.86 MiB combined peak in that cold-start measurement. Real provider costs remain unverified.

The five-minute runtime records main-process CPU/RSS and native click-through, focus flags, auxiliary closure, fullscreen classification, visibility persistence and explicit tray Exit. Helper startup is measured separately, including its compiler child. These are local development measurements, not a guarantee for every Shell provider or proof of no long-term leaks. Physical Windows 10, mixed DPI and monitor hotplug remain acceptance items.

## Persistence and launch

The confirmed preceding defect was ordinary maximized windows being mistaken for fullscreen. That fix remains intact. The user's exact Explorer-close incident remains unconfirmed; see [persistence report](PERSISTENCE_REPORT.md). Packaging uses a new versioned folder and does not overwrite or stop the old running companion.

Exit the old instance via its tray menu, then run:

```powershell
& 'C:\Users\user\Desktop\side projects\husky-havoc\dist\0.3.0\HuskyHavoc\HuskyHavoc.exe'
```

Keep the complete portable folder, including `_internal`, together. Portable/source archives and SHA-256 delivery hashes are in `dist`.

## Windows API references

- [SHAppBarMessage](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/nf-shellapi-shappbarmessage) and [ABM_GETAUTOHIDEBAREX](https://learn.microsoft.com/en-us/windows/win32/shell/abm-getautohidebarex) provide read-only appbar queries. Live GetWindowRect geometry, rather than appbar reservation height alone, drives the ground.
- [UI Automation threading guidance](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-threading) motivates isolation from the UI thread. [SHGetFileInfo](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/nf-shellapi-shgetfileinfow) supplies temporary icon handles, which are released with DestroyIcon.
- [INetworkListManager.GetConnectivity](https://learn.microsoft.com/en-us/windows/win32/api/netlistmgr/nf-netlistmgr-inetworklistmanager-getconnectivity) supplies OS aggregate connectivity; [SYSTEM_POWER_STATUS](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-system_power_status) supplies battery/AC state.
- [SetWinEventHook](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwineventhook) is used out of context with SKIPOWNPROCESS. Callbacks remain in Husky's process, with no DLL injected into Explorer.
