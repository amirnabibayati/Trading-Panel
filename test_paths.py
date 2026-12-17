from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from learning import collect,status,store
from memory_service import Memories
from price_paths import read_path

def group(n,end=None):
    return dict(number=n,time=100,startMs=100200,end=end,endMs=end*1000+200 if end else None,
                session='test',members=[{},{}],buy=True,symbol='XAUUSD',lot=.02,pnl=2)
def signal():
    return dict(state='aligned',d=1,base='M5',candle=100,symbol='XAUUSD',brokerTime=100,
                legs=[dict(s=2,t=1),dict(s=2,t=3)],lot=.01)
with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    j,m='journal','market'
    def configure(source,n):
        return status(folder,source,'save',dict(modeName='manual',threshold=50,postMinutes=n))
    def times(source,key,post=False):
        with store(folder,source) as (db,_):return [r[0] for r in read_path(db,key,post)]
    assert status(folder,j)['postMinutes']==15
    for v in [-1,1441,2.1,True]:
        try:configure(j,v)
        except ValueError:pass
        else:raise AssertionError(v)
    configure(j,1)
    configure(m,2)
    assert status(folder,j)['postMinutes']==1 and status(folder,m)['postMinutes']==2
    collect(folder,[group(1),group(2)],(100,99,100),signal(),points=[(100000,98,99),(100200,99,100)])
    collect(folder,[group(1,101)],(101,101,102),points=[(101200,101,102),(101400,101,102)])
    configure(j,0)
    collect(folder,[group(2,102)],(102,103,104),points=[(102200,103,104)])
    key='XAUUSD:M5:100:1'
    assert times(m,key,True)==[]
    for ms in [103000,103000,161200,161201,222200,222201]:
        collect(folder,[],(ms//1000,101,102),points=[(ms,101,102)])
    assert times(j,1,True)==[101400,102200,103000,161200]
    assert times(j,2,True)==[]
    assert times(j,2)==[100200,101200,101400,102200]
    assert times(m,key,True)==[103000,161200,161201,222200]
    with store(folder,j) as (db,_):
        assert db.execute('SELECT COUNT(*) FROM quotes').fetchone()[0]==6
    assert status(folder,j,args={'_clock':103000})['following']==1
    assert status(folder,m,args={'_clock':222201})['following']==0
    assert status(folder,m)['total']==1
    print('PASS independent duration, overlap, final leg, millisecond boundaries, deduplication and post-only disable')
    service=Memories()
    collect(folder,[group(3)],(300,101,102))
    start=perf_counter()
    for i in range(10000):service.quote(folder,301000+i,100,101)
    elapsed=perf_counter()-start
    assert len(service.quotes[folder])==256
    service.drain()
    assert times(j,3)[-1]==310999
    print('PASS bounded queue and drain, microseconds per enqueue',round(elapsed*100,3))
    start=perf_counter()
    for i in range(40):
        points=[(320000+1200*i+200*k,100,101) for k in range(6)]
        collect(folder,[],(points[-1][0]//1000,100,101),points=points)
    print('Mean background ms per 6-quote batch',round((perf_counter()-start)*25,2))
