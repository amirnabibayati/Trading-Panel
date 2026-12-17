from bridge import m
import native_engine as native
link=None
native_mode=False
from control import observe,levels,takeover,event
from groups import numbers,key as journal_key
import time, json, math, hashlib, secrets
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import defaultdict
symbol='XAUUSD.std'
magic=521609
root=Path(__file__).resolve().parent
def check(ok,msg):
    if not ok: raise ValueError(msg)
def identity():
    a=m.account_info()
    check(a and a.trade_mode in (0,2) and a.margin_mode==m.ACCOUNT_MARGIN_MODE_RETAIL_HEDGING and a.currency=='USD','فقط حساب هجینگ دلاری مجاز است')
    return hashlib.sha256(f'{a.login}:{a.server}'.encode()).hexdigest()[:16]
bound=None
storage=None
db={}
selected=0
def bind(mode):
    global bound,base,storage,statefile,db,selected,symbol,link,native_mode
    key=identity()
    a=m.account_info()
    check(mode==a.trade_mode,'ابتدا حساب متناظر را در متاتریدر فعال کنید')
    choices=[s.name for s in m.symbols_get() if s.visible and s.name.startswith('XAUUSD') and s.trade_mode==4 and not s.expiration_time]
    check(len(choices)==1,'فقط یک نماد طلای فعال در Market Watch انتخاب کنید')
    folder=root/'journals'/key
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/'state.json'
    records=json.loads(file.read_text('utf8')) if file.exists() else {}
    config=folder/'native.json'
    active=config.exists()
    bridge=None
    if active:
        opts=json.loads(config.read_text('utf8'))
        check(opts['symbol']==choices[0],'نماد موتور مستقل تغییر کرده است')
        bridge=native.Link(m,a,choices[0])
        bridge.offset=opts['start']
    native_mode,link=active,bridge
    globals().pop("projection_cache",None)
    selected=mode
    storage,statefile,db,base,symbol,bound=folder,file,records,a.equity,choices[0],key
if m.account_info() and m.account_info().trade_mode==0:bind(0)
def save():
    serials=numbers(db)
    for record in db.values():
        record['number']=serials[journal_key(record)]
        record.setdefault('symbol',symbol)
    temp=statefile.with_suffix('.tmp')
    temp.write_text(json.dumps(db,ensure_ascii=False),encoding='utf8')
    temp.replace(statefile)
def account():
    check(identity()==bound and m.account_info().trade_mode==selected,'حساب تغییر کرد')
    t=m.terminal_info()
    check(t and t.connected,'ارتباط متاتریدر قطع است')
    a=m.account_info()
    return a,t.trade_allowed and not t.tradeapi_disabled and a.trade_allowed and a.trade_expert
def live():
    ps=m.positions_get(symbol=symbol)
    check(ps is not None,'خطای دریافت پوزیشن‌ها')
    return {str(p.identifier):p for p in ps}
def switch_engine(enabled):
    global native_mode,link
    a,_=account()
    check(type(enabled)==bool and enabled!=native_mode,'موتور را بررسی کنید')
    check(not live() and not any(not r.get('end') for r in db.values()),'ابتدا همه معاملات طلای حساب را تعیین تکلیف کنید')
    config=storage/'native.json'
    if enabled:
        bridge=native.Link(m,a,symbol)
        check(bridge.heartbeat(),'اکسپرت ABEngine روی چارت طلای همین حساب فعال نیست')
        bridge.request(['ping'],account)
        stream=bridge.folder/'events'
        bridge.offset=stream.stat().st_size if stream.exists() else 0
        tmp=config.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(symbol=symbol,start=bridge.offset)),'utf8')
        tmp.replace(config)
        link=bridge
    else:
        check(not (link.folder/'command').exists() and native.clock()>=link.blocked,'ابتدا وضعیت دستور قبلی را بررسی کنید')
        config.unlink()
        link=None
    native_mode=enabled

def native_call(fields):
    def guard():
        check(native_mode and account()[1],'مجوز معامله در ترمینال غیرفعال است')
    try:link.request(fields,guard)
    finally:link.sync(db,save)

def quote():
    t=m.symbol_info_tick(symbol)
    check(t and t.ask>=t.bid>0,'قیمت در دسترس نیست')
    return t
def risk(ps):
    total=0
    for p in ps.values():
        if not p.sl:return None
        r=m.order_calc_profit(p.type,symbol,p.volume,p.price_open,p.sl)
        if r is None:return None
        total+=max(0,-r)
    return round(total,2)
