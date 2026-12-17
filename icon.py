import sys,io
sys.path.insert(0,'vendor')
import pypdfium2 as pdf
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
buf=io.BytesIO()
c=Canvas(buf,pagesize=(256,256))
def rect(x,y,w,h,r,color):
 c.setFillColor(HexColor(color));c.roundRect(x,y,w,h,r,fill=1,stroke=0)
rect(5,5,246,246,61,'#D6A75F')
rect(10,10,236,236,56,'#091530')
c.saveState()
p=c.beginPath();p.roundRect(11,11,234,234,55);c.clipPath(p,stroke=0)
c.linearGradient(9,240,246,16,[HexColor('#233553'),HexColor('#0D182F'),HexColor('#050C1B')])
c.restoreState()
def shape(points,color):
    p=c.beginPath();p.moveTo(*points[0])
    for pt in points[1:]:p.lineTo(*pt)
    p.close();c.setFillColor(HexColor(color));c.drawPath(p,stroke=0,fill=1)
gold='#F4C676'
c.setLineWidth(20);c.setStrokeColor(HexColor(gold))
p=c.beginPath();p.moveTo(132,190);p.lineTo(169,190)
p.curveTo(211,190,211,132,169,132)
p.lineTo(144,132);p.lineTo(175,132)
p.curveTo(221,132,221,69,175,69)
p.lineTo(154,69);c.drawPath(p)
shape([(32,59),(90,200),(114,200),(172,59),(145,59),(102,168),(58,59)],'#F6F7F9')
shape([(77,93),(87,115),(126,115),(135,93)],gold)
c.showPage();c.save()
doc=pdf.PdfDocument(buf.getvalue())
im=doc[0].render(scale=4,fill_color=(0,0,0,0)).to_pil().copy()
im.resize((192,192)).save('AB-Monogram.png')
im.save('AB-Monogram.ico',sizes=[(i,i) for i in [16,20,24,32,40,48,64,96,128,256]])
