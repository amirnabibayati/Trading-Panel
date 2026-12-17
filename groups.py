"""Journal projections only. Trading still addresses individual MT5 tickets."""
from collections import defaultdict
from charts import paths
from archive import enrich

def key(r):
    return r['plan'].get('group') or 'ticket:'+r['id']

def numbers(db):
    mapping={}
    for r in db.values():
        if r.get('number'):mapping[key(r)]=r['number']
    nxt=max(mapping.values(),default=0)
    for r in db.values():
        if key(r) not in mapping:
            nxt+=1
            mapping[key(r)]=nxt
    return mapping

def grouped(rows,db,folder):
    ids=numbers(db)
    buckets=defaultdict(list)
    for r in rows:buckets[key(r)].append(r)
    counts=defaultdict(int)
    for r in db.values():counts[key(r)]+=1
    result=[]
    for group,legs in buckets.items():
        legs.sort(key=lambda r:(r['plan'].get('i',0),r['time'],int(r['id'])))
        first=legs[0]
        if len(legs)!=counts[group]:continue # wait for broker history, never infer an exit
        closed=all(p.get('end') for p in legs)
        last=max(legs,key=lambda p:(p.get('end',0),p['plan'].get('i',0)))
        risk=sum(abs(p['entry']-p['sl'])*p['lot'] for p in legs)
        reward=sum(abs(p['tp']-p['entry'])*p['lot'] for p in legs)
        rr=round(reward/risk,2) if risk and all(p['tp'] and p['sl'] for p in legs) else None
        notes=first.get('groupNotes')
        if notes is None:
            notes=['\n'.join(dict.fromkeys(p['notes'][i] for p in legs if p['notes'][i])) for i in range(4)]
        out=dict(first,number=ids[group],notes=notes,lot=round(sum(p['lot'] for p in legs),4),
                 pnl=round(sum(p['pnl'] for p in legs),2),end=last.get('end') if closed else None,
                 current=last['current'] if closed else next(p['current'] for p in legs if not p.get('end')),
                 count=len(legs),left=sum(not p.get('end') for p in legs),rr=rr,
                 events=sorted([dict(ev,ticket=p['id']) for p in legs for ev in p.get('events',[])],key=lambda x:x['at']),
                 members=[{k:p.get(k) for k in ('id','time','entry','sl','tp','lot','current','pnl','end')} for p in legs],
                 hasExit=paths(folder,first['id'])[1].is_file())
        out['startMs']=min(p.get('timeMs') or p['time']*1000 for p in legs)
        out['endMs']=max(p.get('endMs') or p['end']*1000 for p in legs) if closed else None
        for field in ('sl','tp'):
            if len({p[field] for p in legs})>1:out[field]=None
        result.append(out)
    return sorted(result,key=lambda r:(r['time'],int(r['id'])),reverse=True)

def journal_state(engine):
    state=engine.snapshot()
    # Only complete, closed groups are immutable except for notes and photos.
    folder=engine.storage
    cache=getattr(engine,'projection_cache',{})
    photos={p.name for p in folder.glob('*-after.jpg')}
    fresh={}
    result=[]
    buckets=defaultdict(list)
    for r in state['rows']:buckets[key(r)].append(r)
    counts=defaultdict(int)
    for r in engine.db.values():counts[key(r)]+=1
    pending=[]
    for group,legs in buckets.items():
        if len(legs)!=counts[group]:continue
        if not all(p.get('end') for p in legs):
            pending.extend(legs)
            continue
        signature=(folder,engine.symbol,tuple((p['id'],p['end'],p['pnl'],p.get('number'),
                    tuple(p.get('groupNotes') or p['notes']),p['id']+'-after.jpg' in photos,
                    len(p.get('events',[]))) for p in legs))
        if signature in cache:
            result.append(dict(cache[signature]))
            fresh[signature]=cache[signature]
        else:
            pending.extend(legs)
            fresh[signature]=group
    if pending:
        updated={key(g):enrich(g,engine.symbol) for g in grouped(pending,engine.db,folder)}
        result.extend(updated.values())
        for sig,v in fresh.items():
            if isinstance(v,str):fresh[sig]=dict(updated[v])
    engine.projection_cache=fresh
    state['groups']=sorted(result,key=lambda g:(g['time'],int(g['id'])),reverse=True)
    state['rows']=[{k:v for k,v in row.items() if k!='events'} for row in state['rows']]
    return state

def ensure_exit(engine,id):
    group=key(engine.db[id])
    if not all(p.get('end') for p in engine.db.values() if key(p)==group):
        raise ValueError('هنوز همه پوزیشن‌های این معامله بسته نشده‌اند')
