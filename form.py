import sys
sys.path.insert(0,'vendor')
import arabic_reshaper
from bidi import get_display
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from pypdf import PdfReader,PdfWriter
from pypdf.generic import NameObject,NumberObject,TextStringObject
from journal import values,fields,BytesIO,chart_frame
pdfmetrics.registerFont(TTFont('T',r'C:\Windows\Fonts\tahoma.ttf'))
pdfmetrics.registerFont(TTFont('B',r'C:\Windows\Fonts\tahomabd.ttf'))
navy='#102840'
def pdf(r,mode,language="fa",theme="light"):
    surfaces={'#F1F6F7':'#091827','#DEE9EC':'#142537','#FFFFFF':'#192F43',
              '#DAE6EA':'#07131F','#D7EBEB':'#204858','#E0EFF0':'#20394D',
              '#D9F3E9':'#12443F','#FCE4E3':'#512934'} if theme=='dark' else {}
    inks={navy:'#EEF6FF','#416478':'#B3C9DB','#12676D':'#83E7DA',
          '#135766':'#A1F0E4','#AB3549':'#FFADB6','#087663':'#7CE5BC',
          '#627A8A':'#B6C7D8'} if theme=='dark' else {}
    def surface(color):return HexColor(surfaces.get(color,color))
    def ink(color):return HexColor(inks.get(color,color))
    from ui_text import translator
    tr=translator(language)
    buf=BytesIO();c=Canvas(buf,pagesize=(600,840))
    from trader_profile import trader_name
    trader=trader_name()
    c.setTitle('Trade journal | '+str(r['id']))
    c.setAuthor(trader)
    def box(x,y,w,h,bg):
        c.setFillColor(surface(bg));c.roundRect(x,840-y-h,w,h,7,stroke=0,fill=1)
    def text(x,y,value,size=11,color=navy,font='B',width=155,literal=False):
        raw=str(value) if literal else tr(str(value))
        t=get_display(arabic_reshaper.reshape(raw)) if any('\u0600'<=ch<='\u06ff' for ch in raw) else raw
        c.setFont(font,min(size,size*width/max(1,pdfmetrics.stringWidth(t,font,size))))
        c.setFillColor(ink(color));c.drawCentredString(x,840-y,t)
    def frame(page,title):
        c.setFillColor(surface('#F1F6F7'))
        c.rect(0,0,600,840,fill=1,stroke=0)
        c.setStrokeColor(surface('#DEE9EC'));c.setLineWidth(.38)
        for i in range(-840,620,24):
            c.line(i,0,i+840,840)
        box(18,16,564,70,navy)
        box(34,30,106,42,'#1B4659')
        text(87,46,'معامله',9,'#A9DBD6')
        text(87,64,str(r.get('number') or r['id']).zfill(4),13,'#FFFFFF',width=98)
        text(277,44,'نام معامله‌گر',10,'#A9DBD6')
        text(277,64,trader,14,'#FFFFFF',width=246,literal=True)
        text(491,57,title,17,'#FFFFFF',width=140)
        c.setFillColor(HexColor('#D6A75F'));c.rect(411,771,2,36,stroke=0,fill=1)
        text(60,819,'0%d   /   02'%page,10,'#416478')
        text(300,819,'#'+str(r['id']),9,'#416478')
        text(503,819,'زمان به وقت تهران',9,'#416478')
    frame(1,'ژورنال معاملاتی')
    row=values(r)
    row[8]=round(abs((r['tp']-r['entry'])/(r['entry']-r['sl'])),2) if r['sl'] and r['tp'] and r['entry']!=r['sl'] else '—'
    if 'rr' in r:
        row[8]=r['rr'] if r['rr'] is not None else '—'
        for k in (6,7):
            if row[k] is None:row[k]='چند سطح'
    for y,ids in [(102,[1,2,3,4]),(430,[5,6,7,8]),(510,[9,11,12,13])]:
        for i,k in enumerate(ids):
            x=447-i*143
            tint='#FFFFFF'
            if k in (12,13) and row[13]:
                tint='#D9F3E9' if row[13]>0 else '#FCE4E3'
            box(x,y+2,135,67,'#DAE6EA')
            box(x,y,135,67,tint)
            text(x+67,y+22,fields[k],10,width=125)
            text(x+67,y+48,row[k],12,'#AB3549' if tint=='#FCE4E3' else '#12676D',width=123)
    names=['entry_reason','strategy','psychology','improvements']
    for i,name in enumerate(names):
        x,y,w,h=(18,598,564,194) if i==3 else (398-i*190,189,184,220)
        box(x,y,w,h,'#FFFFFF');box(x,y,w,34,'#D7EBEB')
        text(x+w/2,y+22,fields[14+i],12)
        c.acroForm.textfield(name=name,x=x+6,y=840-y-h+6,width=w-12,height=h-46,fieldFlags='multiline',maxlen=450,fontName="Helvetica-Bold",fontSize=12,borderWidth=0,fillColor=surface('#FFFFFF'),textColor=ink(navy))
    from reportlab.lib.utils import ImageReader
    c.showPage()
    include_photos=r.get('includePhotos',True)
    frame(2,'خلاصه و چارت معامله' if include_photos else 'خلاصه معامله')
    members=r.get('members') or [r]
    box(18,98,564,28,'#1B4659')
    for j,label in enumerate(['شناسه','لات','ورود','حد ضرر','هدف','خروج / جاری','سود و زیان']):
        text(540-j*80,116,label,10,'#FFFFFF',width=74)
    step=min(25,190/len(members)) if include_photos else 44
    y=128
    for i,leg in enumerate(members):
        box(18,y,564,step-1,'#FFFFFF' if i%2==0 else '#E0EFF0')
        for j,key in enumerate(['id','lot','entry','sl','tp','current','pnl']):
            v=leg.get(key)
            color=navy
            if key=='pnl' and v is not None:
                color='#087663' if v>=0 else '#AB3549'
                v=f'{v:+.2f}'
            text(540-j*80,y+step/2+3,v if v is not None else '—',10,color,width=72)
        y+=step
    y+=9
    height=(795-y-10)/2
    pics=r.get('photos') or []
    if not include_photos:
        box(18,y,564,42,'#D7EBEB')
        text(465,y+26,fields[13],12)
        text(135,y+26,row[13],14,'#AB3549' if (row[13] or 0)<0 else '#087663')
    for i,label in enumerate(['قبل از ورود','خروج نهایی'] if include_photos else []):
        box(18,y,564,height,'#FFFFFF')
        box(18,y,564,25,'#D7EBEB')
        text(300,y+17,label,11,'#135766')
        if i<len(pics) and pics[i]:
            framed=chart_frame(pics[i],552,height-35)
            c.drawImage(ImageReader(framed),24,840-y-height+5,552,height-35)
        else:
            text(300,y+height/2+14,'عکسی ثبت نشده است',10,'#627A8A')
        y+=height+10
    c.save()
    writer=PdfWriter(clone_from=PdfReader(BytesIO(buf.getvalue())))
    for a,note in zip(writer.pages[0]['/Annots'],r['notes']):
        obj=a.get_object()
        obj[NameObject('/Q')]=NumberObject(1)
        if note:
            obj[NameObject('/V')]=TextStringObject(note)
            # Embed a shaped Persian appearance while preserving editable Unicode values.
            rect=obj['/Rect']
            width,height=float(rect[2]-rect[0]),float(rect[3]-rect[1])
            stream=BytesIO()
            field=Canvas(stream,pagesize=(width,height))
            field.setFillColor(surface('#FFFFFF'))
            field.rect(0,0,width,height,stroke=0,fill=1)
            field.setFillColor(ink(navy))
            field.setFont('B',12)
            def shape(value):return get_display(arabic_reshaper.reshape(value))
            def fits(value):return pdfmetrics.stringWidth(shape(value),'B',12)<=width-6
            lines=[]
            for paragraph in note.split('\n'):
                line=''
                for word in paragraph.split():
                    candidate=(line+' '+word).strip()
                    if line and not fits(candidate):
                        lines.append(line)
                        line=''
                    if not fits(word):
                        for ch in word:
                            if not fits(line+ch):
                                lines.append(line)
                                line=''
                            line+=ch
                    else:line=(line+' '+word).strip()
                lines.append(line)
            for i,line in enumerate(lines):
                field.drawCentredString(width/2,height-14-16*i,shape(line))
            field.save()
            page=PdfReader(BytesIO(stream.getvalue())).pages[0]
            appearance=obj['/AP']['/N']
            from pypdf.generic import DecodedStreamObject
            normal=DecodedStreamObject()
            normal.update({NameObject(k):appearance[k] for k in ('/Type','/Subtype','/BBox')})
            normal[NameObject('/Resources')]=page['/Resources'].clone(writer)
            normal.set_data(page.get_contents().get_data())
            obj['/AP'][NameObject('/N')]=writer._add_object(normal)
    writer.set_need_appearances_writer(False)
    out=BytesIO();writer.write(out);return out.getvalue()