def send(req,dry=False,guard=None):
    check(not native_mode,'مالک اجرا MQL5 است')
    check(account()[1],'مجوز معامله در ترمینال غیرفعال است')
    req.update(symbol=symbol,magic=magic)
    r=m.order_check(req)
    check(r and r.retcode==0,'بررسی بروکر: '+str(r.comment if r else m.last_error()))
    if dry:return
    check(account()[1],'توقف معامله')
    if guard:guard()
    r=m.order_send(req)
    check(r and r.retcode==m.TRADE_RETCODE_DONE,'نتیجه درخواست را در متاتریدر بررسی کنید: '+str(r.comment if r else m.last_error()))
    return r
def attach(p,plan=None):
    key=str(p.identifier)
    if key not in db:
        db[key]=dict(id=key,expected=levels(p),entry=p.price_open,sl=p.sl,tp=p.tp,lot=p.volume,buy=p.type==0,time=p.time,timeMs=getattr(p,'time_msc',0),plan=plan or {},notes=['']*4)
        save()
    return db[key]
def edit(p,sl,tp,source="Panel automation"):
    d=1 if p.type==0 else -1
    sl=round(sl,2)
    check(sl>0 and (source=='Panel edit' or not p.sl or d*(sl-p.sl)>=0),'عقب بردن حد ضرر ممنوع است')
    check(tp>=0,'هدف نامعتبر است')
    k=str(p.identifier)
    r=db[k]
    def guard():
        ps=live()
        pending=observe(db,ps,m,save)
        current=ps.get(k)
        check(current and current.ticket==p.ticket and levels(current)==levels(p),'پوزیشن تغییر کرد')
        if source=='Panel automation':
            check(not r.get('manual') and journal_key(r) not in pending,'کنترل دستی یا خروج نامشخص')
    tp=round(tp,2)
    send(dict(action=m.TRADE_ACTION_SLTP,position=p.ticket,sl=sl,tp=tp),guard=guard)
    r['expected']=[sl,tp,p.volume]
    event(r,source,levels(p),r['expected'])
    save()
def close(p):
    send(dict(action=m.TRADE_ACTION_DEAL,position=p.ticket,type=1-p.type,volume=p.volume,type_filling=m.ORDER_FILLING_FOK))
def number(x):
    x=float(x)
    check(math.isfinite(x) and x>0,'مقدار نامعتبر')
    return x
last=0
def enter(data,dry=False):
    global last
    check(dry or time.monotonic()-last>2,'کلیک تکراری')
    a,enabled=account()
    ps=live()
    if native_mode and not dry:
        check(enabled,'مجوز معامله غیرفعال است')
        tick=quote()
        fields=native.entry_fields(data,tick.ask if data['d']==1 else tick.bid)
        last=time.monotonic()
        native_call(fields)
        return
    budget=risk(ps)
    check(budget is not None,'پوزیشن بدون استاپ وجود دارد')
    legs=data['legs']
    d=data['d']
    check(d in (1,-1) and 1<=len(legs)<=10,'ورود نامعتبر')
    lot=number(data['lot'])
    info=m.symbol_info(symbol)
    check(info.volume_min<=lot<=info.volume_max and round(lot,2)==lot and info.trade_contract_size==100,'حجم یا اندازه قرارداد نامعتبر است')
    group=secrets.token_hex(4)
    gap,step,lock,be=[number(data[k]) for k in ('gap','step','lock','be')]
    check(be<1 and data['method'] in ('Fixed','Step','R multiple'),'تنظیمات نامعتبر')
    auto=data['auto'] and len(legs)==3
    targets=[number(l['t']) for l in legs]
    check(not auto or lock<targets[0]<targets[1]<targets[2],'ترتیب اهداف را بررسی کنید')
    release=number(data.get('release',90))
    check(1<=release<=99,'درصد حذف هدف باید بین ۱ تا ۹۹ باشد')
    finalIndex=max(range(len(legs)),key=lambda i:(targets[i],i))
    if auto or any(l['trail'] for l in legs):
        check(lock<targets[0],'فاصله قفل سود باید از فاصله هدف اول کمتر باشد')
    cap=number(data['cap']) if data['guard'] else math.inf
    limit=number(data['limit']) if data.get('limit') else math.inf
    total=0
    orders=[]
    tick=quote()
    entry=tick.ask if d>0 else tick.bid
    for i,l in enumerate(legs):
        dist=number(l['s'])
        req=dict(action=m.TRADE_ACTION_DEAL,type=0 if d>0 else 1,volume=lot,sl=round(entry-d*dist,2),tp=round(entry+d*targets[i],2),type_filling=m.ORDER_FILLING_FOK,comment='AB-'+group+'-'+str(i+1))
        check(req['sl']>0 and req['tp']>0,'حد نامعتبر')
        loss=m.order_calc_profit(req['type'],symbol,lot,entry,req['sl'])
        check(loss is not None and loss<0,'ریسک نامعتبر')
        total-=loss
        send(req,True)
        orders.append(req)
    check(round(total,2)<=limit and budget+round(total,2)<=cap,'سقف ریسک نقض می‌شود')
    if dry:return total
    last=time.monotonic()
    for i,req in enumerate(orders):
        tick=quote()
        price=tick.ask if d>0 else tick.bid
        check(abs(price-entry)<=0.15,'قیمت تغییر کرد؛ ادامه گروه متوقف شد')
        check(risk(live())+abs(m.order_calc_profit(req['type'],symbol,lot,price,req['sl']))<=min(cap,budget+limit)+0.001,'ریسک تغییر کرد؛ ادامه گروه متوقف شد')
        def check_group():
            if not i:return
            active=live()
            observe(db,active,m,save)
            opened=[v for v in db.values() if journal_key(v)==group]
            check(len(opened)==i and all(not v.get('manual') and v['id'] in active for v in opened),'تغییر گروه؛ ادامه ورود متوقف شد')
        result=send(req,guard=check_group)
        p=live().get(str(result.order))
        check(p,'اجرا تأیید نشد؛ وضعیت را در ترمینال بررسی کنید')
        if not p.sl:
            close(p)
            raise ValueError('خروج اضطراری به دلیل نبود حد ضرر')
        attach(p,dict(group=group,i=i,waitTP1=True,finalLeg=i==finalIndex,releasePct=release,trail=legs[i]['trail'],auto=auto and i>0,stage=0,first=orders[0]['tp'],second=orders[1]['tp'] if auto else 0,gap=gap,step=step,lock=lock,be=be,method=data['method'],mins=data.get('mins',0)))
    return total
