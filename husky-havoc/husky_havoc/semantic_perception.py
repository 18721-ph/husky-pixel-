"""Bounded foreground-only UIA metadata. Never query Name, Value, Text, or patterns."""
import json,subprocess,os,queue,threading
from dataclasses import dataclass
from .desktop_environment import Rect

@dataclass(frozen=True)
class Region:
    rect: Rect
    role: str='unknown'
    priority: int=50
    confidence: float=1

SCRIPT=r'''
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$root=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]HANDLE)
$cache=New-Object System.Windows.Automation.CacheRequest
foreach($p in @('BoundingRectangle','ControlType','HasKeyboardFocus','IsOffscreen')) {
 $cache.Add([System.Windows.Automation.AutomationElement]::($p+'Property'))
}
$cache.TreeScope=[System.Windows.Automation.TreeScope]::Element
$scope=$cache.Activate(); $rows=@(); $queue=New-Object System.Collections.Queue
$queue.Enqueue(@($root,0)); $visited=0
try {
 $walker=[System.Windows.Automation.TreeWalker]::ControlViewWalker
 while($queue.Count -gt 0 -and $visited -lt 240) {
  $pair=$queue.Dequeue();$e=$pair[0];$depth=$pair[1];$visited++
  try {
   $v=$e.GetUpdatedCache($cache).Cached;$r=$v.BoundingRectangle
   if(-not $v.IsOffscreen -and -not $r.IsEmpty -and $r.Width -gt 0) {
    $role=$v.ControlType.ProgrammaticName.Replace('ControlType.','')
    if(($v.HasKeyboardFocus -and $role -notin @('Window','Pane')) -or $role -in @('Edit','Button','TabItem','MenuItem','Slider','ComboBox','DataItem','Text')) {
     $rows+=@{rect=@($r.Left,$r.Top,$r.Right,$r.Bottom);role=$role;focused=$v.HasKeyboardFocus}
    }
   }
   if($depth -lt 7) {
    $child=$walker.GetFirstChild($e);$count=0
    while($null -ne $child -and $count -lt 50) {$queue.Enqueue(@($child,($depth+1)));$child=$walker.GetNextSibling($child);$count++}
   }
  } catch {}
 }
} finally {$scope.Dispose()}
@{regions=@($rows);visited=$visited;status='available'} | ConvertTo-Json -Depth 5 -Compress
'''

def probe(handle,callback=None):
    if not handle: return {'regions':[],'status':'no-foreground'}
    executable=os.path.join(os.environ.get('SystemRoot',r'C:\Windows'),'System32','WindowsPowerShell','v1.0','powershell.exe')
    script=SCRIPT.replace('HANDLE',str(int(handle)))
    try:
        with subprocess.Popen([executable,'-NoProfile','-NonInteractive','-MTA','-Command',script],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as p:
            if callback: callback(p)
            try: out,_=p.communicate(timeout=4)
            except subprocess.TimeoutExpired: p.kill();p.communicate();return {'regions':[],'status':'timeout'}
            finally:
                if callback: callback(None)
            if p.returncode: return {'regions':[],'status':'unavailable'}
            return json.loads(out.decode('utf-8-sig'))
    except (OSError,ValueError): return {'regions':[],'status':'unavailable'}

class PerceptionWorker:
    def __init__(self):
        self.requests=queue.Queue(1);self.results=queue.Queue(1);self.busy=False;self.closed=False;self.child=None
        self.thread=threading.Thread(target=self.run,daemon=True,name='Husky geometry-only UIA');self.thread.start()
    def run(self):
        while True:
            handle=self.requests.get()
            if handle is None:return
            data=probe(handle,self.child_changed)
            if not self.closed:self.results.put((handle,data))
    def child_changed(self,p):
        self.child=p
        if self.closed and p and p.poll() is None:p.terminate()
    def submit(self,handle):
        if self.busy or self.closed:return
        self.busy=True;self.requests.put_nowait(handle)
    def receive(self):
        try:data=self.results.get_nowait();self.busy=False;return data
        except queue.Empty:return None
    def close(self):
        self.closed=True
        if self.child and self.child.poll() is None:self.child.terminate()
        try:self.requests.put_nowait(None)
        except queue.Full:pass
