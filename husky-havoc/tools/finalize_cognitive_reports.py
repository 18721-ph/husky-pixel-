import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/cognitive-desktop-upgrade'
p=OUT/'asset-integrity.md';p.write_text(p.read_text(encoding='utf-8').replace('frozen-integrity.json','visual-verification.json'),encoding='utf-8')
perf=json.loads((OUT/'perception-performance.json').read_text())
with (OUT/'performance.md').open('a',encoding='utf-8') as f:
    f.write('\nLive foreground probes (read-only browser roles/bounds):\n\n')
    for r in perf['probes']:
        f.write(f"- {r['application']}: {r['elapsed_seconds']:.2f} s elapsed, {r['sampled_child_cpu_seconds']:.2f} sampled CPU seconds, {r['sampled_peak_child_rss_mib']:.2f} MiB peak child RSS.\n")
    f.write('\nThe 2.51% idle measurement exceeds the 2% target. App plus a live UIA child can exceed 150 MiB; separate observations suggest approximately 156–162 MiB, not a simultaneous combined measurement. Repeated cold PowerShell startup is the main measured perception cost. A persistent native UIA worker remains an optimization task. Focus invalidations can add probes beyond the 15-second baseline.\n')
(OUT/'test-results.json').write_text(json.dumps({'command':'.venv/Scripts/python.exe -m unittest discover -s tests -q','tests':92,'passed':92,'seconds':25.130,'scope':'Automated source tests including mocked transactions, scheduler, native Qt runtime, inherited locomotion/physics/desktop tests. No real rearrangement.'},indent=2))
(OUT/'protected-region-tests.md').write_text('# Protected-region validation\n\nSee [experiment results](locomotion.md), protected-region-results.json, experiments/navigation.csv and test-results.json. Automated cases cover whole-body inflation, blocked destinations, a second obstructing control, conservative no-safe-point suppression, sleeping single-click relocation, and command recovery. Zero sampled overlap is specific to the synthetic test set. Real ChatGPT and Spotify obstruction duration is unmeasured. Click commitment retains the operating-system multi-click interval to prevent a second click reaching an underlying control after premature relocation.\n',encoding='utf-8')
print('Final reports updated')
