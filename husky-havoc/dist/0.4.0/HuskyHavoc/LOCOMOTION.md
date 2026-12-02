# Husky Havoc 0.4.0 — smoother turning

Boundary turns now brake before the edge, pivot through the approved turn poses at rest, and accelerate away. Cursor direction requests wait for that sequence. Taskbar motion preserves the turn; moving window supports carry the ground anchor. The existing artwork and manifests are unchanged.

Open **Animation studio → Locomotion comparisons** to compare A–G at actual 128 px desktop size. Select walking, trotting, or sprinting; pause, slow playback, or step through the scene. A is the original control; G is the selected default.

The self-contained [browser comparison](reports/locomotion-research/visual-comparisons/comparison.html) also provides side-by-side playback and scrubbing. The [research summary](reports/locomotion-research/research-summary.md) explains the sources and experimental limits. See [final evaluation](reports/locomotion-research/final-evaluation.md) for results.

Optional diagnostic switches:

```text
HuskyHavoc.exe --turning-mode A
HuskyHavoc.exe --turning-mode G --locomotion-trace turn.csv
```

Tracing is off by default. The baseline switch is a debugging control; use a separate `--diagnostic-instance` only when deliberately running a second copy. Normal launches retain singleton behavior. Keep the executable with its `_internal` folder.

These are biomechanically inspired sprite transitions. Paw contacts are approximate. The existing frames cannot supply continuous anatomical rotation or perfectly constrained paws, and emergency clamps after abrupt geometry changes may still be visibly abrupt.
