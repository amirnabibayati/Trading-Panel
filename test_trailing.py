import ast
from pathlib import Path
from types import SimpleNamespace
import math
source=ast.parse(Path('engine.py').read_text('utf8'))
source.body=[f for f in source.body if isinstance(f,ast.FunctionDef) and f.name=='manage']
def save():pass
def edit(p,sl,tp):
    if reject:raise ValueError('rejected')
    assert d*(sl-p.sl)>=0
    p.sl,p.tp=sl,tp
exec(compile(source,'engine.py','exec'))
for d in (-1,1):
    for mode in ('Fixed','Step','R multiple'):
        for auto,trail in ((True,True),(True,False),(False,True)):
            entry=3638.56
            plan=dict(i=2,auto=auto,trail=trail,stage=0,waitTP1=True,first=3638.61+4*d,second=3638.61+8*d,method=mode,gap=3,step=1,lock=1)
            p=SimpleNamespace(price_open=entry,sl=3638.61-6*d,tp=3638.61+12*d,swap=0)
            r=dict(plan=plan,buy=d==1,entry=entry,sl=p.sl)
            def run(x):
                p.price_current=x
                p.profit=d*(x-entry)
                manage(p,r)
            reject=False
            for x in (entry,entry-3*d,entry+2*d,plan['first']-.01*d):
                run(x)
                assert p.sl==r['sl'] and plan['stage']==0
            reject=True
            try:run(plan['first'])
            except ValueError:pass
            else:raise AssertionError()
            assert plan['stage']==0
            reject=False
            for x in (plan['first'],plan['first'],entry+2*d):
                run(x)
                assert abs(p.sl-(entry+d))<1e-6
            run(entry+25*d)
            assert d*(p.sl-entry)>1
            previous=p.sl
            run(entry+24*d)
            assert previous==p.sl and bool(p.tp)!=auto
print('PASS: 18 cases, TP1 gate, broker rejection, initial lock, TP2, monotonic trail')
reject=False
for d in (-1,1):
    for i in range(4):
        for enabled in (False,True):
            for pct in (80,90,95):
                plan=dict(i=i,auto=False,trail=enabled,stage=0,waitTP1=True,first=3000+(10 if i==0 else 4)*d,second=3000+6*d,gap=3,lock=1,method='Fixed',finalLeg=True,releasePct=pct)
                p=SimpleNamespace(price_open=3000,sl=3000-d*4,tp=3000+d*10,swap=0)
                r=dict(plan=plan,buy=d==1,entry=3000,sl=p.sl)
                def tick(distance):
                    p.price_current=3000+distance*d
                    p.profit=distance
                    manage(p,r)
                tick(4)
                tick(pct/10-.01)
                assert p.tp!=0
                prior=p.sl
                tick(pct/10)
                assert (p.tp==0)==enabled and d*(p.sl-prior)>=0
                if enabled:
                    tick(13)
                    assert p.sl==3000+10*d
                    tick(11)
                    assert p.sl==3000+10*d
for d in (-1,1):
    plan=dict(i=2,auto=True,trail=False,stage=0,waitTP1=True,first=3000+4*d,second=3000+8*d,gap=3,lock=1,method='Fixed',finalLeg=True,releasePct=90)
    p=SimpleNamespace(price_open=3000,sl=3000-4*d,tp=3000+12*d,swap=0)
    r=dict(plan=plan,buy=d==1,entry=3000,sl=p.sl)
    tick(4);tick(8);assert p.tp!=0
    reject=True
    try:tick(10.8)
    except ValueError:pass
    assert p.tp!=0 and plan['stage']==1
    reject=False
    tick(10.8);assert p.tp==0 and plan['stage']==2
print('PASS: 48 threshold cases + 2 automatic/retry cases')
