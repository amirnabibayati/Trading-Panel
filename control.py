"""Ownership reconciliation. Never sends a trade request."""
import time
from groups import key

def levels(p):
    return [p.sl,p.tp,p.volume]

def event(r,kind,before,after,stamp=None):
    r.setdefault('events',[]).append(dict(at=stamp or int(time.time()),kind=kind,
                                         before=before,after=after))

def takeover(db,r):
    group=key(r)
    for leg in db.values():
        if not leg.get('end') and key(leg)==group:
            leg.pop('bePending',None)
            leg['manual']=True
            leg['controlVersion']=leg.get('controlVersion',0)+1
            if leg['plan']:
                leg['plan'].update(auto=False,trail=False,override=False)

def observe(db,ps,mt,save):
    # Reconcile the entire basket before allowing any sibling to trail.
    pending=set()
    dirty=False
    for k,r in db.items():
        if r.get('end'):continue
        p=ps.get(k)
        old=r.get('expected',[r['sl'],r['tp'],r['lot']])
        if p:
            if r.get('native'):continue
            new=levels(p)
            if new!=old:
                takeover(db,r)
                event(r,'External',old,new)
                dirty=True
            if 'expected' not in r:dirty=True
            r['expected']=new
            continue
        if r.get('exitObserved'):continue
        deals=mt.history_deals_get(position=int(k))
        if not deals or deals[-1].entry not in (1,3):
            pending.add(key(r))
            continue
        last=deals[-1]
        # Partial fills are not evidence of a complete close.
        if abs(sum(x.volume if x.entry==0 else -x.volume for x in deals))>1e-7:
            pending.add(key(r))
            continue
        reason={mt.DEAL_REASON_SL:'SL',mt.DEAL_REASON_TP:'TP'}.get(last.reason,'External close')
        final=[getattr(last,'sl',old[0]),getattr(last,'tp',old[1]),0]
        if not r.get('native') and not r.get('beSent') and (reason=='External close' or final[:2]!=old[:2] or last.volume+1e-7<old[2]):
            takeover(db,r)
        event(r,reason,old,final,last.time)
        r['exitObserved']=True
        dirty=True
    if dirty:save()
    return pending
