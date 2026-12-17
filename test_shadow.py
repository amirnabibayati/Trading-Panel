"""Offline observer smoke test with no terminal or order methods."""
import json,time,tempfile
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from concurrent.futures import Future
import shadow_server as server
from learning import store

class Inline:
    def __init__(self,**kw): pass
    def submit(self,fn,*args):
        f=Future()
        f.set_result(fn(*args))
        return f

def test_observer():
    cfg=json.loads((server.ROOT/'shadow.example.json').read_text('utf-8-sig'))
    cfg['analysis']['newsMinutes']=0
    start=int(time.time())
    quotes=iter(SimpleNamespace(time=start+i,time_msc=(start+i)*1000,bid=b,ask=b+.2)
                for i,b in enumerate([2500,2500,2506,2511,2516]))
    mt=SimpleNamespace(account_info=lambda:SimpleNamespace(currency='USD',login=1,server='test'),
        symbol_info=lambda s:SimpleNamespace(visible=True,trade_contract_size=100),
        symbol_info_tick=lambda s:next(quotes))
    signal=dict(stamp=time.time(),state='aligned',flags=[],brokerTime=start,
                symbol=cfg['symbol'],base='M5',candle=start,d=1)
    with tempfile.TemporaryDirectory() as tmp, patch.object(server,'ThreadPoolExecutor',Inline), patch.object(server,'assess',return_value=signal), patch.object(server.time,'sleep'):
        folder=Path(tmp)
        try:server.observe(mt,cfg['symbol'],cfg,folder)
        except StopIteration:pass
        with store(folder,'market') as (db,_):
            assert db.execute('SELECT finish,pnl FROM samples').fetchall()==[(start+4,30)]
        print('Shadow group passed')

if __name__=='__main__':test_observer()
