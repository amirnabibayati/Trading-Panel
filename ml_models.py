"""Train only in a worker. Inference uses bounded, data-only JSON without sklearn or pickle."""
import math,os,re,sys
from pathlib import Path
from datetime import datetime,timezone

ENGINES=('stats','sklearn','lightgbm','river')
FRAMES=('M1','M3','M5','M15','M30','H1','H4')
SIZE=8+len(FRAMES)

def inputs(start,data):
    ctx=data.get('context') or {}
    frames=ctx.get('frames',{})
    f=frames.get(ctx.get('base'),{})
    slot=datetime.fromtimestamp(start,timezone.utc).hour//6
    return [int(data['side']),slot/3,float(bool(f)),f.get('direction',0),f.get('rsi',50)/100,
            min(1,f.get('atr',0)/20),min(1,ctx.get('spread',0)/5),
            float(bool(ctx.get('near'))),*[frames.get(k,{}).get('direction',0) for k in FRAMES]]

def fit(engine,rows):
    if engine=='stats':
        weights={}
        for row in rows:
            for k in row['keys']:
                b=weights.setdefault(k,[0,0])
                b[0]+=row['pnl']
                b[1]+=1
        return weights
    for name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
        os.environ[name]='1'
    deps=str(Path(__file__).resolve().parent/'.ml')
    if deps not in sys.path:sys.path.insert(0,deps)
    x=[r['x'] for r in rows]
    y=[r['pnl'] for r in rows]
    if engine=='sklearn':
        from sklearn.ensemble import RandomForestRegressor
        reg=RandomForestRegressor(n_estimators=24,max_depth=4,min_samples_leaf=5,n_jobs=1,random_state=42)
        reg.fit(x,y)
        def node(tree,i):
            if tree.children_left[i]<0:return float(tree.value[i,0,0])
            return [int(tree.feature[i]),float(tree.threshold[i]),node(tree,tree.children_left[i]),node(tree,tree.children_right[i])]
        weights=dict(engine=engine,trees=[node(est.tree_,0) for est in reg.estimators_])
        expected=reg.predict(x[:100])
    elif engine=='lightgbm':
        import lightgbm as gb
        import numpy as np
        model=gb.train(dict(objective='regression',num_threads=1,verbosity=-1,seed=42,force_col_wise=True,
                            num_leaves=12,max_depth=4,min_data_in_leaf=5,learning_rate=.08),
                       gb.Dataset(np.asarray(x,dtype=float),label=y),num_boost_round=32)
        def node(tree):
            if 'leaf_value' in tree:return tree['leaf_value']
            if tree['decision_type']!='<=':raise ValueError('unsupported split')
            return [tree['split_feature'],tree['threshold'],node(tree['left_child']),node(tree['right_child'])]
        weights=dict(engine=engine,trees=[node(t['tree_structure']) for t in model.dump_model()['tree_info']])
        expected=model.predict(np.asarray(x[:100],dtype=float),num_threads=1)
    elif engine=='river':
        from river import linear_model,optim
        reg=linear_model.LinearRegression(optimizer=optim.SGD(.01),l2=.001)
        for vector,value in zip(x,y):reg.learn_one(dict(enumerate(vector)),value)
        weights=dict(engine=engine,bias=float(reg.intercept),coef=[float(reg.weights.get(i,0)) for i in range(SIZE)])
        expected=[reg.predict_one(dict(enumerate(row))) for row in x[:100]]
    else:raise ValueError('engine')
    validate(weights)
    if any(not math.isclose(predict(weights,row),float(v),abs_tol=1e-5,rel_tol=1e-6) for row,v in zip(x,expected)):
        raise ValueError('model conversion mismatch')
    return weights

def predict(w,x):
    if w['engine']=='river':return w['bias']+sum(a*b for a,b in zip(w['coef'],x))
    forest=w['engine']=='sklearn'
    if forest:
        from struct import pack,unpack
        x=unpack('15f',pack('15f',*x))
    total=0.
    for tree in w['trees']:
        while isinstance(tree,list):
            i,cut,left,right=tree
            tree=left if x[i]<=cut else right
        total+=tree
    return total/len(w['trees']) if forest else total

def number(v):
    return type(v) in (float,int) and abs(v)<=1e12 and math.isfinite(v)

def validkey(k):
    return isinstance(k,str) and re.fullmatch(r'-?1(?::(?:[0-3]|M[135]:-?[01]:[0-5]))?',k)

def validate(w):
    if not isinstance(w,dict) or not w:raise ValueError('empty model')
    engine=w.get('engine','stats')
    if engine=='stats':
        if len(w)>200:raise ValueError('size')
        for k,b in w.items():
            if not validkey(k) or not isinstance(b,list) or len(b)!=2 or not number(b[0]) or type(b[1])!=int or not 1<=b[1]<=10**9:
                raise ValueError('statistics')
    elif engine=='river':
        if set(w)!={'engine','bias','coef'} or not number(w['bias']) or not isinstance(w['coef'],list) or len(w['coef'])!=SIZE or not all(map(number,w['coef'])):
            raise ValueError('linear')
    elif engine in ('sklearn','lightgbm'):
        def check(n,depth):
            if number(n):return
            if depth>=4 or not isinstance(n,list) or len(n)!=4 or type(n[0])!=int or not 0<=n[0]<SIZE or not number(n[1]):raise ValueError('tree')
            check(n[2],depth+1)
            check(n[3],depth+1)
        if set(w)!={'engine','trees'} or not isinstance(w['trees'],list) or not 1<=len(w['trees'])<=32:raise ValueError('forest')
        for tree in w['trees']:check(tree,0)
    else:raise ValueError('engine')
    return engine
