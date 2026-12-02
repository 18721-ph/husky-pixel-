"""Bounded Shell COM capability and coordinate-only mutation boundary."""
import json,os,subprocess
from pathlib import Path

class ShellUnavailable(RuntimeError):pass

class ShellLayout:
    def call(self,request=None):
        source=Path(__file__).with_suffix('.cs').read_text()
        payload=json.dumps(request or {})
        script="""$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.Encoding]::UTF8
Add-Type -ReferencedAssemblies System.Core,Microsoft.CSharp,System.Drawing -TypeDefinition @'
SOURCE
'@
$r=ConvertFrom-Json 'PAYLOAD'
if($r.id){[HuskyShellLayout]::Position($r.id,[int]$r.old[0],[int]$r.old[1],[int]$r.target[0],[int]$r.target[1])}
[HuskyShellLayout]::Read() | ConvertTo-Json -Depth 5 -Compress
""".replace('SOURCE',source).replace('PAYLOAD',payload.replace("'","''"))
        exe=os.path.join(os.environ.get('SystemRoot',r'C:\Windows'),'System32','WindowsPowerShell','v1.0','powershell.exe')
        try:
            result=subprocess.run([exe,'-NoProfile','-NonInteractive','-STA','-Command',script],capture_output=True,timeout=8,creationflags=subprocess.CREATE_NO_WINDOW)
            if result.returncode:raise ShellUnavailable('Supported desktop Shell view unavailable; real organization disabled')
            data=json.loads(result.stdout.decode('utf-8-sig'))
            if data['autoArrange']:raise ShellUnavailable('Auto-arrange is enabled; no Windows setting was changed')
            if data['spacingX']<=0 or data['spacingY']<=0:raise ShellUnavailable('Unreliable desktop grid')
            return data
        except (OSError,ValueError,subprocess.TimeoutExpired) as e:raise ShellUnavailable('Shell query unavailable or timed out') from e
    def snapshot(self):return self.call()
    def position(self,identity,old,target):return self.call({'id':identity,'old':old,'target':target})
