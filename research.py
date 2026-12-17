"""On-demand, offline journal research. This process never imports the trading bridge."""
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import json,sys,heapq
from news_ai import run_model

def trades(records):
    groups=defaultdict(list)
    for r in records.values():
        groups[r['plan'].get('group') or 'ticket:'+r['id']].append(r)
    rows=[]
    for legs in groups.values():
        if not all(p.get('end') for p in legs):continue
        start=min(p['time'] for p in legs)
        hour=datetime.fromtimestamp(start,timezone.utc).hour//6*6
        slot=('BUY' if legs[0]['buy'] else 'SELL')+f' {hour:02}-{hour+6:02}'
        manual=any(p.get('manual') or any(e['kind'].startswith(('Panel request','External','Toggle')) for e in p.get('events',[])) for p in legs)
        rows.append(dict(start=start,end=max(p['end'] for p in legs),slot=slot,
                         pnl=round(sum(p['pnl'] for p in legs),2),manual=manual,
                         tracked=all(p.get('exitObserved') for p in legs),legs=len(legs)))
    return sorted(rows,key=lambda x:x['start'])

def learn(model,r):
    # Predict net USD per group with ten pseudo-observations at break-even.
    b=model.setdefault(r['slot'],dict(n=0,net=0))
    b['n']+=1
    b['net']=round(b['net']+r['pnl'],2)
    b['estimate']=round(b['net']/(10+b['n']),4)

def stats(rows):
    net=peak=dd=0
    for r in sorted(rows,key=lambda x:x['end']):
        net+=r['pnl']
        peak=max(net,peak)
        dd=max(dd,peak-net)
    return dict(n=len(rows),net=round(net,2),mean=round(net/len(rows),2) if rows else None,
                drawdown=round(dd,2),wins=sum(r['pnl']>0 for r in rows))

def replay(rows):
    # Only outcomes already known strictly before each entry can influence it.
    pending=[]
    model={}
    baseline=[]
    filtered=[]
    for i,r in enumerate(rows):
        while pending and pending[0][0]<r['start']:
            learn(model,heapq.heappop(pending)[2])
        b=model.get(r['slot'])
        if b and b['n']>=10:
            baseline.append(r)
            if b['estimate']>0:filtered.append(r)
        heapq.heappush(pending,(r['end'],i,r))
    return stats(baseline),stats(filtered)

def infer(prompt,provider):
    if provider=='codex':return run_model(prompt)
    if provider!='ollama':raise ValueError('provider')
    from local_ai import MODEL,HTTPConnection
    conn=HTTPConnection('127.0.0.1',11434,timeout=100)
    try:
        body=dict(model=MODEL,prompt=prompt,stream=False,think=False,keep_alive=0,
                  options=dict(num_thread=1,num_ctx=2048,num_predict=320,temperature=0))
        conn.request('POST','/api/generate',json.dumps(body),{'Content-Type':'application/json'})
        res=conn.getresponse()
        if res.status!=200:raise RuntimeError('Ollama')
        return json.loads(res.read())['response'][:4000]
    finally:conn.close()

def run(folder,task,provider,en,metrics):
    t=lambda fa,eng:eng if en else fa
    if task=='management':
        from management import analyze
        return analyze(folder,metrics['memory'],metrics['version'],provider,en,metrics)
    rows=trades(json.loads((folder/'state.json').read_text('utf8')) if (folder/'state.json').exists() else {})
    if not rows:return t('هنوز گروه بسته‌شده‌ای ثبت نشده است.','No closed groups yet.')
    def line(s):
        return f"n={s['n']}  |  "+(t('خالص','Net')+f" {s['net']}  · "+t('میانگین','Mean')+f" {s['mean']}  · "+t('افت','DD')+f" {s['drawdown']}" if s['n'] else '—')
    if task=='test':
        a,b=replay(rows)
        return '\n'.join([t('آزمون زمانی ژورنال · دلار · پس از ۱۰ نمونه بسته در همان بازه و جهت','Forward journal replay · USD · after 10 closed examples per slot and side'),
            t('مبنا ','Baseline ')+line(a),t('فقط برآورد مثبت ','Positive estimates ')+line(b),
            t('افت بر اساس خروج گروه‌هاست. این آزمون مسیر قیمت را بازسازی نمی‌کند.','Drawdown at group closes. No price path simulation.')])
    buckets=defaultdict(list)
    for r in rows:
        buckets[r['slot']].append(r)
        buckets[str(r['legs'])+t(' پوزیشن',' legs')].append(r)
        if r['tracked']:buckets[t('دخالت دستی','Manual intervention') if r['manual'] else t('بدون دخالت','No intervention')].append(r)
    tables={k:stats(v) for k,v in sorted(buckets.items())}
    if task=='report':
        lines=[t('کل گروه‌ها · دلار ','All groups · USD ')+line(stats(rows))]
        lines.extend(k+'   '+line(s) for k,s in tables.items())
        weak=[k for k,s in tables.items() if s['n']>=10 and s['mean']<0]
        if weak:lines.append(t('برای بررسی بیشتر · میانگین منفی ','Review negative averages ')+', '.join(weak))
        lines.append(t('برای بررسی اثر دخالت دستی، فقط گروه‌های دارای رویداد خروج محاسبه شده‌اند.','Intervention comparison uses tracked exits only.'))
        return '\n'.join(lines)
    if task not in ('panel','engine','behavior'):raise ValueError('task')
    prompt=('Give 3 concise, testable improvements in '+('English' if en else 'Persian')+
            ' for '+dict(panel='panel responsiveness and UI',engine='Python signal and execution engine diagnostics',behavior='journal behavior and trading process')[task]+
            '. Observation only. Explain missing evidence. No orders, code, or causal claims. '
            'Grouped closed results USD, overlapping categories, 6h MT5 blocks, system sample and settings: '+
            json.dumps([stats(rows),tables,metrics],ensure_ascii=False))
    return infer(prompt,provider)

if __name__=='__main__':
    args=json.loads(sys.stdin.readline())
    if 'source' in args:
        from learning import train
        print(json.dumps(train(Path(args['folder']),args['source'],args['automatic'])))
    else:
        print(json.dumps(run(Path(args['folder']),args['task'],args['provider'],args['en'],args['metrics'])))