def check_be(p,r):
    target=r.get('bePending')
    if not target or p.profit+p.swap<target:return
    class BelowTarget(Exception):pass
    def guard():
        current=live().get(r['id'])
        check(current and current.ticket==p.ticket and levels(current)==levels(p),'BE: position changed')
        if current.profit+current.swap<target:raise BelowTarget
    try:
        send(dict(action=m.TRADE_ACTION_DEAL,position=p.ticket,type=1-p.type,volume=p.volume,
                  type_filling=m.ORDER_FILLING_FOK),guard=guard)
    except BelowTarget:return
    except Exception:
        r.pop('bePending',None)
        r['beFailed']=True
        event(r,'beFailed',levels(p),levels(p))
        save()
        raise
    r.pop('bePending',None)
    r['beSent']=True
    event(r,'beSent',levels(p),levels(p))
    save()

def manage(p,r):
    if r.get('bePending') and not r.get('native'):
        check_be(p,r)
        return
    plan=r['plan']
    if not plan or r.get('native') or r.get("manual"):return
    d=1 if r['buy'] else -1
    price=p.price_current
    sl,tp=p.sl,p.tp
    stage=plan['stage']
    trail=plan['trail']
    # New groups release only their furthest TP. Preserve existing plans.
    threshold=plan.get('releasePct')
    eligible=threshold and plan.get('finalLeg') and tp>0 and d*(tp-p.price_open)>0
    near=bool(eligible and round(d*(price-p.price_open),8)>=round(d*(tp-p.price_open)*threshold/100,8))
    if plan.get('waitTP1') and stage==0:
        if not (plan['auto'] or trail):return
        ready=near if eligible and plan['i']==0 else d*(price-plan['first'])>=0
        if not ready or p.profit+p.swap<=0:return
        target=round(p.price_open+d*plan['lock'],2)
        if d*(price-target)<=0:return
        if d*(target-sl)>0:sl=target
        # A jump through both targets may require removing TP3 on this same tick.
        stage=1
        if plan['auto']:
            trail=plan.get('override',True)
            if not threshold and plan['i']==2 and d*(price-plan['second'])>=0:tp=0.;stage=2
        if near and trail:tp=0.;stage=2
        if sl!=p.sl or tp!=p.tp:edit(p,sl,tp)
        plan.update(stage=stage,trail=trail,lockedAt=price)
        save()
        return
    if plan['auto'] and stage==0 and d*(price-plan['first'])>=0:
        stage=1
        trail=plan.get('override',True)
    if plan['auto'] and stage>=1:
        sl=d*max(d*sl,d*p.price_open+plan['lock'])
        if not threshold and plan['i']==2 and d*(price-plan['second'])>=0:tp=0.;stage=2
    if near and trail and stage>=1 and p.profit+p.swap>0:
        tp=0.;stage=2
    if trail and ('lockedAt' not in plan or d*(price-plan['lockedAt'])>0):
        gap=plan['gap']*(abs(r['entry']-r['sl']) if plan['method']=='R multiple' else 1)
        advance=d*(price-sl)-gap
        if plan['method']=='Step':advance=math.floor(advance/plan['step'])*plan['step']
        sl+=d*max(0,advance)
    if round(sl,2)!=p.sl or tp!=p.tp:edit(p,sl,tp)
    if stage!=plan['stage']:
        plan.update(stage=stage,trail=trail);save()
