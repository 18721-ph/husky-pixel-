# Locomotion research — Husky Havoc 0.4.0

The implementation uses predictive braking, a stationary pivot through existing turn poses, and a smooth departure. It is a stylized 2D controller inspired by locomotion and animation research, not a reconstruction of canine biomechanics. All approved image and manifest bytes remain unchanged.

## Evidence and its implementation consequence

| Primary source | Relevant finding or principle | Implementation consequence and limits |
|---|---|---|
| [Haagensen et al., 2022, Exploring the limits to turning performance with size and shape variation in dogs](https://pubmed.ncbi.nlm.nih.gov/36268759/) ([institutional abstract](https://research.usc.edu.au/esploro/outputs/journalArticle/Exploring-the-limits-to-turning-performance/99681396102621)) | Turning performance depends on speed, radius, body configuration, and force constraints; tighter turns constrain speed. | Brake before a sharp reversal. Heading and velocity are separate. A screen-boundary pivot is not the continuous curved trajectory studied in dogs; no biological parameter values are copied. |
| [Maes and Abourachid, 2013, Gait transitions and modular organization of mammal locomotion](https://pubmed.ncbi.nlm.nih.gov/23531814/) | Gait transitions involve coordinated limb timing, with stance and swing serving different mechanical roles. | Use approximate contact frames when entering and leaving the pivot. Sprite indices are visual annotations, not measured gait phases or tracked limbs. |
| [UCI animation principles](https://ics.uci.edu/~fowlkes/class/ics162/exercises/animation_principles.html) | Anticipation, action, termination, timing, and ease-in/ease-out communicate believable movement. | Add a short anticipation interval and gradual braking/departure. Show six existing turn poses over 300 ms; do not stretch, crossfade, or deform the artwork. |
| [Molkov et al., Speed-dependent turning strategies in a computational model of quadrupedal locomotion](https://pmc.ncbi.nlm.nih.gov/articles/PMC13237494/) | Different turning strategies have speed-dependent effects in a planar, mouse-like model. | Treat walking, trotting, sprinting, and aerial play as different contexts. This model does not establish canine sprite timings, aerial dynamics, or full 3D balance. |
| [Craig Reynolds, Steering Behaviors for Autonomous Characters, 1999](https://www.red3d.com/cwr/steer/gdc99/) | Arrival reduces speed near a destination; prediction supports avoidance; steering and locomotion are distinct layers. | Compute a stopping region before collision and arbitrate direction intent separately from pose playback. Screen clamps remain an explicit emergency fallback. |
| [Berscheid and Kröger, Jerk-limited Real-time Trajectory Generation, 2021](https://www.roboticsproceedings.org/rss17/p015.html) | Velocity, acceleration, and jerk constraints can be treated explicitly in trajectory generation. | Bound the derivative peaks of a quintic velocity profile by extending its duration. This is a simple analytic profile, not Ruckig, an optimal trajectory solver, or a claim of globally bounded jerk after emergency clamps. |
| [Kovar, Schreiner and Gleicher, Footskate Cleanup for Motion Capture Editing, 2002](https://graphics.cs.wisc.edu/Papers/2002/KSG02/) | Contact constraints and motion editing can reduce footskate when the necessary motion/contact information is available. | Hold world position during the pivot and use approximate planted poses. No skeleton, IK, or calibrated paw trajectories exist here, so numeric foot-sliding measurements are intentionally absent. |

## Baseline diagnosis

`baseline-source/` preserves the original affected modules. `pre-change-hashes.json` records assets and source before changes. `locomotion_baseline.py` retains the original physics implementation for the isolated control. The actual pre-change `Companion.tick` measurement is `traces/baseline-runtime.csv`, summarized in `baseline-metrics.json`.

The original boundary branch in `Physics.step` integrates the full velocity, clamps position, sets velocity to zero, and reverses facing in the same fixed step. The app then requests the turn clip and recovers to idle. For a sprint at 220 logical px/s, the pre-change 60 Hz observation measured a peak acceleration of 13,200 px/s² and jerk of 792,000 px/s³. Fixed 120 Hz experimental derivatives are larger; do not compare values from different sampling rates directly.

Cursor chasing and environment sequences also assigned facing immediately. This could flip a moving sprite before its old velocity had decayed. Collision handling was the primary avoidance method. Multiple fixed steps within a render tick could reuse the old target velocity and issue wall requests repeatedly. However, `AnimationController.play` already rejects the same unfinished clip: repeated requests do not prove repeated animation resets. The experiment counts actual accepted clip starts separately from facing changes.

All inspected locomotion/turn anchors are centered at x=128, y=232 in the 256 px source images. Mirroring therefore does not move the mathematical anchor. The changing silhouette can still create apparent body motion; no anchor teleport was demonstrated. Alpha bounds reach approximately 0.42969 of display size horizontally, covered by the existing 0.43 collider half-width. Original physics clamps the final position, so there is no persistent screen penetration, despite the collision impulse.

Movement uses a 120 Hz accumulator, but the original animation advances at the configured rate independently of horizontal speed. This mismatch is visible during stopping and acceleration. Long application stalls are capped at 100 ms; the app drops excess wall time rather than catching up through the desktop.

## Controller and frame selection

The hybrid runs APPROACH → ANTICIPATE → DECELERATE → PLANT → TURN → ACCELERATE → RESUME. Airborne/vertical-surface transitions cancel horizontal turning; fullscreen and ordinary pause freeze it. Losing a window support falls through existing physics. Taskbar height changes only update the ground anchor. Moving supports carry their previous horizontal offset before relative locomotion advances.

The stopping estimate is `v²/(2a)`, where `a = |v|/braking_duration`, plus travel during anticipation, a 100 ms timing allowance, and a visible-width margin. For a symmetric quintic velocity decrease the displacement is also `|v| * duration / 2`. The duration is at least `1.875*|v|/Amax` and `sqrt(5.774*|v|/Jmax)`. Those bounds apply to feasible planned turns, not abrupt support changes, startup acceleration, explicit pickup, or emergency recovery.

External metadata in `turning.py` annotates walk frames 0/3, trot 3/5, and sprint 0/5 as approximate contacts. Turn frames already progress from the original side through a front pose to the opposite side. Rendering retains the original orientation throughout that clip; logical facing commits at the stationary midpoint. The original anchor, nearest-neighbor renderer, image colors, and manifest timing remain intact. Runtime selection advances turn poses at the chosen experimental timing.

Rendered review found that speed-linked gait playback could freeze a stretched running pose close to zero speed. E/G now hold the selected contact frame below 25% of cruise speed while braking/departing. This is an explicit visual correction, not a measured paw constraint. There can still be pose discontinuities between different approved clips. No interpolated anatomy is invented.

Size scales cruise speed and acceleration/jerk bounds; gait speed scales braking duration. Surface bounds restrict the stopping region. Existing personality selection chooses gait, retreats, curious pauses, and queued playful stunts, thereby affecting turn speed/context. The default does not randomly inject F's airborne hop into an ordinary boundary pivot. F remains available in the lab; existing jump/stunt interactions remain available after a safe turn. This avoids claiming that an unvalidated personality-specific timing grid was tested.

## Reproduction and scope

Run from the project directory with the project virtual environment:

```powershell
.\.venv\Scripts\python.exe tools/experiment_turning.py
.\.venv\Scripts\python.exe tools/render_turning.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe tools/validate_locomotion.py --seconds 300
.\.venv\Scripts\python.exe tools/build.py
```

Research dependencies are in the `research` optional dependency group. The normal executable does not import Matplotlib, Pillow, psutil, or experiment tracing. Live diagnostics: `--turning-mode A` retains the original control, `--turning-mode G` selects the default, and `--locomotion-trace PATH.csv` explicitly enables CSV recording. The studio exposes all seven isolated candidates.

The grid tests 27 configurations, each with 120 deterministic scenarios. The chosen point minimizes `p95 jerk/10000 + 2*p95 duration` after geometry/contact/oscillation gates and a six-pose readability constraint of at least 40 ms per pose. The latter is a design heuristic, not a published biological threshold. The grid is small enough to evaluate fully; failed configurations are excluded from selection rather than tuned further. Approximate phase tolerance is held at two frames, not optimized. Braking and departure durations are coupled in this grid.

Each candidate sees the same 120 scenarios: five movement contexts, two directions, three sizes, and four frame schedules. Resolution, DPI labels, surface context, and interruptions are deterministically assigned. This is a fractional coverage matrix, not a full factorial design; several factors are correlated, so it cannot establish isolated causal effects. DPI labels do not alter logical-coordinate physics. Separate Qt scale checks cover actual rendering. Taskbar/window simulation moves vertical support; actual moving-window carry and disappearance are integration tests. Post-stunt/support-loss simulations exercise eligibility gates, not full ballistic trajectories. Click/network scenarios flag deferral; app tests verify real arbitration. Vertical walls and screen corners retain the existing wall/climb/fall mechanics rather than pretending the horizontal controller models 2D surface turning.

Metrics record maximum substep velocity change, not a formal discontinuity estimator. Ground error is relative to the moving support; world-space anchor height is also traced. A's penetration is post-clamp and zero, whereas new-controller emergency penetration reports the pre-clamp excursion. Completion measures the maneuver interval: A ends idle, G resumes travel. CPU seconds and process RSS in the experiment CSV measure accelerated in-process simulations, not production idle utilization; native performance is reported separately. Frame schedule metrics are input intervals, not GPU presentation latency. Foot sliding remains a visual/approximate assessment.