if __name__=='__main__':
    import pypdfium2 as lib
    from journal import excel
    from pathlib import Path
    row=dict(id='01',time=1797429600,entry=3000,sl=2996,tp=3010,lot=.01,buy=True,symbol='XAUUSD.std',session='لندن',current=3010,duration=25,result='سود',pnl=10,notes=['']*4)
    from PIL import Image,ImageDraw
    from random import Random
    def chart(count):
        img=Image.new('RGB',(920 if count==56 else 1160,485),'#101F32')
        d=ImageDraw.Draw(img);rng=Random(76)
        for x in range(0,1160,58):d.line((x,0,x,485),'#203449')
        for y in range(42,485,50):d.line((0,y,1160,y),'#203449')
        d.text((24,12),'XAUUSD    /    M5     +     SAMPLE CHART',fill='white',font_size=19)
        y=365
        for i in range(count):
            x=22+11*i
            z=y+rng.randint(-23,19)
            color='#38D4B5' if z<y else '#EF7C77'
            d.line((x,min(y,z)-9,x,max(y,z)+8),color,2)
            d.rectangle((x-3,min(y,z),x+3,max(y,z)),color)
            y=z
        buf=BytesIO();img.save(buf,'PNG');return buf.getvalue()
    legs=[dict(row,id=str(1001+i),tp=3005+i*5,current=3005+i*5,pnl=5+i*5) for i in range(3)]
    row.update(members=legs,photos=[chart(56),chart(101)],lot=.03,pnl=30,current=3015,tp=None,rr=2.5)
    row['notes']=['بازگشت قیمت به سطح حمایت','شکست و پولبک','آرام و پایبند به برنامه','برای ورود بعدی منتظر بسته شدن کندل بمانم.']
    raw=pdf(row,'SAMPLE')
    Path('Journal-Sample.pdf').write_bytes(raw)
    Path('Journal-Sample.xlsx').write_bytes(excel([row]))
    reader=PdfReader(BytesIO(raw))
    assert len(reader.get_fields())==4 and len(reader.pages[0]['/Annots'])==4
    assert len(reader.pages)==2 and len(reader.pages[1].images)==2
    for lang in ('fa','en'):
        for count in (1,4,10):
            data=dict(row,members=(legs*4)[:count],photos=row['photos'][:count%3])
            assert len(PdfReader(BytesIO(pdf(data,'TEST',lang))).pages)==2
    dark=pdf(row,'SAMPLE',theme='dark')
    Path('Journal-Dark.pdf').write_bytes(dark)
    assert len(PdfReader(BytesIO(dark)).get_fields())==4
    sample=lib.PdfDocument(dark);sample.init_forms()
    for i in range(2):sample[i].render(scale=.68).to_pil().save(f'dark-{i+1}.png')
    row['notes'][0]='آزمون فارسی'
    assert PdfReader(BytesIO(pdf(row,'TEST'))).get_fields()['entry_reason']['/V']==row['notes'][0]
    doc=lib.PdfDocument(raw);doc.init_forms();doc[0].render(scale=.86).to_pil().save('preview.png')

    doc[1].render(scale=.86).to_pil().save('preview2.png')
