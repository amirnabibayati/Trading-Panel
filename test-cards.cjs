const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const src=fs.readFileSync('live.js','utf8')
const ctx={editing:null,document:{documentElement:{lang:'fa'}},fa:x=>x,f:x=>x.toFixed(2),tradeCode:g=>g.id,units:x=>x.toFixed(2)+' USD',tone:x=>x>0?'gain':'loss',round:x=>Math.round(x*1e8)/1e8}
vm.runInNewContext(src.slice(src.indexOf('function tradePath'),src.indexOf("$('cards').onclick")),ctx)
for(const d of [1,-1]){
 const leg=(id,i,group)=>({id:String(id),entry:3000,buy:d>0,current:3000+d,currentSL:3000-d*4,currentTP:3000+d*(i+1)*5,lot:.01,pnl:1,plan:{group,i,first:3000+5*d,waitTP1:true,auto:i>0,stage:0,second:3000+d*10}})
 const rows=[leg(1,0,'a'),leg(2,1,'a'),leg(3,2,'a'),leg(4,0,'b')]
 const s={enabled:true,rows,groups:[{id:'1'},{id:'4'}]}
 let h=ctx.positionCards(s)
 assert.equal(h.match(/class="tradeLevels"/g).length,4)
 assert.equal(h.match(/class="tradeCard"/g).length,2)
 assert.equal(h.match(/data-op="close"/g).length,4)
 assert(h.includes('فاصله 4.00 دلار/اونس'))
 rows[0].lot=.10;rows[0].pnl=10
 h=ctx.positionCards(s)
 assert(h.includes('12.00 USD')&&h.includes('فاصله 4.00 دلار/اونس'))
 rows[0].end=1;rows[0].exitReason='Take profit';rows[0].current=3000+5*d
 for(const r of rows.slice(1,3)){r.plan.stage=1;r.plan.trail=true;r.plan.gap=3;r.plan.method='Fixed';r.currentSL=3000+d;r.current=3000+d*5}
 h=ctx.positionCards(s)
 assert(h.includes('هدف در')&&h.includes('استاپ در سود')&&h.includes('تریل Fixed فعال'))
 rows[1].end=1;rows[2].end=1
 assert.equal(ctx.positionCards(s).match(/class="tradeCard"/g).length,1)
}
console.log('PASS grouped positions, partial exits, buy and sell ounce distances and independent volume')
