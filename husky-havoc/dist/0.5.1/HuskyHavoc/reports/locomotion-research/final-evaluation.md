# Final evaluation — Husky Havoc 0.4.0

**Selected default: G, the predictive phase-aware hybrid.** The controller brakes before the edge, holds a contact pose, rotates through approved stationary turn frames, then accelerates away. The approved assets and manifests are unchanged.

## Candidate comparison

Each candidate ran the same 120 deterministic scenarios (840 runs total), after a 27-point × 120-case hybrid parameter search (3,240 grid runs). Values below use logical pixels and 120 Hz numerical derivatives. Full median, p95, and maximum metrics are in [candidate-summary.json](candidate-summary.json); every run is in [experiment-results.csv](experiment-results.csv).

| Candidate | Ordinary-turn gate passes / 120 | Peak acceleration p95 (px/s²) | Peak jerk p95 (px/s³) | Peak jerk maximum | Maneuver duration p95 (s) |
|---|---:|---:|---:|---:|---:|
| A — Original collision control | 120 | 26,400 | 3,168,000 | 6,336,000 | 0.600 |
| B — Stop / pivot / accelerate | 100 | 36,941 | 4,432,942 | 6,261,467 | 1.775 |
| C — Predictive arrival | 120 | 800 | 96,000 | 96,000 | 1.792 |
| D — S-curve | 120 | 1,499 | 32,685 | 107,120 | 1.808 |
| E — Gait-phase arrival | 120 | 800 | 96,000 | 96,000 | 1.842 |
| F — Playful hop-turn | 0 | 800 | 96,000 | 96,000 | 1.792 |
| G — Predictive phase-aware hybrid | 120 | 1,499 | 21,859 | 1,015,729 | 1.975 |

The ordinary-turn gate permits at most 0.5 logical px of pre-clamp penetration, no repeated facing oscillation, and no support-relative anchor error above 0.5 px. A is position-clamped and geometrically valid but has large stop impulses and ends idle. B starts braking too late. C/E are responsive but have abrupt changes in acceleration. D smooths velocity but lacks the explicit anticipation and contact-pose scheduling. F deliberately leaves the ground by 16–64 px: its zero ordinary-turn gate score is expected for an aerial maneuver, not proof of general instability. It remains selectable in the lab and is not the default.

G passed all 120 geometric gates and completed every run. It is not impulse-free: the 256 px sprint / narrow-screen / support-loss case (index 69) needed one emergency clamp with 0.149 px pre-clamp overshoot, producing the reported high maximum jerk. This is explicitly retained in the results. The 95th percentile improves by about 99.3% over A, but that statistic must not hide this worst case. A/G have different endpoints (idle versus resumed travel), and duration includes braking/acceleration for G; 0.600 versus 1.975 seconds is not an equal-task latency comparison.

## Selected parameters

```json
{
  "brake": 0.55,
  "turn": 0.3,
  "departure": 0.55,
  "margin": 0.04,
  "phase_tolerance": 2,
  "anticipation": 0.05,
  "max_acceleration": 1600,
  "max_jerk": 24000
}
```

Base brake/departure: 550 ms; turn: 300 ms; anticipation: 50 ms; margin: 4% of visible width; approximate matching tolerance: two frames. Braking scales with gait speed, and duration expands if derivative limits require it. Bounds scale with display size. The timings are engineering choices from a restricted grid, not biological constants. Personality influences gait and interaction context through existing behavior selection; no unmeasured personality-specific optimum is claimed.

## Rendered assessment

[Interactive before/after comparison](visual-comparisons/comparison.html) · [before/after GIF](visual-comparisons/before-after.gif) · [frame contact sheet](visual-comparisons/contact-comparison.png) · [position, velocity, acceleration and jerk plots](plots/kinematics.png). Individual A–G GIFs are in the same folder. The application studio provides candidate selectors, walk/trot/sprint, real-time playback, 0.25× playback, pause, and stepping.

