# Third-party components

The portable application dynamically loads Python, Qt, PySide6 and Shiboken. The build script copies available upstream license texts into `licenses/` and leaves shared libraries replaceable in `_internal/`.

- Python 3.14.7: Python Software Foundation license; https://www.python.org/downloads/source/
- PySide6 / Shiboken 6.12.1 and Qt libraries: upstream LGPL/GPL/commercial licensing as applicable to the included components. Upstream notices are distributed with the build. Source: https://code.qt.io/cgit/pyside/pyside-setup.git/ and https://code.qt.io/cgit/qt/ . This application uses QtCore, QtGui, QtWidgets and optional QtMultimedia, not Qt WebEngine.
- PyInstaller 6.22.3: GPL with bootloader exception, used for packaging; https://pyinstaller.org/
- Pillow 13.0.0 (development asset tools/tests only): HPND; https://python-pillow.github.io/
- psutil 7.2.2 (validation only): BSD-3-Clause; https://github.com/giampaolo/psutil

No paid service is required by the application and there is no runtime network communication.
Original character generation and processing provenance are in `assets/source/PROVENANCE.md`.

The installed PyPI wheel metadata declares LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only. The wheel's license directory includes a commercial-alternative notice; this build uses the open-source option, not a purchased commercial license. Upstream describes the available licenses at https://doc.qt.io/qtforpython-6/ and https://doc.qt.io/qtforpython-6/licenses.html . GNU LGPLv3 and GPLv3 texts are included separately under `licenses/`.
