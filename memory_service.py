"""Lightweight collection on a serial background queue. Training uses the lab subprocess."""
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from learning import collect,status,due,score,SOURCES
from news_ai import now
from lab import worker

class Memories:
    def __init__(self):
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.pending=None
        self.last={}
        self.messages={}
        self.context={}
        self.signals={}
        self.last_check=0
        self.observed={}
        self.error=False
        self.job=None
        self.checked={}
        self.turn=0
        self.quotes={}
        self.tick_ms={}
        self.retry_points={}

    def quote(self,folder,ms,bid,ask):
        if not ms or ms<=self.tick_ms.get(folder,0) or not ask>=bid>0:return
        self.tick_ms[folder]=ms
        if folder not in self.quotes:self.quotes[folder]=deque(maxlen=256)
        self.quotes[folder].append((ms,bid,ask))

    def drain(self):
        if self.pending:self.pending.result(timeout=5)
        for folder in set(self.quotes)|set(self.retry_points):
            points=self.retry_points.get(folder,[])+list(self.quotes.get(folder,()))
            if points:collect(folder,[],None,points=points)
        self.retry_points.clear()
        self.quotes.clear()

    def idle(self):
        return not self.pending or self.pending.done()

    def flush(self):
        self.drain()
        self.tick_ms.clear()
        self.quotes.clear()
        self.job=None
        self.checked.clear()
        self.observed.clear()
        self.last.clear()
        self.context.clear()
        self.signals.clear()
        self.messages.clear()
        self.error=False

    def note(self,folder,r,virtual=False):
        if not r:return
        if self.observed.get(folder)==r['id']:return
        self.observed[folder]=r['id']
        self.context[folder]=r
        if virtual and r['state']=='aligned':self.signals[folder]=r

    def review(self,folder,result):
        if result.get('result'):
            r=dict(result['result'])
            self.note(folder,r)
            try:r['learned']=score(folder,r)
            except Exception:self.error=True
            return dict(result,result=r)
        return result

    def record(self,e,state,lab,free):
        folder=e.storage
        self.quote(folder,state['tickMs'],state['bid'],state['ask'])
        if not self.idle():return
        groups=[]
        changes={}
        for g in state['groups']:
            key=(folder,g['number'])
            version=(g.get('end'),g['pnl'],len(g.get('events',[])),g['count'])
            if self.last.get(key)!=version:
                groups.append(g)
                changes[key]=version
        tick=(state['tickMs']//1000,state['bid'],state['ask'])
        signal=self.signals.pop(folder,None)
        points=(self.retry_points.pop(folder,[])+list(self.quotes.pop(folder,())))[-256:]
        self.pending=self.pool.submit(self.write,folder,deepcopy(groups),tick,signal,self.context.get(folder),changes,points)
        if self.job and self.job.done():
            try:self.messages[self.training]=self.job.result()
            except Exception:self.messages[self.training]='failed'
            self.job=None
        if time.monotonic()<self.last_check or lab.busy() or not free:return
        self.last_check=time.monotonic()+60
        if any(not r.get('end') for r in state['rows']):return
        if e.m.positions_total()!=0:return
        sample=lab.sample()
        if sample.get('cpu',0)>80 or sample.get('freeMB',1000)<500:return
        for source in SOURCES[self.turn:]+SOURCES[:self.turn]:
            c=status(folder,source)
            if due(c,c['total'],now()):
                self.turn=(SOURCES.index(source)+1)%len(SOURCES)
                self.start(folder,source,lab,True)
                break

    def write(self,folder,groups,tick,signal,context,changes,points):
        try:
            collect(folder,groups,tick,signal,context,points)
            self.last.update(changes)
            self.error=False
        except Exception:
            self.retry_points[folder]=points
            self.error=True

    def start(self,folder,source,lab,auto=False):
        if lab.busy() or self.job and not self.job.done():raise ValueError('Busy')
        self.training=(folder,source)
        self.messages.pop(self.training,None)
        lab.binding=None
        lab.job=self.job=lab.pool.submit(worker,dict(folder=str(folder),source=source,automatic=auto))

    def handle(self,e,data,lab,free):
        folder=e.storage
        source=data['source']
        data=dict(data,_clock=self.tick_ms.get(folder))
        action=data.get('action','status')
        if source not in SOURCES:raise ValueError('source')
        if action=='train':
            if not free:raise ValueError('Busy')
            self.start(folder,source,lab)
            action='status'
        if action!='status' and lab.busy():raise ValueError('Busy')
        key=(folder,source)
        if action=='export':
            from model_package import export_file
            return dict(package=export_file(folder,source,data['version']))
        if action=='import':
            from model_package import import_file
            import_file(folder,source,data['package'],data['active'])
            self.checked.pop(key,None)
            self.messages.pop(key,None)
            return status(folder,source)
        if action=='compare':
            result=status(folder,source)
            if result['pending'] and result['pending']==result['last']:
                self.checked[key]=result['pending']
        else:
            if action=='accept' and (key not in self.checked or self.checked[key]!=data.get('compared')):
                raise ValueError('Compare first')
            result=status(folder,source,action,data)
            if action in ('accept','reject','rollback','restore','prune'):
                self.checked.pop(key,None)
                self.messages.pop(key,None)
        return dict(result,source=source,busy=lab.busy(),issue=self.error,
                    message=self.messages.get((folder,source)) if action=='status' else None)
