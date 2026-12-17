"""Two account-scoped stores. No terminal access, orders or LLM calls."""
from contextlib import contextmanager, closing
from datetime import datetime,timezone
import json,sqlite3,time
from news_ai import session,now
from research import stats
import price_paths as paths
import ml_models,model_package

MEMORIES=('journal','market')
SOURCES=(*MEMORIES,'combined')
MODES=('off','manual','daily','weekly','count')

@contextmanager
def store(folder,source):
    if source not in SOURCES:raise ValueError('source')
    with closing(sqlite3.connect(folder/(source+'.sqlite'),timeout=.4)) as db:
        with db:
            db.execute('CREATE TABLE IF NOT EXISTS samples(id TEXT PRIMARY KEY,start INTEGER,finish INTEGER,pnl REAL,data TEXT)')
            db.execute('CREATE INDEX IF NOT EXISTS completed ON samples(finish)')
            db.execute('CREATE TABLE IF NOT EXISTS versions(id INTEGER PRIMARY KEY, created INTEGER, model TEXT, report TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS validation(id INTEGER PRIMARY KEY,rows_json TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY,data TEXT)')
            paths.setup(db)
            row=db.execute('SELECT data FROM config WHERE id=1').fetchone()
            cfg=json.loads(row[0]) if row else dict(mode='manual',count=50,active=0,pending=0,previous=None,seen=0)
            before=cfg.copy()
            yield db,cfg
            if cfg!=before:db.execute('REPLACE INTO config VALUES(1,?)',(json.dumps(cfg),))

def put(db,key,start,end,pnl,data):
    db.execute('REPLACE INTO samples VALUES(?,?,?,?,?)',(key,start,end,pnl,json.dumps(data,ensure_ascii=False)))

def collect(folder,groups,tick,signal=None,context=None,points=None):
    if points is None:points=[(tick[0]*1000,*tick[1:])] if tick else []
    if groups or points:
        with store(folder,'journal') as (db,cfg):
            for g in groups:
                key=str(g['number'])
                old=db.execute('SELECT data FROM samples WHERE id=?',(key,)).fetchone()
                data=json.loads(old[0]) if old else {}
                if not old and context and context['symbol']==g['symbol'] and 0<=g['time']-context['brokerTime']<=30:
                    data['context']=context
                if not old and not g.get('end') and tick:
                    data['firstQuote']=dict(at=tick[0],bid=tick[1],ask=tick[2],spread=round(tick[2]-tick[1],5))
                data.update(side=1 if g['buy'] else -1,legs=g['members'],events=g.get('events',[]),
                            session=g['session'],symbol=g['symbol'],lot=g['lot'])
                if not g.get('end'):
                    for k,fn in [('high',max),('low',min)]:
                        data[k]=fn(data.get(k,g['pnl']),g['pnl'])
                    paths.begin(db,key,g.get('startMs') or g['time']*1000)
                else:
                    end=g.get('endMs') or g['end']*1000
                    if points and points[0][0]<=end+cfg.get('postMinutes',paths.DEFAULT_MINUTES)*60000:
                        paths.begin(db,key,g.get('startMs') or g['time']*1000)
                    paths.finish(db,key,end,cfg)
                put(db,key,g['time'],g.get('end'),g['pnl'],data)
            paths.append(db,points)
    if not tick:
        if points:
            with store(folder,'market') as (db,_):paths.append(db,points)
        return
    t,bid,ask=tick
    current_ms=points[-1][0] if points else t*1000
    with store(folder,'market') as (db,cfg):
        for key,start,raw in db.execute('SELECT id,start,data FROM samples WHERE finish IS NULL').fetchall():
            a=json.loads(raw)
            if t<=a['last']:continue
            paths.begin(db,key,max(start*1000,current_ms))
            if t-a['last']>30 or t-start>86400:
                paths.finish(db,key,a['last']*1000,cfg,invalid=True)
                db.execute('UPDATE samples SET finish=?,pnl=NULL WHERE id=?',(t,key))
                continue
            a['last']=t
            move=(bid-a['price']) if a['side']==1 else (a['price']-ask)
            a['high']=max(a['high'],move)
            a['low']=min(a['low'],move)
            for leg in a['legs']:
                if 'exit' not in leg and (move<=-leg['s'] or move>=leg['t']):
                    leg['exit']=min(move,leg['t'])
                    leg['at']=t
            done=all('exit' in leg for leg in a['legs'])
            pnl=round(sum(leg['exit'] for leg in a['legs'])*100*a['lot'],2) if done else None
            if done:paths.finish(db,key,current_ms,cfg)
            put(db,key,start,t if done else None,pnl,a)
        # Research only: one snapshot per bar, verdict, and side. No rejected
        # observation can become a simulated trade or enter the training labels.
        if signal and signal.get('market'):
            m=signal['market']
            side=m['direction']
            verdict=signal['state']
            key=(signal['symbol'],signal['base'],signal['candle'],side,verdict)
            db.execute('''CREATE TABLE IF NOT EXISTS regime_log (
                symbol TEXT,base TEXT,candle INTEGER,side INTEGER,verdict TEXT,
                data TEXT,PRIMARY KEY(symbol,base,candle,side,verdict))''')
            if not db.execute('SELECT 1 FROM regime_log WHERE symbol=? AND base=? AND candle=? AND side=? AND verdict=?',key).fetchone():
                info=dict(at=signal['brokerTime'],market=m,flags=signal['flags'],spread=signal['spread'],
                          factors=signal['frames'][signal['base']]['market'],
                          scores={k:v['market']['score'] for k,v in signal['frames'].items()})
                db.execute('INSERT INTO regime_log VALUES(?,?,?,?,?,?)',(*key,json.dumps(info,separators=(',',':'))))
        if signal and signal['state']=='aligned' and 0<=t-signal['brokerTime']<=5:
            key=':'.join(str(signal[k]) for k in ('symbol','base','candle','d'))
            if not db.execute('SELECT 1 FROM samples WHERE id=?',(key,)).fetchone():
                data=dict(context=signal,side=signal['d'],last=t,price=ask if signal['d']==1 else bid,
                          high=0,low=0,lot=float(signal['lot']),
                          legs=[dict(s=float(l['s']),t=float(l['t'])) for l in signal['legs']])
                paths.begin(db,key,current_ms)
                put(db,key,t,None,None,data)
        paths.append(db,points)

