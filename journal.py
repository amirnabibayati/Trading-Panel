from datetime import datetime,timezone,timedelta
from io import BytesIO
from trader_profile import trader_name
from openpyxl import Workbook
from openpyxl.styles import PatternFill,Font,Alignment,Border,Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins
navy='10253F'
orange='EE811D'
fields=['شناسه','تاریخ و ساعت تهران','نماد','جهت','سشن','ورود','حد ضرر اولیه','هدف اولیه','نسبت پاداش به ریسک','لات','آخرین قیمت / خروج','مدت (دقیقه)','نتیجه','سود و زیان (دلار)','دلیل ورود','استراتژی','احساسات و ذهنیت','برنامه بهبود']
def values(r):
    date=datetime.fromtimestamp(r['time'],timezone(timedelta(hours=3,minutes=30)))
    return [r['id'],date.strftime('%Y-%m-%d %H:%M'),r.get('symbol',''),('خرید' if r.get('buy') else 'فروش') if r['id'] else '',r.get('session',''),r['entry'],r['sl'],r['tp'],None,r['lot'],r.get('current'),r.get('duration'),r.get('result'),r.get('pnl'),*r['notes']]
def cell(ws,row,col,val,bg='FFFFFF',fg=navy,bold=False,size=11,formula=False):
    c=ws.cell(row,col,val)
    if isinstance(val,str) and not formula:c.data_type='s'
    c.fill=PatternFill('solid',fgColor=bg)
    c.font=Font(name='Tahoma',size=size,color=fg,bold=bold)
    c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True,readingOrder=2)
    c.border=Border(bottom=Side(style='thin',color='D6DFEA'))
    return c
def band(w,row,x,y,val,bg=navy,fg='FFFFFF',size=12):
    w.merge_cells(start_row=row,end_row=row,start_column=x,end_column=y)
    cell(w,row,x,val,bg,fg,True,size)
def setup(w):
    w.sheet_view.rightToLeft=True
    w.sheet_view.showGridLines=False
    w.sheet_properties.pageSetUpPr.fitToPage=True
    w.page_setup.paperSize=w.PAPERSIZE_A4
    w.page_setup.fitToWidth=1
    w.page_setup.fitToHeight=1
    w.page_margins=PageMargins(left=.3,right=.3,top=.4,bottom=.4,header=.1,footer=.1)
def chart_frame(data,width,height):
    """Center the complete chart on a consistent matte without changing the saved crop."""
    from PIL import Image,ImageOps
    with Image.open(BytesIO(data)) as original:
        image=ImageOps.exif_transpose(original).convert('RGB')
        scale=min(4,max(2,min(image.width/width,image.height/height)))
        size=(round(width*scale),round(height*scale))
        framed=ImageOps.pad(image,size,method=Image.Resampling.LANCZOS,color='#102840')
        out=BytesIO()
        framed.save(out,'PNG')
        out.seek(0)
        return out

