"""Closed-candle features and deterministic advisory scores. No terminal access."""
import math

# Directional evidence. Strength and volatility never vote for a direction.
FACTORS=('structure','channel','momentum','divergence','rejection','ema','breakout')
PROFILES={
    'trend':     (25,20,15, 5, 5,25, 5),
    'range':     ( 5, 0, 5,30,60, 0, 0),
    'breakout':  (20, 5,15, 0, 0,10,50),
    'reversal':  (10, 0,10,35,45, 0, 0),
    'squeeze':   ( 0, 0, 0, 0, 0, 0, 0),
    'uncertain': ( 0, 0, 0, 0, 0, 0, 0),
}
WEIGHTS=dict(M1=10,M3=20,M5=40,M15=30,M30=15,H1=10,H4=5)

def clip(n):
    return min(1.,max(-1.,n))

def sign(n):
    return int(n>0)-int(n<0)

def strength(h,l,n=14):
    # Wilder-smoothed +DM/-DM. The shared true-range divisor cancels in DX.
    pos=neg=0.
    dx=[]
    for i in range(1,len(h)):
        up=h[i]-h[i-1]
        down=l[i-1]-l[i]
        if i>n:
            pos-=pos/n
            neg-=neg/n
        if up>max(0,down):pos+=up
        if down>max(0,up):neg+=down
        if i>=n:dx.append(100*abs(pos-neg)/(pos+neg) if pos+neg else 0.)
    adx=sum(dx[:n])/n
    for v in dx[n:]:adx+=(v-adx)/n
    return adx

def pivots(seq,side):
    # Require two completed candles on both sides. No future pivot backfill.
    out=[]
    for i in range(len(seq)-3,max(1,len(seq)-45),-1):
        if all(side*(seq[i]-seq[i+j])>0 for j in (-2,-1,1,2)):
            out.append(i)
            if len(out)==2:break
    return out

def features(c,h,l,opts,base,fast_slope):
    n=opts['rsiPeriod']
    def rsi(i):
        if i<n:return 50
        total=sum(abs(c[j]-c[j-1]) for j in range(i-n+1,i+1))
        return 50+50*(c[i]-c[i-n])/total if total else 50
    atr=base['atr']
    if not all(math.isfinite(x) and x>0 for seq in (h,l) for x in seq) or any(
        not low<=price<=high for low,price,high in zip(l,c,h)):
        raise ValueError('history')
    scale=max(.000001,atr)
    distance=sum(abs(c[j]-c[j-1]) for j in range(-14,0))
    er=abs(c[-1]-c[-15])/distance if distance else 0
    adx=strength(h,l)
    def width(end):
        window=c[end-20:end]
        mid=sum(window)/20
        return math.sqrt(sum((x-mid)**2 for x in window)/20)*4
    widths=[width(i) for i in range(len(c)-39,len(c)+1)]
    tr=[max(h[i],c[i-1])-min(l[i],c[i-1]) for i in range(1,len(c))]
    a=opts['atrPeriod']
    rolling=[sum(tr[i-a:i])/a for i in range(max(a,len(tr)-49),len(tr)+1)]
    rank=round(100*sum(v<rolling[-1] for v in rolling)/len(rolling))
    # Symmetric break of the prior range, never include the decision candle.
    k=min(len(c)-1,opts['lookback'])
    high=max(h[-k-1:-1]); low=min(l[-k-1:-1])
    last=c[-1]
    br=int(last>high)-int(last<low)
    reject=int(l[-1]<low and last>low)-int(h[-1]>high and last<high)
    if not reject and high>low:
        loc=(last-low)/(high-low)
        if loc<.18 and last>c[-2]:reject=.65
        elif loc>.82 and last<c[-2]:reject=-.65
    divergence=0
    structure=0.
    for seq,d in ((l,1),(h,-1)):
        pts=pivots(seq,d*-1)
        if len(pts)<2:continue
        new,old=pts
        delta=seq[new]-seq[old]
        structure+=.5*sign(delta)
        if old>=n and len(c)-1-new<=5 and d*delta<0 and d*(rsi(new)-rsi(old))>3:
            divergence+=d
    if not structure:
        structure=clip((sum(c[-5:])-sum(c[-15:-10]))/(5*scale*3))
    # Local high/low channel continuation, not a TradingView script replica.
    channel=int(last>sum(h[-11:-1])/10)-int(last<sum(l[-11:-1])/10)
    ema=clip(.6*base['direction']+.4*clip(fast_slope/scale))
    momentum=clip((last-c[-4])/(2*scale))
    values=(structure,channel,momentum,divergence,reject,ema,br)
    power=max(0.,min(1.,.5*(adx-15)/20+.5*(er-.15)/.45))
    if not atr or not distance:state='uncertain'
    elif br and widths[-1]>widths[-2]:state='breakout'
    elif divergence and (reject*divergence>0 or momentum*divergence>0):state='reversal'
    elif widths[-1]<sorted(widths)[6] and rank<40:state='squeeze'
    elif power>=.58:state='trend'
    elif power<=.36:state='range'
    else:state='uncertain'
    profiles=opts['profiles']
    def norm(row):
        return [v*100/sum(row) for v in row] if sum(row) else [0]*len(row)
    weights=norm(profiles[state]) if state in profiles else PROFILES[state]
    if state in ('trend','range'):
        # Blend gradually near transitions, bound the influence of correlated signals.
        trend,flat=norm(profiles['trend']),norm(profiles['range'])
        weights=norm([power*x+(1-power)*y if w else 0 for x,y,w in zip(trend,flat,weights)])
    weights=[round(w,2) for w in weights]
    points={key:round(w*v,2) for key,w,v in zip(FACTORS,weights,values)}
    return dict(regime=state,adx=round(adx,1),efficiency=round(er,3),atrRank=rank,
                weights=dict(zip(FACTORS,weights)),points=points,score=round(sum(points.values()),2))

def combine(frames,base,threshold,weights=WEIGHTS):
    primary=frames[base]['market']
    total=sum(weights[k] for k in frames)
    avg=sum(weights[k]*v['market']['score'] for k,v in frames.items())/total
    score=round(.5*primary['score']+.5*avg)
    direction=sign(score)
    if (primary['regime'] in ('squeeze','uncertain') or abs(score)<threshold or
        primary['score']*direction<=0):
        direction=0
    return dict(regime=primary['regime'],score=score,direction=direction,threshold=threshold,
                adx=primary['adx'],efficiency=primary['efficiency'],atrRank=primary['atrRank'])