The isolated contact sheet was inspected at approach, braking, pivot, and departure. Review found a low-speed stretched running pose; the selected controller now holds an existing contact frame below 25% of cruise speed. The corrected sequence shows a stationary pivot through the neutral front pose and departure in the new direction. No blur, crossfade, sprite stretch, or new anatomy was introduced. These observations support G as the current default; they are not a blinded user study or a numerical naturalness score. Continuous anatomical rotation and perfect foot locking remain limited by the available poses.

## Integrated runtime and regression evidence

The real `Companion.tick` harness repeated the original six approaches at a 60 Hz observation rate. Walk/trot/sprint peak jerks fell from 162,000 / 342,000 / 792,000 to approximately 1,007 / 1,808 / 4,171 px/s³ in both directions. Minimum collider clearance was approximately 8.34 / 12.92 / 18.77 px. The new runtime departed in the opposite direction rather than stopping idle. See [integrated-metrics.json](integrated-metrics.json) and both runtime CSV traces. These are isolated simulated-time executions of the actual app, not recordings of physical desktop use.

70 automated tests passed. Coverage includes the original persistence/interaction/desktop suite, the 120-case selected-controller matrix, deferred clicks and network events, no facing reversal while moving forward, fullscreen freeze/resume, taskbar movement, moving-window contact, disappearing support, vertical-surface cancellation, emergency clamping, opt-in monitor roaming, and all studio candidates. [DPI rendering checks](dpi-rendering.json) independently rendered the Qt comparison widget at 100%, 125%, 150%, and 200%.

Both PowerShell and cmd launcher parents exited while their isolated companion child remained alive, then the child completed its bounded smoke lifetime: [parent-exit.json](parent-exit.json). The native performance harness checks transparent-region click-through, opaque interactive hits, Ghost mode, no activation, fullscreen recognition, auxiliary-window close, continued visibility, and tray Exit.

## Performance

The final local native measurement lasted 300.56 seconds. Idle average CPU was **0.33% of one core**, with peak RSS **74.57 MiB**. The repeated-sprint/turn workload averaged **4.78%**, with peak RSS **76.24 MiB**. These met the practical idle <2% and memory <150 MiB targets on this machine. See [native-performance.json](native-performance.json).

Per-run CPU seconds and process RSS are recorded for all candidates. Windows CPU-time granularity makes some short-run values zero; these are not zero-cost claims. RSS is the shared experiment process, including cached data. Native measurements are process-specific and were run on the working machine, not a dedicated benchmark host. Frame-time statistics in the deterministic matrix describe the supplied schedule, not actual compositor latency.

## Delivery, verification, and remaining limits

The executable is `dist/0.4.0/HuskyHavoc/HuskyHavoc.exe`, with portable and source ZIPs beside the versioned folder. Keep `_internal` with the executable. Earlier release folders are preserved. [Packaged code check](packaged-code.json), [asset verification](visual-verification.json), and [packaged smoke check](packaged-smoke.json) record the final verification; archive SHA-256 values are in `dist/SHA256SUMS-0.4.0.txt`. All 126 frozen files, including approved assets and the existing animation/renderer/behavior modules, match their baseline hashes.

The tool desktop exposed one monitor, no Explorer desktop icons, and no observable native taskbar. Thus actual taskbar auto-hide, physical multi-monitor transitions, Explorer/VS Code closure, real pointer gestures, and physical lock/unlock were not newly validated here. Surface changes and roaming were tested deterministically; the existing native observers remain in place. Fullscreen restrictions were exercised with our own windows. No private desktop content was captured.

The matrix is fractional and has correlated conditions. Vertical surfaces retain existing climb/fall behavior; the new controller is horizontal. Aerial F uses a stylized hop and is retained for comparison, not enabled as an ordinary automatic pivot. Foot sliding is approximate, not quantitatively calibrated. Emergency geometry changes can cause abrupt corrections. Ordinary startup and unrelated behavior stops remain acceleration-limited rather than globally jerk-limited. Opt-in monitor roaming keeps the existing discrete monitor transfer semantics.

Research sources, equations, root-cause details, frame annotations, sampling limitations, and reproduction commands are in [research-summary.md](research-summary.md).
