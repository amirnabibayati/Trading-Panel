"""Per-account journal and automatic Excel snapshot, independent of UI filters."""
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
import os,time
from trader_profile import trader_name
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from journal import cell,band,setup,fields,values,navy,orange
TEHRAN=ZoneInfo('Asia/Tehran')
def stamp(t):
    return datetime.fromtimestamp(t,TEHRAN).strftime('%Y-%m-%d %H:%M:%S') if t else ''
def session(t):
    names=[]
    for zone,hour,name in [('Asia/Tokyo',9,'توکیو'),('Europe/London',8,'لندن'),('America/New_York',8,'نیویورک')]:
        local=datetime.fromtimestamp(t,ZoneInfo(zone))
        if local.weekday()<5 and hour<=local.hour<hour+9:names.append(name)
    return ' + '.join(names) or 'خارج از سشن'
def enrich(r,symbol):
    end=r.get('end')
    r.update(symbol=r.get('symbol') or symbol,session=session(r['time']),
             duration=max(0,int(((end or time.time())-r['time'])//60)),
             result='باز' if not end else 'سود' if r['pnl']>0 else 'ضرر' if r['pnl']<0 else 'سربه‌سر')
    return r
def sheet(book,title,headers,widths,caption):
    w=book.create_sheet(title)
    setup(w)
    w.page_setup.orientation='landscape';w.page_setup.fitToHeight=0
    w.freeze_panes='C4'
    band(w,1,1,len(headers),caption,navy,'FFFFFF',15)
    band(w,2,1,len(headers),'زمان تهران  •  مبالغ به دلار آمریکا  •  نتیجه معاملات باز شامل سود و زیان شناور است','FFECD7',navy,10)
    for i,height in enumerate((34,26,34),1):w.row_dimensions[i].height=height
    for j,(label,width) in enumerate(zip(headers,widths),1):
        cell(w,3,j,label,orange,'FFFFFF',True)
        w.column_dimensions[get_column_letter(j)].width=width
    return w
def append(w,data,profit):
    i=w.max_row+1
    w.row_dimensions[i].height=44
    for j,value in enumerate(data,1):
        bg='F1F6FC' if i%2==0 else 'FFFFFF'
        if j==profit and value is not None:bg='DCF7E8' if value>0 else 'FFE4E6' if value<0 else bg
        c=cell(w,i,j,value,bg,navy,j==1)
        if j==profit:c.number_format='#,##0.00;[Red](#,##0.00);0.00'
def build(groups,mode):
    wb=Workbook()
    wb.remove(wb.active)
    kind='DEMO' if mode==0 else 'LIVE'
    a=sheet(wb,'دفتر معاملات',['شماره معامله','شناسه‌های MT5','اولین ورود','خروج نهایی','نماد','جهت','سشن','تعداد','لات کل','وضعیت','سود و زیان کل','مدت (دقیقه)',*fields[14:]],
        [16,36,25,25,19,12,22,10,12,14,18,16,42,38,38,42],f'{trader_name()}   •   {kind}   |   دفتر کل معاملات   •   '+stamp(time.time()))
    b=sheet(wb,'پوزیشن‌ها',['شماره معامله','شناسه MT5','نماد','جهت','زمان ورود','زمان خروج','لات','ورود','حد ضرر اولیه','هدف اولیه','قیمت جاری یا خروج','سود و زیان'],
        [16,22,19,12,25,25,13,16,18,18,21,17],'جزئیات اجرای هر معامله   |   '+kind+'   •   '+trader_name())
    log=sheet(wb,'رویدادها',['شماره','پوزیشن','زمان','رویداد','SL قبلی','TP قبلی','لات قبلی','SL جدید','TP جدید','لات جدید'],
              [15,22,25,30,16,16,16,16,16,16],'تاریخچه تغییرات')
    for r in sorted(groups,key=lambda g:g['number']):
        for ev in r.get('events',[]):
            append(log,[r['number'],ev['ticket'],stamp(ev['at']),ev['kind'],*ev['before'],*ev['after']],0)
        side='خرید' if r['buy'] else 'فروش'
        members=r['members']
        append(a,[r['number'],'، '.join(p['id'] for p in members),stamp(r['time']),stamp(r.get('end')),r['symbol'],side,r['session'],len(members),r['lot'],r['result'],r['pnl'],r['duration'],*r['notes']],11)
        for p in members:
            append(b,[r['number'],p['id'],r['symbol'],side,stamp(p.get('time') or r['time']),stamp(p.get('end')),p['lot'],p['entry'],p['sl'],p['tp'],p['current'],p['pnl']],12)
    for w in wb:w.auto_filter.ref=f'A3:{get_column_letter(w.max_column)}{w.max_row}'
    buf=BytesIO();wb.save(buf);return buf.getvalue()
def write(folder,groups,mode):
    raw=build(groups,mode)
    dest=Path(folder)/'Trading-History.xlsx'
    with NamedTemporaryFile(dir=folder,suffix='.tmp',delete=False) as f:
        f.write(raw)
    try:os.replace(f.name,dest)
    finally:Path(f.name).unlink(missing_ok=True)
    return dest
class Archive:
    def __init__(self):
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.job=None;self.last=None;self.retry=0;self.issue=''
    def update(self,folder,groups,mode,complete=True):
        if self.job:
            if not self.job.done():return 'در حال ذخیره اکسل'
            try:self.job.result();self.issue=''
            except Exception:
                self.issue='اکسل ذخیره نشد؛ اگر فایل باز است آن را ببندید. تلاش مجدد خودکار است.'
                self.last=None;self.retry=time.monotonic()+10
            self.job=None
        if not complete:return 'در انتظار تکمیل سابقه از متاتریدر'
        if not groups:return 'هنوز ورودی ثبت نشده است'
        signature=(str(folder),trader_name(),tuple((r['number'],r['time'],next((i for i in range(len(r.get('events',[]))-1,-1,-1) if r['events'][i]['kind']!='Panel automation'),-1),r['left'],r.get('end'),tuple(r['notes']),r['count'],r['pnl'] if r.get('end') else int(time.time()/60)) for r in groups))
        if self.last!=signature and time.monotonic()>=self.retry:
            self.last=signature
            self.job=self.pool.submit(write,folder,deepcopy(groups),mode)
            return 'در حال ذخیره اکسل'
        return self.issue or 'آرشیو اکسل ذخیره شد'