def excel(records,language="fa",theme="light"):
    name=trader_name()
    wb=Workbook()
    w=wb.active;w.title='معاملات'
    setup(w)
    w.page_setup.orientation='landscape';w.page_setup.fitToHeight=0
    w.freeze_panes='C4'
    w.row_dimensions[1].height=36
    band(w,1,1,18,'ژورنال معاملاتی  |  '+name,size=16)
    band(w,2,1,18,'مبالغ به دلار • سود و زیان معاملات باز شناور است • زمان‌ها به وقت تهران', 'FFF0DD',navy)
    w.row_dimensions[2].height=26
    for j,key in enumerate(fields,1):
        cell(w,3,j,key,orange,'FFFFFF',True)
        w.column_dimensions[get_column_letter(j)].width=38 if j>14 else 24 if j in (2,5,9) else 17
    w.row_dimensions[3].height=38
    for i,r in enumerate(records,4):
        row=values(r)
        if r.get('number'):row[0]=str(r['number']).zfill(4)+' / MT5 '+r['id']
        w.row_dimensions[i].height=68
        for j,value in enumerate(row,1):
            if j in (7,8) and value is None and r.get('count',0)>1:value='چند سطح'
            if j==9 and r.get('count',0)>1:value=r.get('rr')
            elif j==9:value=f'=IF(OR(COUNT(F{i}:H{i})<3,G{i}=0,H{i}=0,F{i}=G{i}),"",ROUND(ABS((H{i}-F{i})/(F{i}-G{i})),2))'
            cell(w,i,j,value,'F1F6FC' if i%2==0 else 'FFFFFF','195CAF' if j>14 else navy,bold=j>14,size=13 if j>14 else 11,formula=j==9)
        page=wb.create_sheet('معامله '+(str(r['id']) or 'نمونه'))
        setup(page)
        for j in range(1,13):page.column_dimensions[get_column_letter(j)].width=7.6
        for k in range(1,20):page.row_dimensions[k].height=29
        band(page,1,1,12,'ژورنال معاملاتی     |     معامله '+str(row[0])+'   |   '+name,size=15)
        page.row_dimensions[1].height=44
        def block(k,x,y,j):
            band(page,k,x,y,fields[j-1],'FFE9D1',navy)
            page.merge_cells(start_row=k+1,end_row=k+1,start_column=x,end_column=y)
            ref=f"'معاملات'!{get_column_letter(j)}{i}"
            cell(page,k+1,x,f'=IF(ISBLANK({ref}),"",{ref})','F5F8FC',navy,bold=j>=15,size=13 if j>=15 else 11,formula=True)
        for j in range(4):block(2,1+3*j,3+3*j,[2,3,4,5][j])
        for j in range(3):block(5,1+4*j,4+4*j,15+j)
        page.row_dimensions[6].height=145
        for j in range(8):block(8+3*(j//4),1+3*(j%4),3+3*(j%4),[6,7,8,9,10,12,13,14][j])
        block(14,1,12,18);page.row_dimensions[15].height=110
        band(page,17,1,12,'زمان به وقت تهران',navy,'FFFFFF',10)
        if len(r.get('members',[]))>1:
            for n,title in enumerate(['پوزیشن','لات','ورود','ضرر / هدف','خروج / جاری','سود و زیان']):
                band(page,18,n*2+1,n*2+2,title,navy,'FFFFFF',9)
            for k,leg in enumerate(r['members'],19):
                for n,val in enumerate([leg['id'],leg['lot'],leg['entry'],str(leg['sl'])+' / '+str(leg['tp']),leg['current'],leg['pnl']]):
                    band(page,k,n*2+1,n*2+2,val,'EFF4FA',navy,9)
        if any(r.get('photos',[])):
            from openpyxl.drawing.image import Image
            chart=wb.create_sheet('چارت '+str(r['id']))
            setup(chart)
            chart.sheet_view.rightToLeft=False
            chart.column_dimensions['A'].width=110
            for n,pic in enumerate(r['photos']):
                k=1+2*n
                cell(chart,k,1,['قبل از ورود','خروج نهایی'][n]+'   |   '+str(r['id'])+'   |   '+name,navy,'FFFFFF',True,14)
                chart.row_dimensions[k].height=32
                chart.row_dimensions[k+1].height=340
                if pic:
                    img=Image(chart_frame(pic,750,440))
                    img.width,img.height=750,440
                    chart.add_image(img,'A'+str(k+1))
    w.auto_filter.ref=f'A3:R{max(4,len(records)+3)}'
    if language=='en':
        from ui_text import translator
        tr=translator(language)
        for sheet in wb:
            sheet.sheet_view.rightToLeft=False
            sheet.title=tr(sheet.title)
            for cells in sheet:
                for c in cells:
                    if not isinstance(c.value,str):continue
                    if c.data_type=='f':
                        c.value=c.value.replace("'معاملات'!","'Trades'!")
                    elif not (sheet is w and c.row>=4 and c.column>=15):
                        c.value=tr(c.value[:-len(name)])+name if c.value.endswith("   |   "+name) or (c.row==1 and c.value.endswith(name)) else tr(c.value)
    if theme=='dark':
        from copy import copy
        fills={navy:'102840',orange:'236171','FFE9D1':'204858','FFF0DD':'204858',
               'FFFFFF':'192F43','F1F6FC':'20394D'}
        for sheet in wb:
            for cells in sheet:
                for c in cells:
                    if c.__class__.__name__=='MergedCell':continue
                    bg=c.fill.fgColor.rgb
                    c.fill=PatternFill('solid',fgColor=fills.get(str(bg)[-6:],'142537'))
                    font=copy(c.font)
                    font.color='83E7DA' if font.color and font.color.rgb=='00195CAF' else 'EEF6FF'
                    c.font=font
                    c.border=Border(bottom=Side(style='thin',color='294459'))
    buf=BytesIO();wb.save(buf);return buf.getvalue()
if __name__=='__main__':
    from openpyxl import load_workbook
    raw=excel([dict(id='',time=datetime.now().timestamp(),entry=None,sl=None,tp=None,lot=None,notes=['']*4)])
    book=load_workbook(BytesIO(raw))
    assert len(book.worksheets)==2 and book.worksheets[0]['I4'].data_type=='f'
    print("Workbook structure OK")

