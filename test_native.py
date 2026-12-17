"""Protocol fixtures. No terminal or trading connection."""
from unittest.mock import patch,Mock
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace as NS
import sys
import native_engine as native
from control import observe

def fails(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('Expected rejection')

plan=dict(d=1,lot=.01,guard=True,cap=40,limit=15,auto=True,method='Fixed',gap=3,step=1,lock=1,be=.5,
          legs=[dict(s=4,t=t,trail=False) for t in (5,10,15)])
v=['session',123,'0123456789abcdef',*native.entry_fields(plan,3000)]
assert len(v)==27 and v[17]==3 and v[19]==5 and v[25]==15
fails(lambda:native.entry_fields(dict(plan,lot=float('nan')),3000))
fails(lambda:native.entry_fields(dict(plan,legs=[]),3000))
fails(lambda:native.entry_fields(dict(plan,cap=0),3000))
mt=Mock()
mt.account_info.return_value=None
with patch.dict(sys.modules,{'bridge':NS(m=mt)}):
    import engine as e
with TemporaryDirectory() as tmp:
    mt.terminal_info.return_value=NS(data_path=tmp)
    link=native.Link(mt,NS(login=1,server='Broker-Demo'),'XAUUSD.std')
    link.folder.mkdir(parents=True)
    ready=link.folder/'ready'
    with patch('native_engine.clock',return_value=10000):
        ready.write_text('7|5000|1')
        fails(lambda:link.request(['ping'],lambda:None))
        assert not (link.folder/'command').exists()
        ready.write_text('7|9999|1')
        assert link.version()==0
        (link.folder/'capabilities').write_text('6|111')
        assert link.version()==0
        (link.folder/'capabilities').write_text('7|111')
        assert link.version()==111
        def respond(delay):
            path=link.folder/'command'
            session,stamp,uid,op=path.read_text().split('|')
            assert session=='7' and op=='ping'
            path.unlink()
            (link.folder/'reply').write_text(uid+'|OK')
        with patch('native_engine.time.sleep',side_effect=respond):link.request(['ping'],lambda:None)
    events=link.folder/'events'
    line='open|2026.12.17 10:30:00|23|0123456789abcdef|2|1|100|3000|2996|3015|0.01|2996|3015|1|0|0|3005|3010|1|90|0|3|1|1|0.5|0|0|0|0'
    move=line.replace('open|','move|').replace('0.01|2996|3015|1|0|0','0.01|3001|3015|1|1|1')
    events.write_bytes((line+'\r\n'+move+'\r\n').encode())
    db={}
    link.sync(db,lambda:None)
    k=db['23']
    assert k['nativeSeq']==events.stat().st_size and k['plan']['stage']==1 and k['sl']==2996
    assert k['expected']==[3001,3015,.01] and k['events'][-1]['kind']=='Panel automation'
    link.offset=0
    link.sync(db,lambda:None)
    assert len(k['events'])==2
    p=NS(sl=3002,tp=3015,volume=.01)
    observe(db,{'23':p},mt,lambda:None)
    assert not k['manual']
    assert native.action_fields(dict(op='be',be=.5,controlVersion=k['controlVersion']),k,p)[0]=='beExit'
    assert native.action_fields(dict(op='edit',sl=3003,tp=3016,trail=True,controlVersion=k['controlVersion']),k,p)[0]=='editTrail'
    pending=move.replace('move|','beExit|').replace('|0.5|','|-0.5|')
    testdb={}
    native.update(testdb,pending.split('|'),1,'XAUUSD.std')
    assert testdb['23']['bePending']==.5
    assert native.action_fields(dict(op='be',cancel=True,be=.5,controlVersion=1),testdb['23'],p)[0]=='beCancel'
    e.manage(p,k)
    fails(lambda:native.action_fields(dict(op='trail',controlVersion=0),k,p))
    e.native_mode=True
    fails(lambda:e.send({}))
    e.account=lambda:(None,True)
    e.live=lambda:{'23':p}
    e.quote=lambda:NS(ask=3000,bid=2999)
    e.link=Mock()
    e.link.request.side_effect=ValueError('offline')
    fails(lambda:e.enter(plan))
    assert not mt.order_send.called and e.link.request.call_count==1
    fails(lambda:e.switch_engine(False))
print('PASS native entry encoding, no fallback, stale heartbeat, ping, replay, ownership and switching guard')
