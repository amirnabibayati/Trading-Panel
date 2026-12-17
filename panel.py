import os,sys,threading,subprocess,ctypes,json,time,secrets,traceback
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
root=Path(__file__).resolve().parent
os.chdir(root)
log=open(root/'panel.log','a',encoding='utf8')
sys.stdout=sys.stderr=log
sys.excepthook=lambda *args:(traceback.print_exception(*args,file=log),log.flush())
import engine as e
from journal import excel
from archive import Archive
from journal_clock import JournalClock
journal_clock=JournalClock()
import preferences,html,trader_profile
from news_ai import Briefing,has_quote
from entry_review import Reviewer
reviewer=Reviewer(root)
from lab import Lab
lab=Lab(root)
from memory_service import Memories
memories=Memories()
reviewer.indicator.interval=lab.config['signal']
from news_moves import NewsMoves
moves=NewsMoves()
briefing=Briefing(root)
archive=Archive()
opened=time.time()
from capture import Capture
capture=Capture()
photo_flag=Path('journal-photos.flag')
from charts import charts,photos
from groups import journal_state,ensure_exit
token=secrets.token_urlsafe(32)
error=''
last_seen=time.monotonic()
last_manage=0
reported=False
def page():
    text=Path('index.html').read_text('utf-8-sig')
    text=text.replace('id="traderName"', 'id="traderName" value="'+html.escape(trader_profile.trader_name()).replace('$','&#36;')+'"')
    cache=Path('calendar-cache.js')
    if cache.exists():
        text=text.replace('<style>',f'<meta name="calendar-time" content="{int(cache.stat().st_mtime*1000)}"><style>',1)
    if photo_flag.exists():
        text=text.replace('<style>', '<meta name="journal-photos"><style>',1)
    if Path('dark-journal.flag').exists():
        text=text.replace('<style>', '<meta name="dark-journal"><style>',1)
    return text.replace('</head>','').replace('</style>','</style><link rel="icon" href="/AB-Monogram.ico"><link rel="stylesheet" href="modern.css">').replace('</html>',f'<script>const sessionKey="{token}"</script><script src="live.js"></script><script src="prefs-ui.js"></script><script src="ai-ui.js"></script><script src="entry-review.js"></script><script src="lab.js"></script><script src="learning.js"></script></html>').encode()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,body,mime='application/json',code=200):
        self.send_response(code)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if self.headers.get('Host')!=host:return self.reply(b'',code=403)
        if self.path=='/'+token:return self.reply(page(),'text/html;charset=utf-8')
        name=self.path.split('?')[0][1:]
        if name=='calendar-cache.js' and not Path(name).exists():
            return self.reply(b'window.week=[];','text/javascript;charset=utf-8')
        if name in ['learning.js','lab.js','entry-review.js','ai-ui.js','visual.css','visual.js','prefs-ui.js','AB-Monogram.ico','modern.css','market.js','desk.js','calendar-cache.js','live.js']:
            return self.reply(Path(name).read_bytes(),'text/css' if name.endswith('css') else 'text/javascript;charset=utf-8')
        self.reply(b'',code=404)
    def do_POST(self):
        global last_seen,error,reported,opened,token,url
        if self.headers.get('Origin')!='http://'+host or self.headers.get('Host')!=host or self.headers.get('X-Panel')!=token:return self.reply(b'',code=403)
        try:
            last_seen=time.monotonic()
            size=int(self.headers['Content-Length'])
            e.check(0<size<10000000,'درخواست بزرگ است')
            data=json.loads(self.rfile.read(size))
            op=data['op']
            if op in ('reviewSettings','reviewSave'):
                return self.reply(json.dumps(reviewer.settings(data)).encode())
            if op in ('labConfig','labSave'):
                return self.reply(json.dumps(lab.handle(e,data,reviewer)).encode())
            if op in ('aiRun','reviewExplain','labRun'):
                e.check(not lab.busy() and not briefing.busy and not reviewer.busy(),'یک تحلیل در حال اجراست')
            if op=='calendarStatus':
                return self.reply(json.dumps(briefing.calendar_status()).encode())
            if op in ('aiStatus','aiSave','aiRun'):
                result=briefing.action(op,data.get('language'),data.get('aiMode'),data.get('aiLimit'),lambda:has_quote(e),data.get('provider'))
                if result['updated']:
                    result['stamp']=int((root/'calendar-cache.js').stat().st_mtime*1000)
                return self.reply(json.dumps(result).encode())
            if op=='journalPhotos':
                e.check(not capture.job,'ابتدا برش را تمام کنید')
                if data['enabled'] is True:
                    photo_flag.touch()
                else:
                    photo_flag.unlink(missing_ok=True)
                    capture.pending=None
                    capture.message=''
                return self.reply(b'{}')
            if op in ('capture','attach','pending','charts','progress'):
                e.check(photo_flag.exists(),'ثبت عکس غیرفعال است')
            if op=='reportTheme':
                flag=Path('dark-journal.flag')
                if data['reportTheme']=='dark':flag.touch()
                elif data['reportTheme']=='light':flag.unlink(missing_ok=True)
                return self.reply(b'{}')
            if op=='trader':
                trader_profile.save_name(data['name'])
                return self.reply(b'{}')
            if op=='bind':
                if e.bound and e.identity()==e.bound:e.check(data['mode']==e.selected,'حساب متناظر را در MT5 انتخاب کنید')
                else:e.bind(data['mode'])
            if op not in ('bind','state'):
                e.account()
                e.check(data['mode']==e.selected and data['binding']==e.bound,'اتصال را تأیید کنید')
                if op=='learning':
                    return self.reply(json.dumps(memories.handle(e,data,lab,not briefing.busy and not reviewer.busy())).encode())
                if op in ('labRun','labStatus'):
                    return self.reply(json.dumps(lab.handle(e,data,reviewer)).encode())
                if op=='quote':
                    tick=e.quote()
                    memories.quote(e.storage,tick.time_msc,tick.bid,tick.ask)
                    return self.reply(json.dumps(dict(bid=tick.bid,ask=tick.ask,tickMs=tick.time_msc)).encode())
                if op=='reviewSignal':
                    signal=reviewer.indicator.poll(e,data,root,reviewer.settings(data))
                    signal=dict(signal)
                    memories.note(e.storage,signal.pop('observation',None),True)
                    return self.reply(json.dumps(signal).encode())
                if op in ('reviewStart','reviewPoll','reviewExplain'):
                    return self.reply(json.dumps(memories.review(e.storage,reviewer.handle(e,data,briefing.data))).encode())
                if op=='newsMoves':
                    return self.reply(json.dumps(moves.get(e,data.get('times',[]))).encode())
                if op=='factoryReset':
                    from panel_reset import reset
                    e.check(not briefing.busy and not reviewer.busy() and not lab.busy(),'Wait for analysis')
                    memories.flush()
                    reset(root,e,capture,archive,data.get('confirmation'))
                    journal_clock.clear()
                    e.native_mode=False
                    e.link=None
                    briefing.data={}
                    reviewer.__init__(root)
                    lab.pool.shutdown(wait=False)
                    lab.__init__(root)
                    opened=time.time()
                    token=secrets.token_urlsafe(32)
                    url='http://'+host+'/'+token
                    return self.reply(json.dumps({'path':'/'+token}).encode())
                if op=='preferences':
                    preferences.save(e.storage,data['preferences'])
                    e.check(preferences.load(e.storage)==data['preferences'],'ذخیره تنظیمات تأیید نشد')
                    return self.reply(b'{"saved":true}')
                if op=='pending':
                    import base64
                    ready=capture.state(e.bound)['pending']
                    return self.reply(json.dumps([base64.b64encode(capture.pending[1]).decode() if ready else None,None]).encode())
                if op=='switchEngine':e.switch_engine(data['native'])
                elif op=='entry':capture.enter(e,data)
                elif op=='capture':
                    if data['target']=='single' and data['slot']==1:ensure_exit(e,data['id'])
                    capture.start(e,data)
                elif op=='progress':
                    e.check(data['id'] in e.db,'پوزیشن یافت نشد')
                    import base64
                    raw=photos(e.storage/'progress',data['id'])[1]
                    return self.reply(json.dumps(base64.b64encode(raw).decode() if raw else None).encode())
                elif op in ('charts','attach'):
                    e.check(data['id'] in e.db,'پوزیشن یافت نشد')
                    if op=='attach' and data['slot']==1 and data['image'] is not None:ensure_exit(e,data['id'])
                    return self.reply(json.dumps(charts(e.storage,data)).encode())
                elif op in ('excel','pdf'):
                    rows=journal_clock.display(e,journal_state(e))['groups']
                    if data.get('id'):rows=[r for r in rows if r['id']==data['id']]
                    elif 'ids' in data:
                        allowed=set(data['ids'])
                        rows=[r for r in rows if r['id'] in allowed]
                    e.check(rows,'در این بازه معامله‌ای وجود ندارد')
                    include_photos=photo_flag.exists()
                    for r in rows:
                        r['includePhotos']=include_photos
                        r['photos']=photos(e.storage,r['id']) if include_photos else []

                    if op=='pdf':
                        from form import pdf
                        return self.reply(pdf(rows[0],'DEMO' if e.selected==0 else 'LIVE',data.get('language'),data.get('reportTheme')),'application/pdf')
                    return self.reply(excel(rows,data.get("language"),data.get("reportTheme")),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                else:e.action(data)
            state=journal_state(e)
            try:memories.record(e,state,lab,not reviewer.busy() and not briefing.busy)
            except Exception:memories.error=True
            state=journal_clock.display(e,state)
            complete=sum(r['count'] for r in state['groups'])==len(e.db)
            state['archive']=archive.update(e.storage,state['groups'],e.selected,complete)
            state['opened']=opened
            try:state['preferences']=preferences.load(e.storage)
            except (ValueError,TypeError,OSError,OverflowError):
                state.update(preferences=None,preferencesError=True)
            state.update(capture=capture.state(e.bound),binding=e.bound,error=error)
            if data.get('rendered') and not reported:
                print('Dashboard rendered',state['symbol'],state['mode'],state['enabled'],flush=True)
                reported=True
            self.reply(json.dumps(state).encode())
        except Exception as exc:
            if not reported:print(str(exc),flush=True)
            self.reply(json.dumps({'message':str(exc)}).encode(),code=400)
server=HTTPServer(('127.0.0.1',0),Handler)
host='127.0.0.1:'+str(server.server_port)
server.timeout=.2
server.socket.settimeout(.2)
url='http://'+host+'/'+token
edge=os.path.join(os.environ['ProgramFiles(x86)'],'Microsoft','Edge','Application','msedge.exe')
user=ctypes.windll.user32
def window():
    found=[]
    @ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_void_p,ctypes.c_void_p)
    def visit(h,x):
        title=ctypes.create_unicode_buffer(512)
        user.GetWindowTextW(h,title,512)
        if (title.value=='Trading Panel' or title.value.startswith(('Trading Panel - Microsoft Edge','Trading Panel - Amir Bayati | MT5','AmirBayati-TradingPanel | MT5 Live'))) and user.IsWindowVisible(h):found.append(h)
        return True
    user.EnumWindows(visit,0)
    return found[0] if found else 0
