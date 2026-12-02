"""Isolated read-only Shell/UIA query. Bounded process timeout protects the Qt thread.

Only desktop shortcut identity/geometry and notification-area geometry are queried.
No UIA action patterns, filesystem mutation, remote memory, or input synthesis.
"""
import base64
import json
import subprocess
import os
from dataclasses import dataclass
from .desktop_environment import Rect


@dataclass(frozen=True)
class DesktopIcon:
    key: str
    rect: Rect
    recycle: bool = False
    image: bytes = b''


SCRIPT = r'''
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class ShellGeometry {
  public delegate bool Visit(IntPtr h, IntPtr p);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, Visit callback, IntPtr p);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, System.Text.StringBuilder s, int n);
  [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] public struct Info {
    public IntPtr icon; public int index; public uint attrs;
    [MarshalAs(UnmanagedType.ByValTStr, SizeConst=260)] public string name;
    [MarshalAs(UnmanagedType.ByValTStr, SizeConst=80)] public string type;
  }
  [DllImport("shell32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr SHGetFileInfo(string p,uint a,out Info i,uint s,uint f);
  [DllImport("user32.dll")] public static extern bool DestroyIcon(IntPtr icon);
  public static string Icon(string path) {
    Info i; if (SHGetFileInfo(path,0,out i,(uint)Marshal.SizeOf(typeof(Info)),0x100)==IntPtr.Zero) return "";
    try { using(var icon=System.Drawing.Icon.FromHandle(i.icon)) using(var bitmap=icon.ToBitmap()) using(var stream=new System.IO.MemoryStream()) {
      bitmap.Save(stream,System.Drawing.Imaging.ImageFormat.Png); return Convert.ToBase64String(stream.ToArray());
    }} finally { DestroyIcon(i.icon); }
  }
}
'@
$request = REQUEST_JSON | ConvertFrom-Json
$icons = @(); $targets = @{}
$shell = New-Object -ComObject Shell.Application
$folder = $shell.NameSpace(0)
$binName = $shell.NameSpace(10).Self.Name
$paths = @{}
foreach ($item in $folder.Items()) {
  $path = [string]$item.Path
  if (($path.EndsWith('.lnk') -or $path.EndsWith('.url')) -and -not $path.StartsWith('\\')) {
    $paths[[string]$item.Name] = $path
  }
}
foreach ($handle in $request.shells) {
  $script:list = [IntPtr]::Zero
  $callback = [ShellGeometry+Visit] { param($h,$p)
    $name = New-Object System.Text.StringBuilder 128
    [void][ShellGeometry]::GetClassName($h,$name,128)
    if ($name.ToString() -eq 'SysListView32') { $script:list = $h; return $false }; return $true
  }
  [void][ShellGeometry]::EnumChildWindows([IntPtr][long]$handle,$callback,[IntPtr]::Zero)
  if ($script:list -eq [IntPtr]::Zero) { continue }
  $root = [System.Windows.Automation.AutomationElement]::FromHandle($script:list)
  $items = $root.FindAll([System.Windows.Automation.TreeScope]::Children,[System.Windows.Automation.Condition]::TrueCondition)
  for ($n=0; $n -lt [Math]::Min($items.Count,256); $n++) {
    $current = $items.Item($n).Current
    if ($current.IsOffscreen) { continue }
    $name = $current.Name; $isBin = $name -eq $binName
    if (-not $isBin -and -not $paths.ContainsKey($name)) { continue }
    $r = $current.BoundingRectangle
    if ($r.IsEmpty -or $r.Width -le 0) { continue }
    $png = ''; $key = 'recycle'
    if (-not $isBin) { $key=$paths[$name]; try { $png=[ShellGeometry]::Icon($key) } catch {} }
    $icons += @{ key=$key; rect=@($r.Left,$r.Top,$r.Right,$r.Bottom); recycle=$isBin; image=$png }
    if ($icons.Count -ge 32) { break }
  }
}
foreach ($handle in $request.bars) {
  $root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr][long]$handle)
  $conditions = New-Object System.Windows.Automation.OrCondition(
    (New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ClassNameProperty,'TrayNotifyWnd')),
    (New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::AutomationIdProperty,'SystemTrayFrame')))
  $root = $root.FindFirst([System.Windows.Automation.TreeScope]::Descendants,$conditions)
  if ($null -eq $root) { continue }
  $items = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  for ($n=0; $n -lt [Math]::Min($items.Count,160); $n++) {
    $v=$items.Item($n).Current
    if ($v.IsOffscreen) { continue }
    $r=$v.BoundingRectangle; if ($r.IsEmpty -or $r.Width -le 0) { continue }
    # Windows 11 combines these into Quick Settings; otherwise use stable automation IDs.
    $id=$v.AutomationId
    if ($id -match 'Network|SystemTrayIcon') {
      if ($id -match 'Network' -or $v.Name -match 'Internet|Wi-Fi|Ethernet|Network') { $targets.network=@($r.Left,$r.Top,$r.Right,$r.Bottom) }
    }
    if ($id -match 'Power|Battery' -or ($id -match 'SystemTrayIcon' -and $v.Name -match 'battery|charging')) { $targets.battery=@($r.Left,$r.Top,$r.Right,$r.Bottom) }
    if ($id -match 'ControlCenterButton|QuickSettings') { $targets.network=@($r.Left,$r.Top,$r.Right,$r.Bottom); $targets.battery=$targets.network }
  }
}
@{icons=@($icons); targets=$targets} | ConvertTo-Json -Depth 5 -Compress
'''


def discover(shells, bars, process_callback=None):
    # Shell handles are integers, never user-controlled shell text.
    request = json.dumps({'shells': [int(h) for h in shells], 'bars': [int(h) for h in bars]})
    script = SCRIPT.replace('REQUEST_JSON', "'" + request + "'")
    executable = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe')
    try:
        with subprocess.Popen([executable, '-NoLogo', '-NoProfile', '-NonInteractive', '-MTA', '-Command', script],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as process:
            if process_callback: process_callback(process)
            try: stdout, _ = process.communicate(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill(); process.communicate(); return [], {}, 'unavailable'
            finally:
                if process_callback: process_callback(None)
            if process.returncode: return [], {}, 'unavailable'
        data = json.loads(stdout.decode('utf-8-sig'))
        icons = [DesktopIcon(i['key'], Rect(*i['rect']), bool(i['recycle']), base64.b64decode(i['image'])) for i in data.get('icons', [])]
        return icons, {k: Rect(*v) for k,v in data.get('targets', {}).items()}, 'available'
    except (OSError, ValueError, subprocess.TimeoutExpired): return [], {}, 'unavailable'
