import subprocess
from pathlib import Path
p=subprocess.Popen(['C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\.venv\\Scripts\\pythonw.exe', 'C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\launch.py', '--smoke-seconds', '7', '--diagnostic-instance', 'desktop-parent-powershell', '--settings', 'C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\validation\\desktop\\test-settings.json'],close_fds=True)
Path('C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\validation\\desktop\\powershell-child.pid').write_text(str(p.pid))
