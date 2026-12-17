"""ABM1 · numeric model plus reduced comparison rows. Never deserialize executable code."""
import hashlib,json,time
from ml_models import validate,validkey,number,SIZE

LIMIT=1_000_000

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)

def pack(payload):
    checksum=hashlib.sha256(canonical(payload).encode()).hexdigest()
    result=canonical(dict(sha256=checksum,data=payload))
    if len(result)>LIMIT:raise ValueError('File too large')
    return result

def unpack(text,source):
    if not isinstance(text,str) or len(text)>LIMIT:raise ValueError('File too large')
    doc=json.loads(text)
    if not isinstance(doc,dict) or set(doc)!={'data','sha256'}:raise ValueError('ABM1')
    payload=doc['data']
    if not isinstance(payload,dict) or set(payload)!={'schema','source','fit','weights','test','symbol'}:raise ValueError('ABM1')
    if hashlib.sha256(canonical(payload).encode()).hexdigest()!=doc['sha256']:raise ValueError('Checksum mismatch')
    if payload['schema']!='ABM1' or payload['symbol']!='XAUUSD' or payload['source']!=source:raise ValueError('Wrong source or symbol')
    if type(payload['fit'])!=int or not 20<=payload['fit']<=10**9:raise ValueError('Fit count')
    validate(payload['weights'])
    test=payload['test']
    if not isinstance(test,list) or not 10<=len(test)<=500:raise ValueError('Test size')
    for row in test:
        if not isinstance(row,list) or len(row)!=3:raise ValueError('Test row')
        keys,x,y=row
        if not isinstance(keys,list) or not 2<=len(keys)<=3 or not all(map(validkey,keys)):raise ValueError('Feature key')
        if not isinstance(x,list) or len(x)!=SIZE or not all(number(v) and abs(v)<=1 for v in x) or not number(y):raise ValueError('Feature vector')
    return payload

def save_version(db,c,w,report,validation):
    v=max(c.get('serial',0),db.execute('SELECT IFNULL(MAX(id),0) FROM versions').fetchone()[0])+1
    db.execute('INSERT INTO versions VALUES(?,?,?,?)',(v,int(time.time()),canonical(w),canonical(report)))
    db.execute('INSERT INTO validation VALUES(?,?)',(v,canonical(validation)))
    c.update(serial=v,pending=v)
    return v

def export_file(folder,source,version):
    from learning import store
    with store(folder,source) as (db,c):
        if not version or version not in (c['active'],c['pending']):raise ValueError('Select active or pending model')
        row=db.execute('SELECT model,report,rows_json FROM versions JOIN validation USING(id) WHERE id=?',(version,)).fetchone()
        if not row:raise ValueError('Retrain to export this legacy version')
        return pack(dict(schema='ABM1',symbol='XAUUSD',source=source,weights=json.loads(row[0]),
                         fit=json.loads(row[1])['fit'],test=json.loads(row[2])))

def import_file(folder,source,text,expected):
    from learning import store,metrics,model
    payload=unpack(text,source)
    test=[dict(keys=k,x=x,pnl=y,end=i) for i,(k,x,y) in enumerate(payload['test'])]
    w=payload['weights']
    with store(folder,source) as (db,c):
        if c['pending'] or expected!=c['active']:raise ValueError('Resolve the pending model or refresh')
        report=dict(base=c['active'],fit=payload['fit'],test=len(test),engine=w.get('engine','stats'),imported=True,
                    old=metrics(test,model(db,c['active'])),new=metrics(test,w))
        return save_version(db,c,w,report,payload['test'])
