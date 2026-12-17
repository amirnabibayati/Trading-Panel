from news_ai import Briefing,now
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import time

def wait(b):
    for _ in range(200):
        if not b.busy:return
        time.sleep(.01)
    raise AssertionError('timeout')

with TemporaryDirectory() as tmp,patch('news_ai.calendar',return_value=[dict(date=now().isoformat())]),patch('news_ai.analyze',return_value='OK') as model:
    b=Briefing(Path(tmp))
    b.action('aiRun')
    assert not model.called
    b.action('aiSave',mode='daily')
    assert not model.called
    b.action('aiRun')
    wait(b)
    assert b.action('aiStatus')['report']=='OK'
    b=Briefing(Path(tmp))
    for op in ('aiStatus','aiRun','aiStatus'):b.action(op)
    assert model.call_count==1
    assert not b.action('aiSave',mode='off')['report']
    assert not b.action('aiStatus')['report']
    assert model.call_count==1
with TemporaryDirectory() as tmp,patch('news_ai.calendar',return_value=[dict(date=now().isoformat())]),patch('news_ai.analyze',side_effect=RuntimeError) as model:
    b=Briefing(Path(tmp))
    b.action('aiSave',mode='manual')
    assert not model.called
    b.action('aiRun')
    wait(b)
    assert b.action('aiSave',mode='daily')['error']=='model'
    assert model.call_count==1
print('PASS off/manual/daily, restart reuse and failure limit')

from news_ai import unpack
from news_moves import measure
import json
for bias in ('up','down','neutral','invalid'):
    r=unpack(json.dumps(dict(report='details',summary='brief',bias=bias)))
    assert r==('details','brief',bias if bias in ('up','down') else 'neutral')
assert unpack('legacy')[2]=='neutral'
bars=[dict(time=i*60,open=2000,close=2000) for i in range(5)]
for change in (1,-1,0):
    bars[-1]['close']=2000+change
    assert measure(bars,[0],300)=={'0':change}
    assert measure(bars,[0],299)=={}
    assert measure(bars[1:],[0],300)=={}
print('PASS summaries, direction validation, completed five-minute moves')

from datetime import datetime,timedelta
from news_ai import TZ
start=datetime(2026,12,17,5,tzinfo=TZ)
with TemporaryDirectory() as tmp,patch('news_ai.now') as clock,patch('news_ai.calendar',return_value=[]),patch('news_ai.analyze',return_value='OK') as model:
    clock.return_value=start
    b=Briefing(Path(tmp))
    b.action('aiSave',mode='six',limit=2)
    b.action('aiRun')
    wait(b)
    b=Briefing(Path(tmp))
    for hours,count in [(5,1),(6,2),(12,2),(18,2),(19,2),(21,2),(22,3)]:
        clock.return_value=start+timedelta(hours=hours)
        b.action('aiRun')
        wait(b)
        assert model.call_count==count,(hours,model.call_count)
for mode in ('weekly','daily'):
 with TemporaryDirectory() as tmp,patch('news_ai.now') as clock,patch('news_ai.calendar',return_value=[dict(date='2026-12-18T10:00'),dict(date='2026-12-21T11:00')]),patch('news_ai.analyze',return_value='OK') as model:
    clock.return_value=start
    b=Briefing(Path(tmp))
    b.action('aiSave',mode=mode,market_ready=lambda:False)
    assert not model.called
    b.action('aiStatus',market_ready=lambda:True)
    assert not model.called
    b.action('aiRun',market_ready=lambda:True)
    wait(b)
    def check(stamp,count):
        clock.return_value=datetime.fromisoformat(stamp).replace(tzinfo=TZ)
        current=Briefing(Path(tmp))
        current.action('aiRun',market_ready=lambda:True)
        wait(current)
        assert model.call_count==count,(stamp,model.call_count)
    n=1 if mode=='weekly' else 2
    check('2026-12-18T00:01',1)
    check('2026-12-18T02:10',1)
    check('2026-12-18T02:31',n)
    check('2026-12-19T13:00',n)
    check('2026-12-21T02:29',n)
    check('2026-12-21T02:31',n+1)
    check('2026-12-21T10:00',n+1)
print('PASS market day, new week, restart, weekend, fresh quote gate and 6h cap')

with TemporaryDirectory() as tmp,patch('news_ai.now',return_value=start),patch('news_ai.calendar',return_value=[dict(date=start.isoformat())]),patch('news_ai.analyze',return_value='cloud') as cloud,patch('local_ai.local_news',return_value='local') as local:
    b=Briefing(Path(tmp))
    for provider,text in [('codex','cloud'),('ollama','local'),('codex','cloud'),('ollama','local')]:
        b.action('aiSave',mode='daily',provider=provider)
        b.action('aiRun')
        wait(b)
        state=Briefing(Path(tmp)).action('aiStatus')
        assert state['provider']==provider and state['report']==text and state['used']==1
    assert cloud.call_count==local.call_count==1
print('PASS independent caches, quotas and provider switches')