def action(data):
    key=data['id']
    r=db[key]
    if data['op']=='notes':
        notes=data['notes']
        check(len(notes)==4 and all(isinstance(t,str) and len(t)<=450 for t in notes),'یادداشت نامعتبر')
        r['groupNotes']=notes;save();return
    if native_mode:
        link.sync(db,save)
        if data['op'] in ('be','edit'):
            check(link.version()==111,'نسخه اکسپرت سازگار نیست؛ ABEngine111 را بررسی کنید')
        native_call(native.action_fields(data,r,live()[key]))
        return
    ps=live()
    pending=observe(db,ps,m,save)
    p=ps[key]
    check(not r.get('native') and getattr(p,'magic',0)!=521610,'مالک اجرا MQL5 است')
    op=data['op']
    if op in ('be','edit','trail','auto'):
        check(data.get('controlVersion',0)==r.get('controlVersion',0),'Refresh position')
    if op=='close':
        takeover(db,r)
        event(r,'Panel request '+op,levels(p),levels(p))
        save()
    if op=='close':close(p)
    elif op=='be':
        cancel=bool(data.get('cancel'))
        check(cancel==bool(r.get('bePending')),'Refresh position')
        if cancel:r.pop('bePending',None)
        else:
            be=number(data['be'])
            check(be<1 and p.sl,'BE: valid target and SL required')
            r.update(bePending=be,manual=True,beFailed=False)
            if r['plan']:r['plan'].update(auto=False,trail=False,override=False)
        r['controlVersion']=r.get('controlVersion',0)+1
        event(r,'beCancel' if cancel else 'beExit',levels(p),levels(p))
        save()
        check_be(p,r)
    elif op=='edit':
        sl=number(data['sl'])
        check(round(sl,2)>0 and (p.price_current-round(sl,2))*(1 if p.type==0 else -1)>0,'SL')
        tp=number(data['tp']) if data['tp'] or p.tp else 0
        if [round(sl,2),round(tp,2)]!=[p.sl,p.tp]:edit(p,sl,tp,"Panel edit")
        trail=bool(data.get('trail') and r['plan'])
        r.pop('bePending',None)
        r.update(manual=not trail,controlVersion=r.get('controlVersion',0)+1)
        if r['plan']:r['plan'].update(auto=False,trail=trail,override=trail)
        save()
    elif op in ('auto','trail'):
        plan=r['plan']
        check(plan and (op=='trail' or plan['second'] and plan['i']),'برای این پوزیشن برنامه گروهی وجود ندارد')
        check(p.sl and journal_key(r) not in pending,'وضعیت پوزیشن را بررسی کنید')
        check(data.get('controlVersion',0)==r.get('controlVersion',0),'وضعیت کنترل تغییر کرد؛ دوباره بررسی کنید')
        r.pop('bePending',None)
        if r.pop('manual',False):plan.pop('override',None)
        event(r,'Toggle '+op,levels(p),levels(p))
        armed=op=='trail' and plan.get('waitTP1') and not plan['stage'] and plan['auto'] and plan.get('override',True)
        if plan[op] or armed:
            takeover(db,r)
            save()
            return
        plan[op]=True
        if op=='trail':plan['override']=plan[op]
        save()
def snapshot():
    a,enabled=account()
    tick=quote()
    ps=live()
    online=False
    if native_mode:
        link.sync(db,save)
        online=bool(link.heartbeat())
        enabled=enabled and online
    for p in ps.values():attach(p)
    pending=observe(db,ps,m,save)
    out=[]
    for k,r in reversed(list(db.items())):
        p=ps.get(k)
        if p:
            out.append(dict(r,currentSL=p.sl,currentTP=p.tp,pnl=round(p.profit+p.swap,2),current=p.price_current))
        else:
            if journal_key(r) in pending and not r.get('end'):continue
            if not r.get('end'):
                deals=m.history_deals_get(position=int(k))
                if not deals or deals[-1].entry not in (1,3):continue
                reason={m.DEAL_REASON_SL:'Stop loss',m.DEAL_REASON_TP:'Take profit'}.get(deals[-1].reason,'Closed')
                r.update(exitReason=reason,endMs=getattr(deals[-1],'time_msc',0),end=deals[-1].time,current=deals[-1].price,pnl=round(sum(x.profit+x.commission+x.swap+x.fee for x in deals),2))
                save()
            out.append(r)
    return dict(nativeMode=native_mode,nativeOnline=online,nativeVersion=link.version() if online else 0,mode=selected,symbol=symbol,broker=a.company,balance=a.balance,enabled=enabled,tickMs=tick.time_msc,ask=tick.ask,bid=tick.bid,spread=round(tick.ask-tick.bid,2),rows=out,risk=risk(ps),floating=a.profit,net=round(a.equity-base,2))
