from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime
import json
from learning import collect,status,train,store,due,score,period
from lab import worker
from news_ai import TZ

def group(i):
    return dict(number=i,time=i*100,end=i*100+10,buy=True,symbol='XAUUSD',lot=.03,count=3,
                pnl=-3 if i<=20 else 2,session='test',members=[{}, {}, {}])
def signal(t,d=1):
    return dict(state='aligned',d=d,base='M5',candle=t,symbol='XAUUSD',brokerTime=t,
                frames={'M5':dict(rsi=62,direction=1)},legs=[dict(s=2,t=1),dict(s=2,t=3)],lot=.01)
def expect_error(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('missing validation')

with TemporaryDirectory() as tmp:
    path=Path(tmp)
    j='journal'
    m='market'
    assert status(path,j)['mode']=='manual'
    collect(path,[group(i) for i in range(1,31)],(100,99,100),signal(100))
    collect(path,[group(1)],(101,101,102),signal(100))
    assert status(path,m)['opened']==1
    collect(path,[],(102,103,104))
    assert status(path,m)['total']==1 and status(path,j)['total']==30
    with store(path,m) as (db,c):
        assert db.execute('select pnl from samples').fetchone()[0]==4
    collect(path,[],(103,100,101),signal(103,-1))
    collect(path,[],(104,102,103))
    collect(path,[],(105,100,101),signal(105))
    collect(path,[],(200,111,112))
    assert status(path,m)['total']==2 and not status(path,m)['opened']
    assert train(path,m)=='short'
    assert train(path,j,True)=='skip'
    assert worker(dict(folder=tmp,source=j,automatic=False))=='ready'
    c=status(path,j)
    assert c['pending']==1 and not c['active'] and c['report']['old']['n']==10 and c['report']['new']['n']==0
    assert not score(path,signal(100))
    assert train(path,j)=='pending'
    args=dict(pending=1,active=0,confirmed=True)
    expect_error(lambda:status(path,j,'accept',args))
    args['compared']=1
    expect_error(lambda:status(path,j,'accept',dict(args,confirmed=False)))
    status(path,j,'accept',args)
    assert score(path,signal(100))[j]['usd']<0
    expect_error(lambda:status(path,j,'accept',args))
    assert train(path,j)=='same'
    collect(path,[group(31)],None)
    assert train(path,j)=='ready'
    assert status(path,j,'reject',dict(active=1,pending=2,confirmed=True))['active']==1
    assert status(path,j,'rollback',dict(active=1,pending=0,previous=0,confirmed=True))['active']==0
    assert not score(path,signal(100))
    c=status(path,j,'save',dict(modeName='weekly',threshold=50))
    assert status(path,m)['mode']=='manual'
    a=datetime(2026,12,17,12,tzinfo=TZ)
    c.update(period=period('weekly',a))
    assert not due(c,80,a.replace(day=18))
    assert due(c,80,a.replace(day=21))
    assert not due(c,80,a.replace(day=19))
    c.update(mode='daily',period=period('daily',a))
    assert not due(c,80,a) and due(c,80,a.replace(day=18))
    c['mode']='count'
    assert not due(c,80,a) and due(c,81,a)
    c['pending']=3
    assert not due(c,81,a)
    assert status(path,j,'save',dict(modeName='off',threshold=50))['mode']=='off'
    assert train(path,j)=='off'
    print('PASS separated stores, virtual stops/targets, stale gaps, schedule, comparison, approval, rejection and rollback')


from memory_service import Memories
from types import SimpleNamespace as NS
from lab import Lab
from unittest.mock import patch
with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    service=Memories()
    lab=Lab(folder)
    lab.sample=lambda:dict(cpu=10,freeMB=1024)
    e=NS(storage=folder,m=NS(positions_total=lambda:0))
    state=dict(groups=[group(i) for i in range(1,31)],rows=[],tickMs=100000,bid=99,ask=100)
    service.note(folder,dict(signal(100),id='example'),True)
    service.record(e,state,lab,True)
    service.pending.result()
    assert not service.error and status(folder,m)['opened']==1
    assert status(folder,j)['total']==30 and lab.job is None
    status(folder,j,'save',dict(modeName='daily',threshold=50))
    service.last_check=0
    state['rows']=[{}]
    service.record(e,state,lab,True)
    service.pending.result()
    assert lab.job is None
    with patch('learning.now',return_value=a),patch('memory_service.now',return_value=a),patch('memory_service.worker',side_effect=lambda args:train(folder,j,True)):
        service.last_check=0
        state['rows']=[]
        service.record(e,state,lab,True)
        service.pending.result()
        assert lab.job.result()=='ready'
    go=lambda action:service.handle(e,dict(source=j,action=action,active=0,pending=1,compared=1,confirmed=True),lab,True)
    expect_error(lambda:go('accept'))
    assert go('compare')['report']['fit']==20
    assert go('accept')['active']==1
    service.flush()
    lab.pool.shutdown()
    service.pool.shutdown()
print('PASS automatic capture and training, position gate, server-side comparison and approval')

with TemporaryDirectory() as tmp:
    path=Path(tmp)
    def change(action,**extra):
        st=status(path,j)
        args=dict(active=st['active'],pending=st['pending'],confirmed=True,compared=st['pending'],
                  newer=st['newer'],last=st['last'])
        return status(path,j,action,dict(args,**extra))
    collect(path,[group(i) for i in range(1,30)],(100,99,100),signal(100))
    for i in range(30,34):
        collect(path,[group(i)],None)
        assert train(path,j)=='ready'
        st=change('reject' if i==31 else 'accept')
    assert st['history']==[3,1] and st['active']==4
    expect_error(lambda:change('rollback',target=2))
    expect_error(lambda:change('rollback',target=0))
    assert change('rollback',target=1)['active']==1
    assert change('restore',target=3)['active']==3
    assert change('restore',target=4)['active']==4
    assert change('rollback',target=1)['newer']==3
    expect_error(lambda:change('prune',confirmed=False))
    expect_error(lambda:change('prune',last=5))
    expect_error(lambda:change('prune',newer=2))
    st=change('prune')
    assert st['active']==st['last']==1 and not st['forward'] and st['total']==33
    assert status(path,m)['opened']==1 and train(path,j)=='same'
    collect(path,[group(34)],None)
    assert train(path,j)=='ready'
    st=status(path,j)
    assert st['pending']==5 and st['report']['base']==1
    assert change('prune')['pending']==0 and status(path,j)['total']==34
    print('PASS two approved predecessors, restore, confirmed pruning, isolated samples, stable IDs and baseline')

with TemporaryDirectory() as tmp:
    path=Path(tmp)
    for i in range(1,21):
        t=i*100+50
        collect(path,[group(i)],(t,99,100),signal(t))
        collect(path,[],(t+1,103,104))
    src='combined'
    for engine in ('sklearn','lightgbm','river','stats'):
        status(path,src,'save',dict(engine=engine,modeName='manual',threshold=50))
        assert status(path,src)['engine']==engine
    assert status(path,src)['parts']==dict(journal=20,market=20)
    assert train(path,src)=='ready'
    result=status(path,src)
    assert result['pending']==1 and not result['active']
    assert result['report']['management']['all']['n']==40
    assert result['report']['management']['market']['n']==20
    assert all(not status(path,k)['last'] for k in ('journal','market'))
    print('PASS pooled training, separate versions, all engine settings')
