"""Synthetic journal projection benchmark. No MT5 connection."""
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from statistics import median
from time import perf_counter
from groups import grouped,journal_state,enrich

def benchmark(folder):
    db={str(i):dict(id=str(i),number=i,entry=3000,sl=2996,tp=3005,lot=.01,buy=True,time=1700000000+i,
                     end=1700000060+i,pnl=5,current=3005,plan={},notes=['']*4) for i in range(1,501)}
    engine=SimpleNamespace(storage=folder,db=db,symbol='XAUUSD',snapshot=lambda:dict(rows=list(db.values())))
    def full():return [enrich(g,engine.symbol) for g in grouped(engine.snapshot()['rows'],db,folder)]
    def cached():return journal_state(engine)['groups']
    assert full()==cached()
    for fn in (full,cached):
        times=[]
        for _ in range(7):
            start=perf_counter()
            fn()
            times.append((perf_counter()-start)*1000)
        print(fn.__name__,round(median(times),2),'ms')
    db['2']['groupNotes']=['changed','','','']
    (folder/'3-after.jpg').touch()
    assert full()==cached()
    del db['4']['end']
    assert full()==cached()
    print('PASS cache invalidation for notes, images and open groups')
if __name__=='__main__':
    with TemporaryDirectory() as tmp:benchmark(Path(tmp))
