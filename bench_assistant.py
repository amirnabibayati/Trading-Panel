"""Deterministic offline replay. Run each revision in a fresh Python process."""
import ctypes, time, statistics, sys, json, math, tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import entry_review as review

def memory(index=9):
    vals=(ctypes.c_size_t*11)()
    vals[0]=ctypes.sizeof(vals)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), vals,ctypes.sizeof(vals)):
        raise OSError('memory')
    return vals[index]/1048576  # PROCESS_MEMORY_COUNTERS_EX.PrivateUsage (x64)

class Replay:
    def __init__(self):
        self.now=int(time.time())//900*900
        self.calls=0
        self.arrays={}
        for name,seconds in review.FRAMES.items():
            setattr(self,'TIMEFRAME_'+name,seconds)
            ix=np.arange(-650,1250)
            bars=np.zeros(len(ix),dtype=[('time','i8'),('high','f8'),('low','f8'),('close','f8')])
            bars['time']=self.now+ix*seconds
            bars['close']=3000+np.sin(ix*.13)*4+np.sin(ix*.9)+np.sin(ix*.03)*8
            bars['high']=bars['close']+.4
            bars['low']=bars['close']-.4
            self.arrays[seconds]=bars
    def copy_rates_from_pos(self,symbol,frame,offset,n):
        assert offset==1
        self.calls+=1
        bars=self.arrays[frame]
        i=(self.now-bars['time'][0])//frame
        return bars[i-n:i].copy()
    def symbol_info_tick(self,symbol):
        return SimpleNamespace(time=self.now,ask=3000.2,bid=3000.)
    def order_calc_profit(self,side,symbol,lot,p,sl):
        return -abs(p-sl)*100*lot

def replay(frames,cycles,interval):
    mt=Replay()
    review.time=SimpleNamespace(time=lambda:mt.now,monotonic=time.monotonic,sleep=time.sleep)
    plan=dict(d=1,lot=.01,guard=True,cap=50,legs=[dict(s=4,t=t) for t in (5,10,15)])
    opts=review.review_options(dict(base='M1',frames=frames,newsMinutes=0))
    kw={'cache':review.FrameCache()} if hasattr(review,'FrameCache') else {}
    times=[]
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        mem=[memory()]
        rss=[memory(2)]
        begin=time.process_time()
        for i in range(cycles):
            t=time.perf_counter()
            r=review.assess(mt,'XAUUSD',plan,path,0,opts,True,**kw)
            assert r['state'] in ('aligned','check','risk')
            json.dumps(r,allow_nan=False)
            times.append((time.perf_counter()-t)*1000)
            mt.now+=interval
            if i%100==99:mem.append(memory());rss.append(memory(2))
        cpu=time.process_time()-begin
    print(len(frames),'frames',cycles,'checks',interval,'seconds',mt.calls,'history calls',
          'cpu_ms',round(cpu*1000), 'p95_ms',round(statistics.quantiles(times,n=100)[94],3),
          'max_ms',round(max(times),2),'private_MB',*[round(x,2) for x in (mem[0],max(mem),mem[-1])],
          'growth_MB_after_warmup',round(mem[-1]-mem[2],2),'working_set_MB',*[round(x,2) for x in (rss[0],max(rss),rss[-1])])
if __name__=='__main__':
    interval=int(sys.argv[1]) if len(sys.argv)>1 else 3
    for frames in (['M1','M3','M5','M15'],list(review.FRAMES)):
        replay(frames,21600//interval,interval)
