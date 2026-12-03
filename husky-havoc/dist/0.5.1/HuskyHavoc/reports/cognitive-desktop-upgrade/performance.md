# Performance measurements

{
  "elapsed": 300.9,
  "interactive_idle": {
    "mean_cpu_one_core": 2.51,
    "peak_rss_mib": 76.05,
    "rss_first_last_mib": [
      75.88,
      71.83
    ]
  },
  "reactions": {
    "mean_cpu_one_core": 4.52,
    "peak_rss_mib": 78.24,
    "rss_first_last_mib": [
      75.65,
      74.04
    ]
  },
  "desktop_observation": {
    "taskbars": 0,
    "desktop_visible": false,
    "visible_application_windows": 0,
    "network_state": "internet",
    "power": "PowerStatus(present=True, percent=32, plugged=False)"
  },
  "physical_testing": "Automated native-window checks in the tool desktop; no physical user gestures, Explorer/VS Code close, or lock/unlock test."
}

The measurement is a five-minute tool-desktop run. CPU is relative to one logical core. It does not establish actual foreground UIA subprocess CPU/RSS or long-running stability over hours. Child RSS is recorded per sample, but no accessible foreground was present. Live UIA probes have separate timings in semantic-compatibility.json. Under-2% idle CPU and under-150 MiB aggregate memory are targets, not universal guarantees.

Live foreground probes (read-only browser roles/bounds):

- chrome.exe: 3.26 s elapsed, 1.39 sampled CPU seconds, 83.81 MiB peak child RSS.
- brave.exe: 1.66 s elapsed, 1.38 sampled CPU seconds, 79.49 MiB peak child RSS.

The 2.51% idle measurement exceeds the 2% target. App plus a live UIA child can exceed 150 MiB; separate observations suggest approximately 156–162 MiB, not a simultaneous combined measurement. Repeated cold PowerShell startup is the main measured perception cost. A persistent native UIA worker remains an optimization task. Focus invalidations can add probes beyond the 15-second baseline.
