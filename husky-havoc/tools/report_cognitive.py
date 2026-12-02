"""Generate reproducible delivery documentation and synthetic actual-size previews."""
import json,sys,csv,statistics,shutil
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'reports/cognitive-desktop-upgrade'
from husky_havoc.animation import Library
library=Library(ROOT/'assets/manifest.json')
traces=json.loads((OUT/'experiments/navigation-traces.json').read_text())
images=[]
for frame_number in range(150):
    t=frame_number/30
    im=Image.new('RGBA',(1000,460),'#142436');draw=ImageDraw.Draw(im)
    for row,mode in enumerate(('linear-control','ballistic-surface')):
        top=row*230;draw.text((20,top+12),mode+' | 128 logical pixels | synthetic composer',fill='white')
        draw.rectangle((400,top+140,600,top+220),fill='#653946',outline='#f29999')
        draw.line((0,top+220,1000,top+220),fill='#6a8090')
        samples=traces[mode];sample=min(samples,key=lambda s:abs(s[0]-t));_,point,kind=sample
        action='jump' if kind=='jump' else 'walk';clip=library.clips[action]
        frame=clip.frames[int(t/.08)%len(clip.frames)]
        source=Image.open(library.root/frame.path).convert('RGBA');scale=128/source.width
        sprite=source.resize((128,round(source.height*scale)),Image.Resampling.NEAREST)
        im.alpha_composite(sprite,(round(point[0]-frame.anchor[0]*scale),round(top+220+point[1]-700-frame.anchor[1]*scale)))
    images.append(im.convert('RGB'))
