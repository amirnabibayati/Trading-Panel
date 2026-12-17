"""Observed five-minute price changes. No orders or forecasts."""
from concurrent.futures import ThreadPoolExecutor
from math import isfinite
import time

def measure(bars,times,now):
    if bars is None:return {}
    index={int(b['time']):b for b in bars}
    result={}
    for t in times:
        if t+300>now or not all(t+i*60 in index for i in range(5)):continue
        start=float(index[t]['open'])
        end=float(index[t+240]['close'])
        if all(isfinite(x) and x>0 for x in (start,end)):
            result[str(t)]=round(end-start,5)
    return result

class NewsMoves:
    def __init__(self):
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.job=self.key=None
    def get(self,engine,times):
        now=int(time.time())
        stamps=sorted({t for t in times[:100] if type(t)==int and now-86400<=t<=now-300 and t%60==0})
        if not stamps:return {}
        key=(engine.bound,engine.symbol,tuple(stamps))
        if self.job and not self.job.done():return None
        if key==self.key and time.monotonic()-self.started<50:
            try:return self.job.result()
            except Exception:return {}
        self.key=key
        self.started=time.monotonic()
        m=engine.m
        def fetch():
            bars=m.copy_rates_range(key[1],m.TIMEFRAME_M1,stamps[0],stamps[-1]+240)
            return measure(bars,stamps,now) if engine.identity()==key[0] else {}
        self.job=self.pool.submit(fetch)
        return None
