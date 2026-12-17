"""Descriptive group outcomes only. No account IDs, prices, notes or orders leave this module."""
from collections import defaultdict

def summarize(samples,source):
    buckets=defaultdict(list)
    for data,pnl in samples:
        legs=data['legs']
        tags={'all'}
        if len(legs) in (2,3):tags.add('legs'+str(len(legs)))
        origin=data.get('_origin',source)
        if source=='combined':tags.add(origin)
        if origin=='market':
            if any(abs(l['s']-4)<.005 for l in legs):tags.add('stop4')
            if any(l['exit']<=-l['s'] for l in legs):tags.add('stopped')
        else:
            if any(l.get('sl') and abs(abs(l['entry']-l['sl'])-4)<.005 for l in legs):tags.add('stop4')
            events=data.get('events',[])
            indexed={l.get('id'):l for l in legs}
            for event in events:
                kind=event['kind']
                if kind=='SL':tags.add('stopped')
                if kind in ('SL','TP','External close'):tags.add('tracked')
                if kind!='Panel automation':continue
                leg=indexed.get(event.get('ticket'))
                if not leg:continue
                old,new=event['before'],event['after']
                if old[0]!=new[0]:
                    tags.add('autoSL')
                    if abs((new[0]-leg['entry'])*data['side']-1)<.005:tags.add('lock1')
                if len(legs)==3 and leg is legs[-1] and old[1] and not new[1]:
                    tags.add('removed3')
        if 'stop4' in tags and 'stopped' in tags:tags.add('stop4andSL')
        for tag in tags:buckets[tag].append(pnl)
    return {k:dict(n=len(v),mean=round(sum(v)/len(v),2),wins=sum(x>0 for x in v)) for k,v in buckets.items()}

def analyze(folder,source,version,provider,en,metrics):
    from learning import status
    from research import infer
    import json
    state=status(folder,source)
    if not version or state['last']!=version or 'management' not in state['report']:
        raise ValueError('Train and refresh')
    prompt=('Write a concise management review in '+('English' if en else 'Persian')+
        '. Use only supplied aggregate evidence. No orders, code or automatic changes. '
        'Explain 4 USD/oz stops, automated SL timing, +1 lock, TP removal on leg 3, 2 vs 3 legs. '
        'Give testable settings hypotheses and additions or simplifications to panel and assistant. '
        'Never claim optimal settings or causal improvements. This aggregate report does not include recorded price paths or simulated alternatives: '
        'cannot infer early trailing or later target hits. Management cohorts overlap, USD mean per group, '
        'stop4andSL means a group with some initial 4 stop and any SL exit. '
        'Market samples are fixed simulated, excluding fees and trailing. Source '+source+
        '. Current resource sample and training report '+json.dumps([metrics,state['report']]))
    title=('گزارش مدیریت معامله' if not en else 'Management review')+' · '+source+' v'+str(version)
    return title+' · '+provider+'\n'+infer(prompt,provider)
