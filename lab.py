"""Run one isolated research job at a time, with a bounded training timeout."""
from concurrent.futures import ThreadPoolExecutor
import ctypes,json,subprocess,sys
from pathlib import Path
from news_ai import read,save

PROFILES={'eco':(450,16),'balanced':(200,12),'fast':(120,5)}
def profile(data):
    name=data.get('profile','balanced')
    if name=='custom':
        quote,signal=data['quote'],data['signal']
        if type(quote)!=int or type(signal)!=int or not 100<=quote<=1000 or not 3<=signal<=18:
            raise ValueError('100–1000 ms / 3–18 s')
    else:quote,signal=PROFILES[name]
    return dict(profile=name,quote=quote,signal=signal)

def worker(args):
    exe=Path(sys.executable).with_name('python.exe')
    proc=subprocess.run([str(exe),'-X','utf8',str(Path(__file__).with_name('research.py'))],
        input=(json.dumps(args)+"\n").encode(),capture_output=True,timeout=120 if "source" in args else 140,check=True,
        creationflags=subprocess.CREATE_NO_WINDOW)
    return json.loads(proc.stdout)

class Lab:
    def __init__(self,root):
        self.path=root/'performance.json'
        self.config=profile(read(self.path))
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.job=self.previous=self.binding=None

    def busy(self):return self.job is not None and not self.job.done()

    def sample(self):
        k=ctypes.windll.kernel32
        mem=(ctypes.c_ulonglong*8)()
        mem[0]=64
        idle,kernel,user=[ctypes.c_ulonglong() for _ in range(3)]
        data={}
        if k.GlobalMemoryStatusEx(ctypes.byref(mem)):
            data.update(ram=100-round(100*mem[2]/mem[1]),freeMB=mem[2]//1048576)
        if k.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user)):
            total=kernel.value+user.value
            if self.previous and total>self.previous[0]:
                data['cpu']=round(100*(1-(idle.value-self.previous[1])/(total-self.previous[0])))
            self.previous=total,idle.value
        return data

    def handle(self,e,data,reviewer):
        op=data['op']
        if op=='labSave':
            config=profile(data)
            save(self.path,config)
            self.config=config
            reviewer.indicator.interval=config['signal']
        if op=='labRun':
            task=data['task']
            provider=data.get('provider')
            if task not in ('report','test','panel','engine','behavior','management'):raise ValueError('task')
            if task in ('panel','engine','behavior','management') and provider not in ('ollama','codex'):raise ValueError('provider')
            if self.busy():raise ValueError('Busy')
            metrics=dict(self.sample(),**self.config)
            ms=data.get('ms')
            if type(ms)==int and 0<=ms<60000:metrics['lastPanelQuoteMs']=ms
            if task=='management':
                if data.get('memory') not in ('journal','market','combined') or type(data.get('version'))!=int:raise ValueError('version')
                metrics.update(memory=data['memory'],version=data['version'])
            self.binding=e.bound
            self.job=self.pool.submit(worker,dict(folder=str(e.storage),task=task,provider=provider,
                                       en=data.get('language')=='en',metrics=metrics))
        result=dict(**self.config,busy=self.busy(),**self.sample())
        if self.job and self.binding==e.bound and not result['busy']:
            try:result['text']=self.job.result()
            except Exception:result['failed']=True
        return result
