from capture import Capture
from charts import photos,paths,charts
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
from io import BytesIO
from form import pdf,PdfReader
from journal import excel
from zipfile import ZipFile
from time import monotonic
def jpg(color):
    data=BytesIO()
    Image.new('RGB',(800,410),color).save(data,'JPEG')
    return data.getvalue()
with TemporaryDirectory() as folder:
    first,second=jpg('navy'),jpg('gold')
    e=SimpleNamespace(storage=Path(folder),db={},bound='demo',identity=lambda:'demo')
    e.enter=lambda _: e.db.update({str(i):dict(plan=dict(group='abc')) for i in range(3)})
    c=Capture()
    c.pending=('demo',first,monotonic()+10)
    c.enter(e,{})
    assert not c.pending and photos(e.storage,'0')==[first,None] and not paths(e.storage,'1')[0].exists()
    (e.storage/'progress').mkdir()
    paths(e.storage/'progress','2')[1].write_bytes(first)
    with patch('capture.subprocess.Popen') as proc:
        proc.return_value.poll.return_value=0
        c.start(e,dict(target='group',id='0',slot=1))
        c.job[1].write_bytes(second)
        c.update(e)
    assert photos(e.storage/'progress','2')[1]==first
    assert photos(e.storage/'progress','1')[1]==second
    assert photos(e.storage,'0')==[first,None]
    paths(e.storage,'0')[1].write_bytes(second)
    row=dict(id='01',time=1797429600,entry=3000,sl=2996,tp=3010,lot=.01,buy=True,symbol='XAUUSD.std',session='London',current=3010,duration=25,result='profit',pnl=10,notes=['']*4,photos=photos(e.storage,'0'))
    reader=PdfReader(BytesIO(pdf(row,'TEST')))
    assert len(reader.pages)==2 and len(reader.get_fields())==4 and len(reader.pages[1].images)==2
    with ZipFile(BytesIO(excel([row]))) as z:
        assert len([n for n in z.namelist() if n.startswith('xl/media/')])==2
    print('PASS: 3 legs, existing photo preserved, PDF 2 pages / 4 fields, XLSX 2 pictures')
    from groups import grouped,ensure_exit
    from openpyxl import load_workbook
    groups=[]
    records={}
    for n in range(1,5):
        for i in range(n):
            key=str(100*n+i)
            records[key]=dict(row,id=key,plan={'i':i,'group':str(n)},time=row['time']+i,tp=3005+5*i,pnl=3-i)
        items=grouped(list(reversed(records.values())),records,e.storage)
        assert len(items)==n
        group=next(g for g in items if g['id']==str(n*100))
        assert group['count']==n and group['lot']==n*.01 and group['left']==n
        e.db=records
        for i in reversed(range(n)):
            try:ensure_exit(e,str(n*100))
            except ValueError:pass
            else:raise AssertionError('premature exit')
            records[str(n*100+i)]['end']=row['time']+100-i
            group=next(g for g in grouped(list(records.values()),records,e.storage) if g['id']==str(n*100))
            assert bool(group['end'])==(i==0)
        ensure_exit(e,str(n*100))
        assert group['end']==row['time']+100 and group['pnl']==sum(3-i for i in range(n))
        groups.append(group)
    book=load_workbook(BytesIO(excel(groups)))
    assert book.worksheets[0].max_row==7 and len(book.sheetnames)==9
    for g in groups:
        doc=PdfReader(BytesIO(pdf(g,'TEST')))
        assert len(doc.get_fields())==4 and len(doc.pages[-1].images)==2
    assert len(grouped(list(records.values())[:-1],records,e.storage))==3
    print('PASS: 1 to 4 legs, reverse exits, unresolved history, four grouped Excel rows, two photos per PDF')
