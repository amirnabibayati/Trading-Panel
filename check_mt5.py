import engine as e
s=e.snapshot()
print(s['mode'],s['symbol'],s['enabled'],s['spread'],len(s['rows']))
for d in [1,-1]:
 print(e.enter(dict(legs=[dict(s=4,t=5*i,trail=False) for i in [1,2,3]],lot=.01,d=d,auto=True,guard=True,cap=50,gap=3,step=1,lock=1,be=.50,method='Fixed'),dry=True))
