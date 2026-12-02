import subprocess
from pathlib import Path
p=subprocess.Popen(['C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\dist\\0.2.0\\HuskyHavoc\\HuskyHavoc.exe', '--diagnostic-instance', 'normal-package-persistence', '--settings', 'C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\validation\\upgrade\\normal-package-settings.json'],close_fds=True)
Path('C:\\Users\\user\\Desktop\\side projects\\husky-havoc\\validation\\upgrade\\normal-package.pid').write_text(str(p.pid))
