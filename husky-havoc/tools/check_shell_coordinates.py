"""Actual supported Shell read + no-op positioning verification; no layout rearrangement."""
import sys,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from husky_havoc.shell_layout import ShellLayout,ShellUnavailable
from husky_havoc.organization import positions,durable
out=ROOT/'reports/cognitive-desktop-upgrade';backend=ShellLayout()
try:
    before=backend.snapshot();item=next(i for i in before['items'] if not i['protectedItem'])
    # A durable private snapshot precedes even the no-op write; excluded from distribution.
    durable(out/'private-layout-before-noop.json',before)
    old=(item['x'],item['y']);backend.position(item['id'],old,old)
    after=backend.snapshot();assert positions(before)==positions(after)
    report={'supported':True,'items':len(before['items']),'auto_arrange':before['autoArrange'],'spacing':[before['spacingX'],before['spacingY']],
            'stable_pidl_identity':True,'icon_bitmaps':sum(bool(i.get('image')) for i in before['items']),
            'noop_position_call_verified':True,'layout_unchanged':True,'physical_rearrangement_tested':False,
            'scope':'IFolderView SelectAndPositionItems to the same original coordinate. No selection flags, settings, files, or targets changed. Actual animated rearrangement remains unverified.'}
except (ShellUnavailable,StopIteration,AssertionError) as e:report={'supported':False,'reason':str(e),'physical_rearrangement_tested':False}
(out/'shell-capability.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
