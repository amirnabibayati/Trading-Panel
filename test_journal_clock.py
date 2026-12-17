"""Regression for a broker at UTC+2, just before Tehran midnight."""
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import patch
from copy import deepcopy
from journal_clock import JournalClock
from archive import stamp,build
from openpyxl import load_workbook
from io import BytesIO

with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    engine=SimpleNamespace(storage=folder,link=None)
    opened=1797540198
    end=1797540819
    member=dict(id='1',time=opened,end=end,entry=1,sl=2,tp=3,lot=.01,current=1,pnl=0)
    group=dict(member,symbol='XAUUSD',members=[member],native=True,startMs=opened*1000+321,
               endMs=end*1000,number=18,left=0,count=1,buy=True,notes=['']*4,
               events=[dict(ticket='1',kind='MT5 open',at=opened,before=[1,2,3],after=[1,2,3])])
    state=dict(groups=[group],rows=[member],tickMs=end*1000)
    original=deepcopy(state)
    clock=JournalClock()
    clock.display(engine,state)
    with patch('journal_clock.time.time',return_value=end-7200+1):
        output=clock.display(engine,dict(state,tickMs=end*1000+1000))
    assert state==original
    trade=output['groups'][0]
    assert stamp(trade['time'])=='2026-12-17 22:13:18'
    assert stamp(trade['end'])=='2026-12-17 22:23:39'
    assert trade['startMs']==(opened-7200)*1000+321 and trade['duration']==10
    assert trade['events'][0]['at']==trade['members'][0]['time']==trade['time']
    book=load_workbook(BytesIO(build([trade],0)))
    assert book.worksheets[0]['C4'].value==stamp(trade['time'])
    assert book.worksheets[1]['F4'].value==stamp(trade['end'])
    assert JournalClock().display(engine,state)['groups']==output['groups']
    clock.observe(end,end+86400)
    assert clock.utc(end)==end-7200
    print('PASS journal, Excel, midnight, restart, stale quote, raw data unchanged')