def model(db,v):
    if not v:return {}
    return json.loads(db.execute('SELECT model FROM versions WHERE id=?',(v,)).fetchone()[0])

def features(start,data):
    side=str(data['side'])
    keys=[side,side+':'+str(datetime.fromtimestamp(start,timezone.utc).hour//6)]
    ctx=data.get('context')
    if ctx:
        f=ctx['frames'][ctx['base']]
        keys.append(side+':'+ctx['base']+':'+str(f['direction'])+':'+str(int(f['rsi']//20)))
    return keys

def estimate(weights,keys,x=None):
    if 'engine' in weights:return round(ml_models.predict(weights,x),3)
    value=None
    for k in keys:
        total,n=weights.get(k,(0,0))
        if n>=5:value=round((total+10*(value or 0))/(n+10),3)
    return value

def score(folder,ctx):
    result={}
    for source in SOURCES:
        with store(folder,source) as (db,c):
            if c['active']:
                data=dict(side=ctx['d'],context=ctx)
                w=model(db,c['active'])
                result[source]=dict(version=c['active'],engine=w.get('engine','stats'),
                                    usd=estimate(w,features(ctx['brokerTime'],data),ml_models.inputs(ctx['brokerTime'],data)))
    return result

def metrics(rows,weights):
    selected=[]
    for r in rows:
        value=estimate(weights,r['keys'],r.get('x'))
        if value is None or value>0:selected.append(r)
    s=stats(selected)
    loss=-sum(r['pnl'] for r in selected if r['pnl']<0)
    s['pf']=round(sum(max(r['pnl'],0) for r in selected)/loss,2) if loss else None
    return s

def period(mode,stamp):
    day,week,active,_=session(stamp)
    return (mode+':'+str(week if mode=='weekly' else day)) if active else None

def due(c,total,stamp):
    mode=c['mode']
    if c['pending'] or total<30 or total<=c['seen']:return False
    if mode=='count':return total-c['seen']>=c['count']
    if mode not in ('weekly','daily'):return False
    key=period(mode,stamp)
    return bool(key and key!=c.get('period'))

def pool(db,folder,source):
    if source!='combined':
        return 'samples'
    for name in MEMORIES:
        with store(folder,name):pass
        db.execute(f'ATTACH DATABASE ? AS {name}',(str(folder/(name+'.sqlite')),))
    db.execute("""CREATE TEMP VIEW pooled AS
        SELECT *, 'journal' AS origin FROM journal.samples UNION ALL
        SELECT *, 'market' AS origin FROM market.samples""")
    return 'pooled'

def train(folder,source,automatic=False):
    with store(folder,source) as (db,c):
        if c['pending']:return 'pending'
        table=pool(db,folder,source)
        total=count(db,table)
        stamp=now()
        if automatic and not due(c,total,stamp):return 'skip'
        if c['mode']=='off':return 'off'
        if total<30:return 'short'
        engine=c.get('engine','stats')
        if total<=c['seen'] and engine==c.get('trained','stats'):return 'same'
        rows=[dict(start=t,end=end,pnl=pnl,keys=features(t,(data:=json.loads(raw))),x=ml_models.inputs(t,data))
              for t,end,pnl,raw in db.execute(f"SELECT start,finish,pnl,data FROM {table} WHERE finish IS NOT NULL AND pnl IS NOT NULL ORDER BY start,id")]
        # Reserve recent entries, exclude training outcomes overlapping the cutoff.
        test=rows[-max(10,len(rows)//5):]
        cutoff=test[0]['start']
        fit=[r for r in rows if r['end']<cutoff]
        if len(fit)<20:return 'short'
        try:weights=ml_models.fit(engine,fit)
        except (ImportError,OSError):return 'dependency'
        from management import summarize
        origin='origin' if source=='combined' else "'"+source+"'"
        outcomes=db.execute(f'SELECT data,pnl,{origin} FROM {table} WHERE finish IS NOT NULL AND pnl IS NOT NULL')
        summary=summarize(((dict(json.loads(raw),_origin=name),pnl) for raw,pnl,name in outcomes),source)
        report=dict(engine=engine,management=summary,base=c['active'],fit=len(fit),test=len(test),cutoff=cutoff,
                    old=metrics(test,model(db,c['active'])),new=metrics(test,weights))
        validation=[[r['keys'],r['x'],r['pnl']] for r in sorted(test[-500:],key=lambda r:r['end'])]
        model_package.save_version(db,c,weights,report,validation)
        c.update(trained=engine,seen=total,period=period(c['mode'],stamp))
        return 'ready'

def count(db,table='samples'):
    return db.execute(f'SELECT COUNT(*) FROM {table} WHERE finish IS NOT NULL AND pnl IS NOT NULL').fetchone()[0]

def ancestors(db,active):
    # Follow the approved baseline of each comparison, skipping rejected runs.
    ids=[]
    while active and len(ids)<2:
        row=db.execute('SELECT report FROM versions WHERE id=?',(active,)).fetchone()
        if not row:break
        parent=json.loads(row[0])['base']
        if not 0<=parent<active:break
        ids.append(parent)
        active=parent
    return ids

def status(folder,source,action='status',args=None):
    with store(folder,source) as (db,c):
        if action=='save':
            if args['modeName'] not in MODES or type(args['threshold'])!=int or not 1<=args['threshold']<=10000:raise ValueError('schedule')
            minutes=args.get('postMinutes',c.get('postMinutes',paths.DEFAULT_MINUTES))
            if type(minutes)!=int or not 0<=minutes<=1440:raise ValueError('0–1440 min')
            engine=args.get('engine',c.get('engine','stats'))
            if engine not in ml_models.ENGINES:raise ValueError('engine')
            c.update(engine=engine,mode=args['modeName'],count=args['threshold'],postMinutes=minutes)
        elif action in ('accept','reject','rollback','restore','prune'):
            v=c['pending']
            if args.get('active')!=c['active'] or args.get('pending')!=v or args.get('confirmed') is not True:
                raise ValueError('Refresh comparison')
            if action=='prune':
                n,last=db.execute('SELECT COUNT(*),MAX(id) FROM versions WHERE id>?',(c['active'],)).fetchone()
                if not n or args.get('last')!=last or args.get('newer')!=n:
                    raise ValueError('Refresh versions')
                db.execute('DELETE FROM validation WHERE id>?',(c['active'],))
                db.execute('DELETE FROM versions WHERE id>?',(c['active'],))
                # Retain the sample watermark so a schedule cannot immediately recreate the deleted run.
                c.update(serial=max(c.get('serial',0),last),pending=0,forward=[])
            elif action in ('rollback','restore'):
                history=ancestors(db,c['active'])
                forward=c.get('forward',[])
                target=args.get('target',args.get('previous'))
                if v or type(target)!=int:raise ValueError('No rollback')
                if action=='rollback':
                    if target not in history:raise ValueError('No rollback')
                    path=[c['active']]+history[:history.index(target)]
                    c['forward']=list(reversed(path))+forward
                else:
                    if not forward or target!=forward[0]:raise ValueError('No restore')
                    c['forward']=forward[1:]
                c.update(active=target)
                c['previous']=next(iter(ancestors(db,target)),None)
            else:
                if not v:raise ValueError('No candidate')
                if action=='accept':
                    if args.get('compared')!=v:raise ValueError('Compare first')
                    c.update(previous=c['active'],active=v,forward=[])
                c['pending']=0
        elif action!='status':raise ValueError('action')
        last=db.execute('SELECT id,created,report FROM versions ORDER BY id DESC LIMIT 1').fetchone()
        table=pool(db,folder,source)
        total=count(db,table)
        history=ancestors(db,c['active'])
        newer=db.execute('SELECT COUNT(*) FROM versions WHERE id>?',(c['active'],)).fetchone()[0]
        settings=dict(c)
        settings.setdefault('engine','stats')
        settings.setdefault('postMinutes',paths.DEFAULT_MINUTES)
        parts={name:db.execute(f'SELECT COUNT(*) FROM {name}.samples WHERE finish IS NOT NULL AND pnl IS NOT NULL').fetchone()[0] for name in MEMORIES} if source=='combined' else {}
        return dict(**settings,parts=parts,following=paths.tracking(db,(args or {}).get('_clock')),history=history,newer=newer,total=total,fresh=max(0,total-c['seen']),
                    opened=db.execute(f'SELECT COUNT(*) FROM {table} WHERE finish IS NULL').fetchone()[0],
                    last=last[0] if last else 0,created=last[1] if last else None,report=json.loads(last[2]) if last else None)
