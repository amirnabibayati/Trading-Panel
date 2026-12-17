import sys,subprocess,secrets,time
from pathlib import Path
from charts import paths

class Capture:
    def __init__(self):
        self.job=None
        self.pending=None
        self.message=''
        self.revision=0
    def state(self,key):
        if self.pending and (key!=self.pending[0] or time.monotonic()>self.pending[2]):
            self.pending=None
            self.message='عکس موقت کنار گذاشته شد'
        return dict(busy=bool(self.job),pending=bool(self.pending),message=self.message,revision=self.revision)
    def start(self,e,data):
        if self.job:raise ValueError('انتخاب تصویر در حال اجراست')
        mode=data['target']
        if mode=='cancel':
            self.pending=None;self.message='عکس موقت حذف شد';return
        if mode not in ('next','single','group'):raise ValueError('هدف نامعتبر')
        targets=[]
        if mode!='next':
            key=data['id']
            group=e.db[key]['plan'].get('group')
            keys=[key] if not group or mode=='single' else [k for k,r in e.db.items() if r['plan'].get('group')==group]
            slot=data['slot']
            if slot not in (0,1):raise ValueError('جایگاه نامعتبر')
            folder=e.storage
            if mode=='group':
                folder=folder/'progress'
                folder.mkdir(exist_ok=True)
            targets=[paths(folder,k)[slot] for k in keys]
            if mode=='group':targets=[p for p in targets if not p.exists()]
            if not targets:raise ValueError('همه عکس‌ها موجودند. برای تعویض از ژورنال همان پوزیشن استفاده کنید.')
        tmp=e.storage/('capture-'+secrets.token_hex(10)+'.tmp')
        proc=subprocess.Popen([sys.executable,str(Path(__file__).with_name('select_chart.py')),str(tmp)])
        self.job=(proc,tmp,e.bound,targets)
        self.message='محدوده چارت را بکشید. لغو با Esc'
    def update(self,e):
        if not self.job:return
        proc,tmp,key,targets=self.job
        code=proc.poll()
        if code is None:return
        self.job=None
        try:
            if code!=0:
                self.message='لغو شد' if code==2 else 'خطا در برش عکس؛ انتخاب فایل را امتحان کنید'
                return
            if key!=e.bound or e.identity()!=key:raise ValueError('حساب عوض شد')
            raw=tmp.read_bytes()
            if targets:
                for p in targets:self.write(p,raw)
                self.message='عکس میانی گروه ذخیره شد؛ جای عکس خروج نهایی را نمی‌گیرد' if targets[0].parent.name=='progress' else 'عکس در ژورنال معامله ذخیره شد'
            else:
                self.pending=(key,raw,time.monotonic()+1800)
                self.message='عکس قبل برای ورود بعدی آماده است (۳۰ دقیقه)'
            self.revision+=1
        finally:tmp.unlink(missing_ok=True)
    @staticmethod
    def write(p,raw):
        tmp=p.with_suffix('.part')
        tmp.write_bytes(raw)
        tmp.replace(p)
    def enter(self,e,data):
        if self.job:raise ValueError('ابتدا انتخاب عکس را تمام کنید')
        self.state(e.bound)
        before=set(e.db)
        try:e.enter(data)
        finally:
            keys=[k for k in e.db.keys()-before if e.db[k]['plan'].get('group')]
            if keys and self.pending:
                _,raw,_=self.pending
                self.pending=None
                try:
                    first=min(keys,key=lambda k:(e.db[k]['plan'].get('i',0),int(k)))
                    self.write(paths(e.storage,first)[0],raw)
                    self.revision+=1
                    self.message=f'عکس ورود به یک معامله با {len(keys)} پوزیشن پیوست شد'
                except OSError:self.message='ورود انجام شد؛ ذخیره عکس ناقص بود'
