from archive import Archive
from groups import numbers
from tempfile import TemporaryDirectory
from pathlib import Path
from openpyxl import load_workbook
db={'1':dict(plan={'group':'a'},id='1',number=6),'2':dict(plan={'group':'a'},id='2'),'3':dict(plan={'group':'b'},id='3')}
assert numbers(db)=={'a':6,'b':7}
g={'number':6,'members':[dict(id='1',lot=.01,entry=10,sl=8,tp=13,current=11,pnl=1)],'left':1,'count':1,'lot':.01,'buy':True,'symbol':'test','time':1000,'session':'test','result':'open','duration':1,'pnl':1,'notes':['']*4}
with TemporaryDirectory() as d:
 a=Archive()
 a.update(d,[g],0);a.job.result()
 g['events']=[dict(at=1500,ticket='1',kind='External',before=[8,13,.01],after=[9,14,.01])]
 g.update(left=0,end=2000,pnl=3);g['notes'][0]='saved'
 a.update(d,[g],0);a.job.result()
 w=load_workbook(Path(d)/'Trading-History.xlsx').worksheets[0]

 assert w.parent['رویدادها']['D4'].value=='External' and w.parent['رویدادها']['H4'].value==9
 assert w['M4'].value=='saved' and w['K4'].value==3 and w['A4'].value==6
 print('PASS archive save, update, reload and serials')
