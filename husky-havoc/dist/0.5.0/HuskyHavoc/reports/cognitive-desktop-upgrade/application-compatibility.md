# Application compatibility

Supported read-only registry discovery and current-window enumeration found installed Chrome, Brave, Edge, Office, Acrobat, VLC, Visual Studio Code and Visual Studio. The actual accessible windows audited were Chrome (maximized) and Brave. The final role-only UIA probe found 11 Chrome Button regions and 15 Brave Button/Document regions. See application-audit.json and semantic-compatibility.json for geometry and capability evidence.

No names, values, document text, URLs, messages or account details were queried. We did not identify the current browser page as ChatGPT. Spotify was not available as an accessible open window; Spotify playback/title avoidance and tab-creation persistence are unverified. Installation discovery is not an application compatibility pass. Messaging, Office, PDF, editor and media interactions were not physically exercised. Sandboxed native tests see a separate tool desktop; escalated read-only metadata probes see the actual desktop.
