# Local perception and navigation

Foreground-window and focus notifications invalidate a bounded cache. A worker queries UI Automation control type, bounding rectangle, focus and offscreen state only, at most 240 nodes, depth 7 and 50 children per node. Queries have a four-second subprocess timeout. Background refresh is 15 seconds; foreground observation is 250 ms, quiet observation 1000 ms. No cloud inference or content capture is used.

Focused editable/document regions, controls and recent pointer geometry form protected rectangles. Entire sprite-square bounds plus margin are inflated into configuration-space obstacles. Unknown/stale accessibility falls back to the foreground window rectangle; if no safe point exists, the overlay is intentionally suppressed. Nonfocused whole Document/Window containers are not treated as buttons. Role-only metadata cannot distinguish a song title from other Text or identify a ChatGPT composer by brand.

A bounded visibility graph evaluates geometric alternatives. Executable composer routes use validated ballistic jumps, an upper virtual rim and descent. Segment collision checks complement trajectory sampling. Utility scores prioritize eligibility/interference before curiosity and repetition. Impossible routes retreat or hide; general visibility-graph corners are not executed as walks through air.

Microsoft: [UIA caching](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-cachingforclients), [focused-element cached metadata](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomation-getfocusedelementbuildcache). Planning basis: [LaValle, configuration space](https://lavalle.pl/planning/ch6.pdf). These support the design, not a claim of application-specific validation.
