"""Local MT5 sandbox protocol. Only an explicit panel action publishes a command."""
import ctypes,math,re,secrets,time
from pathlib import Path
from datetime import datetime,timezone
from control import event

METHODS=('Fixed','Step','R multiple')
OPS={'close','edit','be','auto','trail'}

def clock():
    fn=ctypes.windll.kernel32.GetTickCount64
    fn.restype=ctypes.c_ulonglong
    return fn()

def safe(s):
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,100}',s):raise ValueError('Unsupported MT5 server or symbol')
    return s

def positive(x):
    v=float(x)
    if not math.isfinite(v) or not 0<v<1e9:raise ValueError('Invalid native input')
    return v

def entry_fields(data,price):
    legs=data['legs']
    if not 1<=len(legs)<=10 or data['d'] not in (-1,1):raise ValueError('Invalid legs')
    values=['entry',int(data['d']),positive(data['lot']),positive(price),
            positive(data['cap']) if data['guard'] else 0,positive(data['limit']) if data.get('limit') else 0,
            int(bool(data['auto'] and len(legs)==3)),METHODS.index(data['method']),
            *[positive(data[k]) for k in ('gap','step','lock','be')],positive(data.get('release',90)),
            int(data.get('mins',0)),len(legs)]
    for leg in legs:values.extend([positive(leg['s']),positive(leg['t']),int(bool(leg['trail']))])
    return values

def action_fields(data,r,p):
    op=data['op']
    if op not in OPS or not r.get('native'):raise ValueError('Select the MT5 position directly')
    if op in ('auto','trail','be','edit') and data.get('controlVersion',0)!=r.get('controlVersion',0):
        raise ValueError('Refresh position')
    wire=op
    if op=='be':wire='beCancel' if data.get('cancel') else 'beExit'
    if op=='edit':wire='editTrail' if data.get('trail') else 'editFixed'
    return [wire,int(r['id']),r['nativeSeq'],p.sl,p.tp,p.volume,
            positive(data['sl']) if op=='edit' else positive(data['be']) if op=='be' else 0,
            positive(data['tp']) if op=='edit' and (p.tp or data['tp']) else 0]

def update(db,fields,seq,symbol):
    (kind,stamp,k,group,i,buy,opened,entry,initial,target,volume,sl,tp,auto,trail,
     stage,first,second,final,release,method,gap,step,lock,be,mins,manual,locked,closed)=fields
    if not stamp.isdigit():
        stamp=int(datetime.strptime(stamp,'%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())
    if not k.isdigit() or not re.fullmatch('[a-f0-9]{16}',group):raise ValueError('Native log')
    r=db.get(k)
    if r and r.get('nativeSeq',0)>=seq:return False
    if r and not r.get('native') and r.get('plan'):raise ValueError('Engine ownership conflict')
    if not r:
        r=db[k]=dict(id=k,notes=['']*4)
    before=r.get('expected')
    after=[float(sl),float(tp),float(volume)]
    plan=dict(group=group,i=int(i),auto=auto=='1',trail=trail=='1',stage=int(stage),
              first=float(first),second=float(second),finalLeg=final=='1',releasePct=float(release),
              method=METHODS[int(method)],gap=float(gap),step=float(step),lock=float(lock),
              be=abs(float(be)),mins=int(mins),waitTP1=True)
    if float(locked):plan['lockedAt']=float(locked)
    if not r.get('native'):
        r.update(entry=float(entry),sl=float(initial),tp=float(target),lot=float(volume),
                 time=int(opened),buy=buy=='1',symbol=symbol)
    r.update(bePending=max(0,-float(be)),beFailed=kind=="beFailed",native=True,nativeSeq=seq,plan=plan,manual=manual=='1',expected=after,controlVersion=seq)
    if not r.get('end') and not int(closed):
        event(r,{'move':'Panel automation','manual':'External','edit':'Panel edit','be':'Panel BE',
                 'stop':'Panel request stop'}.get(kind,'MT5 '+kind),before or after,after,int(stamp))
    return True

class Link:
    def __init__(self,mt,account,symbol):
        name='AB3_'+str(account.login)+'_'+safe(account.server)+'_'+safe(symbol)
        self.folder=Path(mt.terminal_info().data_path)/'MQL5'/'Files'/name
        self.symbol=symbol
        self.offset=0
        self.blocked=0

    def heartbeat(self):
        try:
            session,stamp,ready=(self.folder/'ready').read_text('ascii').strip().split('|')
            if ready=='1' and 0<=clock()-int(stamp)<2500 and re.fullmatch('[0-9]+',session):
                return session
        except (OSError,ValueError):pass
        return None

    def version(self):
        try:
            session,version=(self.folder/'capabilities').read_text('ascii').strip().split('|')
            if version=='111' and session==self.heartbeat():return 111
        except (OSError,ValueError):pass
        return 0

    def sync(self,db,save):
        stream=self.folder/'events'
        if not stream.exists():
            if self.offset:raise ValueError('Native log missing')
            return
        if stream.stat().st_size==self.offset:return
        with stream.open('rb') as f:
            if f.seek(0,2)<self.offset:raise ValueError('Native log truncated')
            f.seek(self.offset)
            dirty=False
            while line:=f.readline():
                if not line.endswith(b'\n'):raise ValueError('MT5 updating')
                dirty=update(db,line.decode('ascii').strip().split('|'),f.tell(),self.symbol) or dirty
            offset=f.tell()
        if dirty:save()
        self.offset=offset

    def request(self,fields,check):
        session=self.heartbeat()
        if not session:raise ValueError('MQL5 غیرفعال است؛ وضعیت را در ترمینال بررسی کنید')
        if clock()<self.blocked:raise ValueError('MT5: wait for reconciliation')
        uid=secrets.token_hex(8)
        path=self.folder/'command'
        tmp=self.folder/(uid+'.tmp')
        text='|'.join(map(str,[session,clock(),uid,*fields]))
        tmp.write_bytes(text.encode('ascii'))
        try:
            check()
            tmp.rename(path)  # Windows refuses to replace an outstanding command.
        finally:tmp.unlink(missing_ok=True)
        end=time.monotonic()+6
        while time.monotonic()<end:
            try:
                reply=(self.folder/'reply').read_text('ascii').strip().split('|')
                if len(reply)==2 and reply[0]==uid:
                    if reply[1]!='OK':raise ValueError('MT5: '+reply[1]+' · وضعیت گروه را بررسی کنید')
                    return
            except OSError:pass
            time.sleep(.025)
        self.blocked=clock()+15000
        raise ValueError('وضعیت اجرا نامشخص است؛ قبل از هر اقدام متاتریدر را بررسی کنید')
