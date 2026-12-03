# 0.5.1 movement cleanup

The reported cursor-nearby rise was traced to 0.5.0's recent-pointer protection rectangle, elevated candidate selection, hidden coordinate reassignment and persistent virtual resting height. Control avoidance shared the same unsupported elevation path. The touch-to-move source change alone did not remove those paths from the previously delivered executable.

The new controller never writes character coordinates and never owns physics. Pointer coordinates are used only for explicitly requested horizontal following. Single click is a no-op. Explicit relocation selects a reachable horizontal destination, requests ordinary walking and uses the existing turning/acceleration controller. Protected controls can stop/hide the overlay without relocating it. No route is invented across a blocked interval.

Removed runtime logic:
- Cursor rectangles as obstacles/platforms.
- Hidden repositioning and unsupported resting heights.
- Composer-rim traversal and automatic icon-parkour routes.
- Automatic sideways translation during the bipedal clip.
- Vertical interpolation in icon-mischief walking; elevated icons and off-ground destinations are rejected.
- The gated organization animation playback that interpolated unsupported poses. Real rearrangement remains disabled.

The prior behavior reproduced an unsupported move from (500,700) to (516,528.288) during the new obstruction regression. The corrected regression preserves (500,700) while changing only visibility.

Validation: 99 tests passed in 15.924 seconds, including nearby cursor observation plus interaction sampling, no-op sleeping click, continuous ground relocation, pointer-above-ground following, refusal to freeze airborne commands, no scripted bipedal drift, old parkour settings ignored, elevated icon rejection and inherited turning/taskbar/monitor-roaming checks. Package/native smoke and frozen-asset verification are separate JSON records here.

Scope: approved visual files are unchanged. Existing stylized gravity-based stunts, supported window exploration, optional explicit dragging and taskbar support remain. Historical laboratory algorithms/transport prototypes remain source-only evidence, not runtime features. This is not a claim of exhaustive physical validation across all applications or new performance measurements.