images[0].save(OUT/'previews/composer-before-after.gif',save_all=True,append_images=images[1:],duration=33,loop=0)
images[50].save(OUT/'previews/composer-before-after.png')
docs={
'README.md':'''# Cognitive desktop upgrade — 0.5.0

This is a bounded release, not acceptance of the entire specification. Persistence repair, local semantic protection, click relocation, a short additive stunt, navigation experiments and guarded organization infrastructure are implemented. Real organization remains preview-only because physical transportation has not passed its acceptance gate. No actual desktop layout was changed during validation.

Read [limitations](limitations.md) before enabling optional behavior. Evidence: [application audit](application-compatibility.md), [persistence](persistence.md), [architecture](semantic-navigation.md), [experiments](locomotion.md), [organization](organization-safety.md), [scheduling](scheduling.md), [undo](transactions.md), [performance](performance.md), [animation](animation-consistency.md), [integrity](asset-integrity.md).

Previews: [composer before/after](previews/composer-before-after.gif), [short bipedal stunt](previews/bipedal.gif). Each character is rendered at 128 logical pixels. These are synthetic demonstrations, not screenshots of private applications. Existing turning comparisons remain in ../locomotion-research/.
''',
'application-compatibility.md':'''# Application compatibility

Supported read-only registry discovery and current-window enumeration found installed Chrome, Brave, Edge, Office, Acrobat, VLC, Visual Studio Code and Visual Studio. The actual accessible windows audited were Chrome (maximized) and Brave. The final role-only UIA probe found 11 Chrome Button regions and 15 Brave Button/Document regions. See application-audit.json and semantic-compatibility.json for geometry and capability evidence.

No names, values, document text, URLs, messages or account details were queried. We did not identify the current browser page as ChatGPT. Spotify was not available as an accessible open window; Spotify playback/title avoidance and tab-creation persistence are unverified. Installation discovery is not an application compatibility pass. Messaging, Office, PDF, editor and media interactions were not physically exercised. Sandboxed native tests see a separate tool desktop; escalated read-only metadata probes see the actual desktop.
''',
'persistence.md':'''# Persistence findings and limits

The implementation previously conflated some maximized windows with fullscreen suppression and lacked a single native visibility repair policy. These are code-level failure mechanisms; the user's intermittent disappearance was not captured live, so a unique original root cause is not proven.

VisibilityGuard distinguishes user-hidden, temporary-hide, session-locked, fullscreen-hidden, fullscreen-paused, protected-region-clearance, visible, shell-cloaked, invalid-native-handle and lost-topmost. It restores unexpected native/Qt invisibility without activation, repairs lost topmost style with SWP_NOACTIVATE, and recreates invalid handles with refreshed system-event registration. Maximized windows are excluded from fullscreen detection. Secure desktop and DWM cloaking are respected.

Native synthetic maximized/fullscreen/minimized checks, independent overlay flags, auxiliary-window close, explicit tray Exit and parent-launcher exit are tested. Lost-HWND recreation, Explorer restart, real browser tabs, GPU applications, actual lock/unlock and virtual-desktop switching have not been physically validated. Topmost-bit repair does not prove recovery from every same-band z-order occlusion. Intentional protection hiding can still make the character disappear while the process remains healthy.
''',
'semantic-navigation.md':'''# Local perception and navigation

Foreground-window and focus notifications invalidate a bounded cache. A worker queries UI Automation control type, bounding rectangle, focus and offscreen state only, at most 240 nodes, depth 7 and 50 children per node. Queries have a four-second subprocess timeout. Background refresh is 15 seconds; foreground observation is 250 ms, quiet observation 1000 ms. No cloud inference or content capture is used.

Focused editable/document regions, controls and recent pointer geometry form protected rectangles. Entire sprite-square bounds plus margin are inflated into configuration-space obstacles. Unknown/stale accessibility falls back to the foreground window rectangle; if no safe point exists, the overlay is intentionally suppressed. Nonfocused whole Document/Window containers are not treated as buttons. Role-only metadata cannot distinguish a song title from other Text or identify a ChatGPT composer by brand.

A bounded visibility graph evaluates geometric alternatives. Executable composer routes use validated ballistic jumps, an upper virtual rim and descent. Segment collision checks complement trajectory sampling. Utility scores prioritize eligibility/interference before curiosity and repetition. Impossible routes retreat or hide; general visibility-graph corners are not executed as walks through air.

Microsoft: [UIA caching](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-cachingforclients), [focused-element cached metadata](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomation-getfocusedelementbuildcache). Planning basis: [LaValle, configuration space](https://lavalle.pl/planning/ch6.pdf). These support the design, not a claim of application-specific validation.
''',
'locomotion.md':'''# Locomotion experiments

The previous A–G turning controller comparison was rerun for 120 scenarios per candidate (840 rows), with identical scenario inputs in experiments/turning.csv. Controller G remains the runtime controller; prior methodology, ground-anchor approximations and before/after turning previews remain in ../locomotion-research/.

Protected-region experiments cover three sizes, two directions, five obstacle heights and four frame-rate labels, 120 cases per method. Frame-rate labels repeat the same 120 Hz sampled collision trajectory and are not independent variable-render-rate trials. Linear crossing had median 3.117 s and maximum 3.45 s overlap. Both visibility-graph and ballistic surface candidates had zero sampled overlap in these cases. Median duration was 5.378 s for the geometric route and 4.226 s for the executable ballistic route. These are synthetic fixed rectangular composers, not measured ChatGPT sessions. See protected-region-results.json and experiments/navigation.csv.

48 transport endpoint cases reached the requested virtual endpoint exactly. This proves interpolation registration only, not anatomical anchors, floor support, safe interruption or a convincing illusion. Transport therefore fails release acceptance for actual Shell mutation. The additive stunt has frame/anchor checks, not measured biological joint dynamics or expert animation approval.
''',
'organization-safety.md':'''# Desktop organization safety

Actual desktop coordinate changes are authorized by the user. This implementation uses supported IFolderView and SelectAndPositionItems with stable PIDLs. It does not inject Explorer, manipulate remote memory or move/delete/rename files. A real-desktop probe enumerated 38 items and their icon bitmaps, observed 75×105 grid spacing and auto-arrange off, wrote one item's unchanged original coordinate, then verified that every position was unchanged. This is API capability evidence, not a real rearrangement test.

Real manual and scheduled rearrangement is explicitly gated off: the eight virtual transport prototypes do not yet guarantee supported surfaces, convincing contact and interruption-safe resumption. Preview remains available with grouped, uniform, edge and deterministic daily random layout choices. Multi-monitor/nonzero-origin layouts are also rejected pending native/logical coordinate calibration. Auto-arrange is never disabled by the app. Protected system icons and persisted exclusions are respected; cyclic occupied destinations are rejected rather than staged speculatively.

Original Shell icons remain visible while a temporary representation would travel. Avoiding that duplication without changing desktop settings is unresolved. Extension-based folder classification, native grid-origin calibration and all eight choreography methods require additional physical validation. No prototype is advertised as production-ready transport.

[IFolderView](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-ifolderview), [SelectAndPositionItems](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-ifolderview-selectandpositionitems), [Microsoft supported positioning example](https://devblogs.microsoft.com/oldnewthing/20211122-00/?p=105948).
''',
'scheduling.md':'''# Scheduling validation

Internal local-time opportunities default to 11:00 and 18:00, 50% each, maximum one success daily and a 15-minute grace period. Settings permit two daily sessions, different times, probability, grace and layout strategy. Persistent deterministic draws prevent rerolling a rejected opportunity after restart. Successful sessions and evaluated opportunities are distinct records.

Tests cover restart, daily cap, two-session override, ineligibility, grace, missed slots and probability zero. No Windows task, startup entry or wake timer is installed. Eligibility requires visible idle desktop, screen on, unlocked and no conflicting interaction/fullscreen state. The physical transport acceptance gate makes real scheduling ineligible in 0.5.0; schedule logic is tested but no real scheduled organization session was run. Screen-off notification handling is tested synthetically, not by physically powering off the display.
''',
'transactions.md':'''# Transactions and restore

LayoutTransaction persists a snapshot and monitor configuration before mutation, journals pending coordinates before the Shell call, verifies the complete expected layout afterward and records completion. Recovery accepts only the exact before or after state of a pending write. External movement, identity changes, Explorer-view changes, additions/removals, auto-arrange and display changes invalidate stale plans. Recovery never silently overwrites a newer layout. Reverse-order undo uses the same write-ahead checks.

Automated mock tests cover commit/undo, crash after write, crash during undo, protected/overlapping targets, stale identities and user-created layout conflicts. The only real Shell write was an unchanged-coordinate capability probe. Real moved-icon undo remains unverified.

To restore a layout created by a compatible completed transaction: stop organization, leave the desktop layout and monitor configuration unchanged, then use tray > Desktop organization > Undo Last Organization. Restore Saved Layout currently targets the same most recent journal, not an arbitrary historical snapshot. Records are under %LOCALAPPDATA%/HuskyHavoc/layouts (or next to a custom settings file). Preserve transaction.json and its archives. If a conflict is reported, no automatic overwrite occurs; arrange the affected icons manually. Do not edit opaque PIDL identities. The private capability-test snapshot is intentionally excluded from delivery archives. This release did not rearrange your desktop, so no restoration is needed for this session.
''',
'animation-consistency.md':'''# Additive animation consistency

Approved files remain unchanged. Twenty-four separate 256×256 frames add a 1.92-second rear/reach/balance/recovery stunt, rendered at the selected pet size. Upright duration is short; sustained human-like walking is not enabled. Feet anchors span source y=235–237; alpha and opaque cell bounds are checked, with hashes in additive-assets/manifest.json. Initial candidate row bleed was rejected; registered-sheet.png supplies runtime frames.

Visual identity review used the approved turn-contact reference on dark/cyan backgrounds. This is a qualitative developer review, not blinded user approval, motion capture or anatomical certification. [Canine sit-to-stand research](https://www.frontiersin.org/journals/bioengineering-and-biotechnology/articles/10.3389/fbioe.2018.00162/full) motivates hind-limb support and a short transition; it does not establish the plausibility of sustained bipedal walking. The source prompt brief and tool provenance are in ../../additive-assets/PROVENANCE.md.
''',
'asset-integrity.md':'''# Asset integrity

approved-assets.json records the approved visual baseline. The pre-existing frozen baseline also covers original animation.py, renderer.py and behaviour.py. verify_frozen.py compares all 126 frozen files and the packaged copies. Additive files live outside assets/ and their loader verifies every SHA-256 before registering the new clip. No original sprite, rendering implementation or animation manifest is replaced. See frozen-integrity.json for the final package check (file naming is determined by the verification tool).
''',
'limitations.md':'''# Remaining acceptance gaps

- Real icon organization is preview-only. Physical transport, actual moved-icon recovery/undo, all eight choreographies and scheduled real mutation are incomplete.
- Actual ChatGPT composer, Spotify, browser-tab creation, Explorer restart, secure screen, GPU applications and virtual desktop transitions have not been physically exercised. Current-browser role/geometry probes and synthetic native tests are the available evidence.
- Multi-monitor real positioning and nonzero native Shell origins are unsupported. Native grid snapping and extensionless-file classification need further validation.
- Parkour is a conservative single-icon excursion and return, not a validated multi-icon chain. It avoids other icon rectangles and aborts when the desktop is obscured; dense layouts may provide no route.
- Expanded explicit commands exist; head/back petting remain the inherited generic petting interaction. Dedicated anatomical interaction zones are incomplete.
- Unknown accessibility can intentionally hide the companion; this is logged as protection clearance. UIA child-process overhead is not included in the sandbox foreground-free performance pass.
- The original disappearance was not reproduced in a real affected app. Repair paths are implemented, but a permanent fix across all listed configurations is not proven.
- Navigation experiments use fixed synthetic rectangles. Frame-rate labels are not independent rendering measurements. Endpoint tests do not validate physical transport.
- Bipedal art is additive and qualitatively checked; anatomical realism and user approval remain open.
- Restore Saved Layout currently aliases last-transaction undo. There is no historical-snapshot chooser.
'''
}
for name,body in docs.items():(OUT/name).write_text(body,encoding='utf-8')
perf=json.loads((OUT/'native-performance.json').read_text())
(OUT/'performance.md').write_text('# Performance measurements\n\n'+json.dumps({k:perf[k] for k in ('elapsed','interactive_idle','reactions','desktop_observation','physical_testing') if k in perf},indent=2)+'\n\nThe measurement is a five-minute tool-desktop run. CPU is relative to one logical core. It does not establish actual foreground UIA subprocess CPU/RSS or long-running stability over hours. Child RSS is recorded per sample, but no accessible foreground was present. Live UIA probes have separate timings in semantic-compatibility.json. Under-2% idle CPU and under-150 MiB aggregate memory are targets, not universal guarantees.\n',encoding='utf-8')
(ROOT/'COGNITIVE_DESKTOP.md').write_text('''# Husky Havoc 0.5.0

Launch the portable executable:

```powershell
& "C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\dist\\0.5.0\\HuskyHavoc\\HuskyHavoc.exe"
```

Single click leaves the Husky in place, including while sleeping. Pointer proximity no longer triggers semantic relocation. Use the explicit Move aside menu command when needed. Double/triple clicks retain stunts/zoomies. The character context menu adds Sit, Stay, Lie down, Stand, Stretch, Follow temporarily, Go away, Return to taskbar, Two-legged stunt and temporary hide. Ghost mode remains available through the tray. Sound and dragging remain off by default.

Local role/bounds-only perception avoids active controls. When no safe area is known the overlay intentionally hides while its process remains running. Desktop-awareness settings expose semantic avoidance and icon parkour.

Desktop organization is **preview-only** in this build: physical transport acceptance has not passed. Supported Shell coordinate APIs, journal/undo and schedule infrastructure exist, but no manual or scheduled request bypasses the gate. No desktop layout was rearranged during validation. Restore instructions and evidence are in [the report](reports/cognitive-desktop-upgrade/README.md), including [remaining limitations](reports/cognitive-desktop-upgrade/limitations.md).
''',encoding='utf-8')
(ROOT/'additive-assets/PROVENANCE.md').write_text('''# Additive bipedal art

Tool: built-in image_gen.imagegen (three generation/edit calls). Reference: approved validation/turn-contact.png. Final source: bipedal/registered-sheet.png; runtime frames: bipedal/frames/00.png through 23.png; manifest: manifest.json. Original art was not regenerated or replaced.

Prompt brief (reconstructed from the generation stages, not an exact transcript): create a 6×4 transparent sheet of 24 short canine rear-up, front-paw lift, hind-leg balance, reach, small step, balance-correction and controlled four-paw recovery poses matching the approved husky identity, fur, markings, eyes, lighting, pixel style and proportions; no human articulation or prolonged upright stance. Second stage: remove opaque background/alpha contamination. Third stage: register poses within 256-pixel cells with consistent foot baselines and eliminate adjacent-row bleed.

Candidate-sheet.png and clean-sheet.png are retained as rejected/intermediate provenance only. Runtime uses registered-sheet.png slices, no palette replacement or original-asset edits. Review is qualitative; anatomical validity is not independently established. Preview: ../reports/cognitive-desktop-upgrade/previews/bipedal.gif.
''',encoding='utf-8')
parent=(ROOT/'tools/check_locomotion_parent_exit.py').read_text().replace('"locomotion-research"','"cognitive-desktop-upgrade"').replace('locomotion-parent-','cognitive-parent-')
(ROOT/'tools/check_cognitive_parent_exit.py').write_text(parent,encoding='utf-8')
print('Wrote reports and actual-size synthetic previews')
