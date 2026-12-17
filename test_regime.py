"""Synthetic data only. No account connection, orders, or external services."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
from tempfile import TemporaryDirectory
import time, json
from bench_assistant import Replay
from entry_review import assess, review_options, FrameCache, Indicator, trend, FRAMES
from market_regime import combine, PROFILES, FACTORS
from learning import collect, store
from lab import profile
from threading import Event

def expect_error(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('unsafe input accepted')

def run():
    assert profile(dict(profile='fast'))['signal']==3
    assert profile(dict(profile='balanced'))['signal']==3
    assert profile(dict(profile='custom',quote=300,signal=7))['signal']==7
    assert all(sum(w)==100 for w in list(PROFILES.values())[:4])
    plan=dict(d=1,guard=True,lot=.01,cap=40,legs=[dict(s=4,t=7)],limit=None)
    m=Replay()
    cache=FrameCache()
    cfg=review_options(dict(newsMinutes=0,base='M1',frames=list(FRAMES)))
    expect_error(lambda:review_options(dict(threshold=0)))
    expect_error(lambda:review_options(dict(frameWeights={'M5':0})))
    for d in (1,0,-1):
        bars=[dict(close=3000+d*i,high=3001+d*i,low=2999+d*i) for i in range(120)]
        frame=trend(bars,cfg)
        assert combine({'M1':frame},'M1',40)['direction']==d
        assert 'market' not in trend(bars,dict(cfg,adaptive=False))
        assert set(frame['market']['points'])==set(FACTORS)
        disabled=dict(cfg,profiles={k:[0]*7 for k in cfg['profiles']})
        assert trend(bars,disabled)['market']['score']==0
    with TemporaryDirectory() as tmp,patch('entry_review.time.time',side_effect=lambda:m.now):
        folder=Path(tmp)
        def read(scope='a',risk=0,opt=cfg):
            return assess(m,'XAUUSD',plan,folder,risk,opt,True,cache,scope)
        first=read()
        assert m.calls==7
        m.now+=3
        assert 'cap' in read(risk=41)['flags'] and m.calls==7
        m.now+=57
        second=read()
        assert m.calls==8 and second['candle']==first['candle']+60
        assert read('b')['frames']==second['frames'] and m.calls==15
        read('b',opt=dict(cfg,fast=13))
        assert m.calls==22 and len(cache.entries)==7
        with patch.object(m,'symbol_info_tick',return_value=NS(time=m.now-90,ask=3001,bid=3000)):
            expect_error(lambda:read('b'))
        with patch.object(m,'copy_rates_from_pos',return_value=None):
            expect_error(lambda:read('c'))
        with patch('entry_review.news',return_value=['High impact']):
            assert 'event' in read(opt=dict(cfg,newsMinutes=30))['flags']
        rejected=read(risk=41)
        assert rejected['state']=='risk'
        for _ in range(2):
            collect(folder,[],(m.now,3000,3000.2),signal=rejected)
        with store(folder,'market') as (db,_):
            assert db.execute('SELECT count(*) FROM regime_log').fetchone()==(1,)
            assert db.execute('SELECT count(*) FROM samples').fetchone()==(0,)
        e=NS(m=m,live=lambda:{},risk=lambda p:0,bound='demo',symbol='XAUUSD')
        indicator=Indicator()
        with patch('entry_review.time.monotonic',return_value=10) as clock:
            assert indicator.poll(e,plan,folder,dict(cfg,enabled=True))['busy']
            indicator.job.result(timeout=3)
            assert indicator.poll(e,plan,folder,dict(cfg,enabled=True))['waitMs']==3000
            clock.return_value=13
            assert indicator.poll(e,plan,folder,dict(cfg,enabled=True))['busy']
        indicator.pool.shutdown()
        # A stalled feed must not make the caller wait or queue duplicate work.
        release=Event()
        entered=Event()
        def stalled(*args):
            entered.set()
            release.wait(5)
            return dict(direction=0)
        slow=Indicator()
        with patch.object(slow,'evaluate',side_effect=stalled) as work:
            enabled=dict(cfg,enabled=True)
            assert slow.poll(e,plan,folder,enabled)['busy']
            assert entered.wait(1)
            try:
                begin=time.perf_counter()
                for _ in range(500):
                    assert slow.poll(e,plan,folder,enabled)['busy']
                elapsed=(time.perf_counter()-begin)*1000
                assert elapsed<1000 and work.call_count==1
                print('500 calls with stalled worker (ms)',round(elapsed,2))
            finally:
                release.set()
                slow.pool.shutdown()
    print('PASS regimes, timings, cache scope, rejection log isolation, stale quotes, news and risk veto')
if __name__=='__main__':run()
