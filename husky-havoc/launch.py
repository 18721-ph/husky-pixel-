import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    # The packaged GUI binary already has no console. Source launches use pythonw
    # so closing a terminal cannot deliver its console-close event to the pet.
    if (os.name == "nt" and not getattr(sys, "frozen", False)
            and Path(sys.executable).name.lower() == "python.exe"
            and "--foreground" not in sys.argv and "--smoke-seconds" not in sys.argv):
        subprocess.Popen([str(Path(sys.executable).with_name("pythonw.exe")),
                          str(Path(__file__).resolve()), "--foreground", *sys.argv[1:]],
                         cwd=Path(__file__).resolve().parent,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         close_fds=True, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    else:
        from husky_havoc.app import main
        raise SystemExit(main())
