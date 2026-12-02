"""Installed product labels and native geometry only; no titles, documents, or account data."""
import sys,json,winreg
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import psutil
from husky_havoc.desktop_environment import DesktopEnvironment
from husky_havoc.windows import user32
from ctypes import wintypes as W
import ctypes
categories={'browser':('chrome','edge','firefox','brave','opera'),'music':('spotify',),'AI chat':('chatgpt','claude','codex'),
 'messaging':('teams','slack','discord','whatsapp','telegram'),'editor':('code','visual studio','notepad'),
 'office':('office','word','excel','powerpoint','libreoffice'),'PDF':('acrobat','foxit','sumatra'),
 'media':('vlc','media player'),'files':('explorer',),'settings':('systemsettings',)}
def category(name):
 return next((k for k,v in categories.items() if any(x in name.lower() for x in v)),None)
products=set()
for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
 for branch in (r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'):
  try:
   with winreg.OpenKey(hive,branch) as key:
    for i in range(winreg.QueryInfoKey(key)[0]):
     try:
      with winreg.OpenKey(key,winreg.EnumKey(key,i)) as item:
       name=winreg.QueryValueEx(item,'DisplayName')[0]
       if category(name): products.add(name)
     except OSError: pass
  except OSError: pass
native=DesktopEnvironment();native.scan();windows=[]
for w in native.windows:
 pid=W.DWORD();user32.GetWindowThreadProcessId(w.handle,ctypes.byref(pid))
 try: name=psutil.Process(pid.value).name()
 except psutil.Error: continue
 if category(name): windows.append({'application':name,'category':category(name),'geometry':list(w.rect.__dict__.values()),'maximized':bool(user32.IsZoomed(w.handle)),'handle':w.handle})
report={'installed_products':[{'name':n,'category':category(n)} for n in sorted(products)],'accessible_windows':windows,
 'desktop_visible':native.desktop_visible,'taskbars':len(native.taskbars),
 'scope':'Registry product labels and EnumWindows geometry only. No document titles, UI text, process command lines, or screenshots. No applications launched.',
 'ChatGPT_browser':'Not verified: browser page content is intentionally not inspected.',
 'Spotify':'Available for geometric audit' if any('spotify' in w['application'].lower() for w in windows) else 'No accessible Spotify window in this tool desktop; physical interaction unverified.'}
(ROOT/'reports/cognitive-desktop-upgrade/application-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
