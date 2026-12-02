import subprocess
from pathlib import Path
p=subprocess.Popen(['C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\dist\\0.3.0\\HuskyHavoc\\HuskyHavoc.exe', '--diagnostic-instance', 'desktop-normal-package-persistence', '--settings', 'C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\validation\\desktop\\normal-package-settings.json'],close_fds=True)
Path('C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\validation\\desktop\\normal-package.pid').write_text(str(p.pid))
