from entry_review import Reviewer,assess
from types import SimpleNamespace as NS
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
import time

def bars(symbol,frame,offset,n):
    assert offset==1
    return [dict(high=2901+i,low=2899+i,close=2900+i,time=int(time.time())-frame*60) for i in range(n)]
m=NS(TIMEFRAME_M1=1,TIMEFRAME_M3=3,TIMEFRAME_M30=30,TIMEFRAME_M5=5,TIMEFRAME_M15=15,TIMEFRAME_H1=60,TIMEFRAME_H4=240,
     copy_rates_from_pos=bars,symbol_info_tick=lambda s:NS(ask=3020.1,bid=3020,time=int(time.time())),
     order_calc_profit=lambda side,s,lot,p,sl:-abs(sl-p)*lot*100)
plan=dict(op="reviewStart",d=1,lot=.01,guard=True,cap=50,legs=[dict(s=4,t=t) for t in (5,10,15)])
engine=NS(bound='demo',symbol='XAUUSD',live=lambda:{},risk=lambda p:0,m=m)
def poll(b):
    for _ in range(200):
        if not b.busy():return b.handle(engine,dict(op='reviewPoll'),{})
        time.sleep(.01)
    raise AssertionError('timeout')
with TemporaryDirectory() as tmp,patch('entry_review.news',return_value=[]),patch('entry_review.run_model',return_value='OK') as model:
    folder=Path(tmp)
    b=Reviewer(folder)
    b.settings(dict(op='reviewSave',enabled=True,maxCalls=1))
    b.handle(engine,plan,{})
    result=poll(b)['result']
    assert result['risk']==12 and result['state']=='aligned' and result['frames']['M5']['atr']==2
    assert assess(m,'XAUUSD',dict(plan,d=-1),folder,0)['state']=='risk'
    assert 'cap' in assess(m,'XAUUSD',plan,folder,40)['flags']
    assert not model.called
    req=dict(op='reviewExplain',id=result['id'])
    b.handle(engine,req,{})
    assert poll(b)['result']['explanation']=='OK'
    assert b.handle(engine,req,{})['used']==1 and model.call_count==1
    b=Reviewer(folder)
    b.handle(engine,plan,{})
    req['id']=poll(b)['result']['id']
    assert b.handle(engine,req,{})['error']=='limit'
    b.result['stamp']-=61
    assert b.handle(engine,req,{})['error']=='expired'
    assert not hasattr(m,'order_send')
print('PASS read-only buy/sell, risk, expiry, AI cache and daily limit')

with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    b=Reviewer(folder)
    opts=dict(op='reviewSave',provider='off',enabled=True,maxCalls=3,detail='short',frames=['M5','H1'],checkATR=False,validity=120,newsMinutes=0,useBrief=False)
    b.settings(opts)
    b=Reviewer(folder)
    b.handle(engine,plan,{})
    r=poll(b)['result']
    assert list(r['frames'])==['M5','H1'] and r['detail']=='short' and r['validity']==120
    assert b.handle(engine,dict(op='reviewExplain',id=r['id']),{})['error']=='disabled'
    for k,v in [('frames',[]),('validity',-1),('detail','invalid'),('newsMinutes',-1)]:
        try:b.settings(dict(opts,**{k:v}))
        except ValueError:pass
        else:raise AssertionError(k)
print('PASS saved review options, local-only and input checks')

from entry_review import alignment,FRAMES,review_options
frames={k:dict(direction=1 if v<=300 else -1) for k,v in FRAMES.items()}
assert alignment(frames,'M5',1)=='opposed'
frames['M15']['direction']=1
assert alignment(frames,'M5',1)=='mixed'
with TemporaryDirectory() as tmp:
    for base in ('M1','M3','M5'):
        opts=dict(frames=list(FRAMES),base=base,fast=9,slow=21,atrPeriod=7,rsiPeriod=10,lookback=12,atrFactor=3,minRR=2,maxSpread=.05,newsMinutes=0)
        r=assess(m,'XAUUSD',plan,Path(tmp),0,opts)
        assert len(r['frames'])==7 and r['base']==base
        assert set(r['flags'])=={'wide','reward','tight'}
    for k,v in [('slow',9),('atrPeriod',0),('maxSpread',-1),('base','H4')]:
        try:review_options(dict(opts,**{k:v}))
        except ValueError:pass
        else:raise AssertionError(k)
print('PASS all seven frames, group conflicts, thresholds and three base options')

from entry_review import Indicator
with TemporaryDirectory() as tmp,patch('entry_review.assess') as evaluate,patch('local_ai.confirm_direction',return_value=1) as local:
    engine_r=Indicator()
    cfg=review_options({})
    args=(m,'XAUUSD',plan,Path(tmp),0,cfg,0)
    evaluate.return_value=dict(base='M5',state='aligned',d=1,candle=123,stamp=time.time(),price=3000,frames={'M5':dict(atr=2)})
    assert engine_r.evaluate(*args)['direction']==1
    assert engine_r.evaluate(*args)['direction']==1 and local.call_count==0
    evaluate.return_value['d']=-1
    assert engine_r.evaluate(*args)['direction']==-1
    evaluate.return_value['candle']=124
    local.return_value=-1
    assert engine_r.evaluate(*args)['direction']==-1
    evaluate.return_value['stamp']-=25
    assert engine_r.evaluate(*args)['direction']==0
    assert engine_r.poll(None,None,None,{'enabled':False})['direction']==0
    assert engine_r.poll(None,None,None,{'enabled':True,'signal':'off'})['direction']==0
print('PASS green, red, neutral, stale, disabled and no automatic model calls')
