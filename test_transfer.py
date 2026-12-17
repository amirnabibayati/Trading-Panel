from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from learning import status,collect,score
from model_package import export_file,import_file,pack
from memory_service import Memories
from types import SimpleNamespace as NS
from lab import worker
from ml_models import ENGINES
from shadow_server import save_candidate

def fail(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('missing validation')

def signal(i):
    return dict(id=str(i),symbol='XAUUSD',state='aligned',d=1 if i%2 else -1,brokerTime=i*300,
                base='M5',candle=i*300,lot=.01,legs=[dict(s=2,t=2)],spread=.2,
                frames={'M5':dict(rsi=20+i%68,atr=i%9+.5,direction=1 if i%2 else -1)})
if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        local=folder/'local'
        local.mkdir()
        m='market'
        for i in range(1,81):
            t=i*300
            collect(folder,[],(t,3000,3000.2),signal(i))
            collect(folder,[],(t+1,3003,3003.2))
        assert status(folder,m)['total']==80
        service=Memories()
        lab=NS(busy=lambda:False)
        e=NS(storage=local)
        prev=0
        for engine in ENGINES:
            status(folder,m,'save',dict(modeName='manual',threshold=50,engine=engine))
            state=worker(dict(folder=str(folder),source=m,automatic=False))
            assert state=='ready',(state,engine)
            path=save_candidate(folder)
            text=path.read_text('ascii')
            assert 'ticket' not in text and 'brokerTime' not in text and 'login' not in text
            fail(lambda:import_file(local,'journal',text,0))
            fail(lambda:import_file(local,m,text.replace('XAUUSD','EURUSD'),prev))
            doc=json.loads(text)['data']
            doc['weights']={'engine':'lightgbm','trees':[[500,0,1,1]]}
            fail(lambda:import_file(local,m,pack(doc),prev))
            def action(a,**kw):
                return service.handle(e,dict(source=m,action=a,active=prev,**kw),lab,True)
            s=action('import',package=text)
            assert s['pending'] and s['active']==prev and s['total']==0
            assert s['report']['engine']==engine and s['report']['imported']
            fail(lambda:action('import',package=text))
            v=s['pending']
            args=dict(pending=v,confirmed=True,compared=v)
            fail(lambda:action('accept',**args))
            action('compare')
            action('accept',**args)
            assert export_file(local,m,v)==text
            prev=v
            assert score(local,signal(1))[m]['engine']==engine
            assert 'sklearn' not in sys.modules and 'lightgbm' not in sys.modules and 'river' not in sys.modules
            print('PASS',engine,'worker, transfer, validation, approval, inference')
        assert status(local,m)['history']==[3,2]
        service.pool.shutdown()