def pin(h):
    if user.IsIconic(h):user.ShowWindow(h,9)
    user.SetWindowPos(h,-1,0,0,0,0,3)
    user.SetForegroundWindow(h)
mutex=ctypes.windll.kernel32.CreateMutexW(None,False,'Local\\AmirBayatiLivePanel')
if ctypes.windll.kernel32.GetLastError()==183:
    if window():pin(window())
    sys.exit()
subprocess.Popen([edge,'--app='+url,'--window-size=465,815'])
shown=False
watched=None
while True:
    server.handle_request()
    now=time.monotonic()
    if now-last_manage<.65:continue
    last_manage=now
    h=window()
    if h and h!=watched:
        watched=h
        shown=True
        subprocess.Popen([sys.executable,str(root/'topmost.py'),str(h)],stderr=log)
        subprocess.Popen([sys.executable,str(root/'placement.py'),str(h)],stderr=log)
        subprocess.Popen([sys.executable,str(root/'taskbar.py'),str(h)],stderr=log)
    if not h and now-last_seen>(5 if shown else 60):break
    try:
        error=''
        capture.update(e)
        if shown and e.bound and not e.native_mode and e.account()[1]:
            ps=e.live()
            pending=e.observe(e.db,ps,e.m,e.save)
            for p in ps.values():
                r=e.attach(p)
                if not p.sl:error='هشدار: پوزیشن بدون استاپ';continue
                if e.journal_key(r) in pending:continue
                try:e.manage(p,r)
                except Exception as ex:error=str(ex)
    except Exception as ex:error=str(ex)
try:memories.drain()
finally:e.m.shutdown()
