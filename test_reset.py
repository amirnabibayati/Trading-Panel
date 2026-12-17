from panel_reset import reset
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    e=NS(account=lambda:(NS(equity=123),False),db={'1':dict(end=4)},m=NS(positions_get=lambda:()))
    c=NS(job=None,revision=0,pending='photo')
    a=NS(job=None)
    def run(word='RESET'):reset(root,e,c,a,word)
    def blocked(word='RESET'):
        try:run(word)
        except ValueError:pass
        else:raise AssertionError()
        assert e.db and marker.exists() and xls.exists()
    marker=root/'journal-photos.flag'
    marker.touch()
    for key in ('a','b'):
        folder=root/'journals'/(key*16)
        folder.mkdir(parents=True)
        (folder/'settings.json').touch()
        (folder/'journal.sqlite').touch()
        (folder/'market.sqlite').touch()
        (folder/'1-after.jpg').touch()
        (folder/'custom.txt').touch()
        xls=folder/'Trading-History.xlsx'
        xls.touch()
    blocked('NO')
    for ps in (None,(1,)):
        e.m.positions_get=lambda:ps
        blocked()
    e.m.positions_get=lambda:()
    state=folder/'state.json'
    state.write_text('{"2":{}}')
    blocked()
    state.write_text('{"2":{"end":3}}')
    original=Path.rename
    def locked(f,to):
        if f==xls:raise PermissionError()
        return original(f,to)
    with patch.object(Path,'rename',locked):blocked()
    run()
    assert not e.db and not marker.exists() and not xls.exists() and not c.pending
    assert not list(root.rglob('*.sqlite'))
    assert len(list(root.rglob('custom.txt')))==2 and not list(root.rglob('*.jpg'))
    print('PASS reset: confirmation, positions, unknown history, locked archive rollback, clean reset')
