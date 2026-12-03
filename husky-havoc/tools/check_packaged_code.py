"""Compare packaged project code with final source, ignoring filesystem filenames."""
import json
import types
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader

ROOT = Path(__file__).resolve().parents[1]
archive = CArchiveReader(str(ROOT / "dist/0.5.1/HuskyHavoc/HuskyHavoc.exe"))
modules = archive.open_embedded_archive("PYZ.pyz")

def signature(value):
    if isinstance(value, types.CodeType):
        return (value.co_code, value.co_names, value.co_varnames, value.co_argcount,
                value.co_flags, tuple(signature(item) for item in value.co_consts))
    if isinstance(value, tuple): return tuple(signature(item) for item in value)
    return value

differences = []
for path in (ROOT / "husky_havoc").glob("*.py"):
    if path.stem in ('transport','utility'):continue # Archived research, deliberately not runtime features.
    name = "husky_havoc" if path.stem == "__init__" else f"husky_havoc.{path.stem}"
    packaged = modules.extract(name)
    source = compile(path.read_text(encoding="utf-8"), str(path), "exec", dont_inherit=True)
    if signature(packaged) != signature(source): differences.append(name)
report = {"source_package_code_mismatches": differences}
(ROOT / "reports/cleanup-0.5.1/packaged-code.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report))
raise SystemExit(bool(differences))
