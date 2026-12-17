"""Synthetic MT5 data only. No terminal, network, or orders."""
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import sys,tempfile,json
from pathlib import Path
from control import observe,levels
from research import trades,replay,run
from lab import worker,profile

mt=Mock()
mt.account_info.return_value=None
mt.DEAL_REASON_TP=5
mt.DEAL_REASON_SL=4
with patch.dict(sys.modules,{'bridge':NS(m=mt)}):
    import engine as e

def setup():
    ps={str(i):NS(sl=90,tp=110,volume=.02,identifier=i,ticket=i,type=0) for i in range(1,5)}
    db={k:dict(id=k,plan=dict(auto=True,trail=True,group='a' if k!='4' else 'b'),
               lot=.02,sl=90,tp=110,expected=levels(p)) for k,p in ps.items()}
    return db,ps

for field,value in [('sl',92),('sl',0),('tp',0),('tp',111),('volume',.01)]:
    db,ps=setup()
    setattr(ps['3'],field,value)
    for _ in range(2):assert not observe(db,ps,mt,lambda:None)
    assert len(db['3']['events'])==1
    assert all(v.get('manual') and not v['plan']['auto'] and not v['plan']['trail'] for v in list(db.values())[:3])
    assert db['4']['plan']['trail']
    e.manage(ps['1'],db['1'])

for reason in (0,1,2,3,4,5):
    db,ps=setup()
    ps.pop('2')
    mt.history_deals_get.return_value=[]
    assert observe(db,ps,mt,lambda:None)=={'a'}
    mt.history_deals_get.return_value=[NS(entry=0,volume=.02),NS(entry=1,volume=.02,reason=reason,time=99,sl=90,tp=110)]
    assert not observe(db,ps,mt,lambda:None)
    assert db['1']['plan']['auto']==(reason in (4,5))
    assert db['4']['plan']['trail']

db,ps=setup()
e.db=db
e.save=Mock()
e.live=lambda:ps
e.account=lambda:(None,True)
mt.order_check.return_value=NS(comment='',retcode=0)
mt.order_send.return_value=NS(comment='',retcode=mt.TRADE_RETCODE_DONE)
e.edit(ps['1'],95,110)
ps['1'].sl=95
observe(db,ps,mt,e.save)
assert not db['1'].get('manual')
ps['3'].tp=115
try:e.edit(ps['1'],96,110)
except ValueError:pass
else:raise AssertionError('late manual sibling edit ignored')
assert mt.order_send.call_count==1 and db['1']['manual']
try:e.action(dict(id='1',op='trail'))
except ValueError:pass
else:raise AssertionError('stale UI rearmed after takeover')
e.action(dict(id='1',op='trail',controlVersion=db['1']['controlVersion']))
assert db['1']['plan']['trail'] and db['2']['manual']
for initial in (-4,0,.2,.5,.75):
    db,ps=setup()
    e.db=db
    p=ps['1']
    p.profit=initial;p.swap=0
    mt.order_send.reset_mock()
    e.action(dict(id='1',op='be',be=.5))
    assert mt.order_send.call_count==int(initial>=.5)
    assert db['2']['plan']['trail'] and p.sl==90
    if initial<.5:
        assert db['1']['bePending']==.5
        p.profit=.49
        e.manage(p,db['1'])
        assert not mt.order_send.called
        p.profit=.5
        e.manage(p,db['1'])
    e.manage(p,db['1'])
    assert mt.order_send.call_count==1 and not db['1'].get('bePending')
db,ps=setup()
e.db=db
p=ps['1']
p.profit=-1;p.swap=0;p.price_current=100
e.action(dict(id='1',op='be',be=.5))
e.action(dict(id='1',op='be',cancel=True,controlVersion=1))
assert not db['1'].get('bePending')
e.action(dict(id='1',op='edit',sl=95,tp=115,trail=True,controlVersion=2))
assert db['1']['plan']['trail'] and db['1']['expected']==[95,115,.02]
p.sl=95;p.tp=115
try:e.edit(p,85,115)
except ValueError:pass
else:raise AssertionError('automatic risk increase')
e.action(dict(id='1',op='edit',sl=85,tp=115,trail=False,controlVersion=3))
assert not db['1']['plan']['trail'] and db['1']['expected']==[85,115,.02]
print('PASS BE in loss, flat, partial profit, immediate exit, cancel and edit')
print('PASS group takeover, pending history, SL/TP, rearm and pre-send race guard')

with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    records={str(i):dict(id=str(i),time=i*10,end=i*10+2,plan={'group':str(i)},pnl=1,buy=True) for i in range(1,15)}
    records['20']=dict(records['1'],id='20')
    records['21']=dict(records['2'],id='21',end=None)
    records['3']['end']=500
    rows=trades(records)
    assert len(rows)==13 and rows[0]['pnl']==2
    assert replay(rows)[0]['n']==2
    (folder/'state.json').write_text(json.dumps(records))
    for task in ('test','report'):
        args=dict(folder=str(folder),task=task,provider='off',en=True,metrics={})
        assert worker(args)==run(folder,task,'off',True,{})
    with patch('research.run_model',return_value='OK') as cloud:
        assert run(folder,'behavior','codex',True,{})=='OK'
        assert 'ticket' not in cloud.call_args.args[0]
    assert profile(dict(profile='eco'))['quote']==450
print('PASS isolated worker, model, grouped journal replay, overlap exclusion and aggregate-only prompt')
