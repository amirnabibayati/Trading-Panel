"""Versioned panel preferences. No credentials, account selection or live trade state."""
import json,math,os
from datetime import date
from tempfile import NamedTemporaryFile

def validate(data):
    def require(ok):
        if not ok:raise ValueError('تنظیمات نامعتبر است؛ مقدارها را بررسی کنید')
    require(type(data) is dict and data.get('version')==1)
    n=data.get('n')
    require(type(n) is int and 1<=n<=10)
    options={'mode':(0,1),'dist':(0,1),'period':('today','launch','week','seven','custom','all'),'method':('Fixed','Step','R multiple')}
    for k,choices in options.items():
        require(type(data.get(k))==type(choices[0]) and data[k] in choices)
    for k in ('startDay','endDay'):
        v=data.get(k)
        require(type(v) is str and (not v or date.fromisoformat(v).isoformat()==v))
    flags={'guard','voice','auto'}|{f'a{i}' for i in range(1,n+1)}
    for k in flags:require(type(data.get(k)) is bool)
    numbers={'size','mins','be','step','lock','pip','gap','release','cap'}|{f'{k}{i}' for k in 'st' for i in range(1,n+1)}
    for k in numbers:
        v=data.get(k)
        require(type(v) in (float,int) and math.isfinite(v) and (v>=0 if k=='mins' else v>0))
    require(data['be']<1 and 1<=data['release']<=99)
    require(set(data)==numbers|flags|set(options)|{'startDay','endDay','version','n'})
    return data

def load(folder):
    file=folder/'settings.json'
    if not file.exists():return None
    return validate(json.loads(file.read_text('utf8')))

def save(folder,data):
    raw=json.dumps(validate(data),ensure_ascii=False,indent=2)
    with NamedTemporaryFile(dir=folder,mode='w',encoding='utf8',delete=False) as f:
        f.write(raw)
    try:os.replace(f.name,folder/'settings.json')
    finally:os.unlink(f.name) if os.path.exists(f.name) else None
