"""Windows MT5 quote observer. No order API, EA, GUI, account credentials or activation."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse,json,time,os
from learning import collect,status,due
from news_ai import calendar,now
from entry_review import assess,review_options,FrameCache
from lab import worker
from model_package import export_file
from ml_models import ENGINES

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'shadow-data'

def save_candidate(folder):
    c=status(folder,'market')
    v=c['pending']
    if not v:return
    text=export_file(folder,'market',v)
    out=folder/'exports'
    out.mkdir(exist_ok=True)
    file=out/('XAUUSD-market-v'+str(v)+'.abmodel')
    if file.exists() and file.read_text('ascii')!=text:raise ValueError('Export name conflict')
    tmp=file.with_suffix('.abmodel.tmp')
    tmp.write_text(text,'ascii')
    tmp.replace(file)
    # Archive only after successful export. This server never activates a model.
    status(folder,'market','reject',dict(active=c['active'],pending=v,confirmed=True))
    print('Exported',file,flush=True)
    return file

def train_once(folder):
    if save_candidate(folder):return
    state=worker(dict(folder=str(folder),source='market',automatic=False))
    print('Training:',state,flush=True)
    if state=='ready':return save_candidate(folder)

def observe(mt,symbol,config,folder):
    opts=review_options(config['analysis'])
    plan=config['plan']
    start=mt.account_info()
    if not start or start.currency!='USD':raise ValueError('Requires connected USD MT5 terminal')
    info=mt.symbol_info(symbol)
    if not symbol.startswith('XAUUSD') or not info or not info.visible or info.trade_contract_size!=100:
        raise ValueError('Select the configured XAUUSD symbol in Market Watch (100 oz)')
    identity=(start.login,start.server)
    from hashlib import sha256
    fingerprint=sha256(json.dumps([identity,symbol,plan,opts],sort_keys=True).encode()).hexdigest()
    marker=folder/'feed.sha256'
    if marker.exists() and marker.read_text()!=fingerprint:raise ValueError('Use a separate data folder for another feed or plan')
    marker.write_text(fingerprint)
    check=review=refresh=0
    last=0
    pool=ThreadPoolExecutor(max_workers=1)
    analysis=ThreadPoolExecutor(max_workers=1)
    training=signal=cache=None
    frames=FrameCache()
    warning=''
    while True:
        t=time.monotonic()
        if training and training.done():
            try:training.result()
            except Exception as exc:print('Training/export error:',type(exc).__name__,flush=True)
            training=None
        request=folder/'train.request'
        if training is None and request.exists():
            request.unlink()
            training=pool.submit(train_once,folder)
        if opts['newsMinutes'] and t>=refresh and (not cache or cache.done()):
            cache=analysis.submit(calendar,folder)
            refresh=t+3600
        a=mt.account_info()
        if a and (a.login,a.server)!=identity:raise ValueError('Terminal account changed')
        tick=mt.symbol_info_tick(symbol) if a else None
        if tick and tick.time_msc>last and tick.ask>=tick.bid>0:
            last=tick.time_msc
            result=None
            if signal and signal.done():
                try:
                    result=signal.result()
                    warning=','.join(result['flags']) if result else 'no alignment'
                except Exception as exc:warning=str(exc)
                signal=None
            if result and time.time()-result['stamp']<=15:
                result=dict(result,legs=plan['legs'],lot=plan['lot'])
            else:result=None
            collect(folder,[],(tick.time,tick.bid,tick.ask),result,points=[(tick.time_msc,tick.bid,tick.ask)])
            if not signal and t>=review:
                signal=analysis.submit(assess,mt,symbol,plan,folder,0,opts,True,frames)
                review=t+3
        if t>=check and not training:
            c=status(folder,'market')
            print('Shadow | closed',c['total'],'open',c['opened'],'status',warning if tick else 'no quote',flush=True)
            if c['pending'] or due(c,c['total'],now()):
                training=pool.submit(train_once,folder)
            check=t+60
        time.sleep(1)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=ROOT/'shadow.local.json')
    parser.add_argument('--data',type=Path,default=DATA)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--train-only',action='store_true')
    modes.add_argument('--request-train',action='store_true')
    args=parser.parse_args()
    cfg=json.loads(args.config.read_text('utf-8-sig'))
    if cfg['engine'] not in ENGINES:raise ValueError('Invalid engine')
    folder=args.data.resolve()
    if folder==ROOT or ROOT/'journals' in (folder,*folder.parents) or (folder/'journal.sqlite').exists() or (folder/'state.json').exists():raise ValueError('Separate server storage required')
    folder.mkdir(parents=True,exist_ok=True)
    if args.request_train:
        if not (folder/'feed.sha256').exists():raise RuntimeError('Start the observer first')
        (folder/'train.request').touch()
        print('Training queued for the observer')
        return
    if os.name!='nt':raise RuntimeError('Windows required')
    import msvcrt
    with (folder/'server.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        status(folder,'market','save',dict(modeName=cfg['schedule'],threshold=cfg['threshold'],
                                          postMinutes=cfg['postMinutes'],engine=cfg['engine']))
        if args.train_only:
            train_once(folder)
            return
        import MetaTrader5 as mt
        if not mt.initialize(cfg['terminal'],timeout=6000):raise RuntimeError('MT5 connection failed')
        try:observe(mt,cfg['symbol'],cfg,folder)
        finally:mt.shutdown()
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:print('Shadow observation stopped')
