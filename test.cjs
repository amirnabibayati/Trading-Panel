const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const fields={}
const el=id=>fields[id]??={setAttribute(){},style:{},value:'',checked:false,selectedIndex:0}
for(let [id,value] of Object.entries({n:3,size:.01,oz:100,be:.5,lock:1,step:1,gap:3,mins:0,cap:10,method:'Fixed',s1:4,s2:4,s3:4,t1:5,t2:10,t3:15}))el(id).value=value
el('auto').checked=true
vm.runInNewContext(fs.readFileSync('desk.js','utf8')+'\n'+`
for(const d of [1,-1]){
 q=3000;last=-Infinity
 $('guard').checked=true;enter(d);assert.equal(open().length,0)
 $('guard').checked=false;enter(d);enter(d);assert.equal(open().length,3)
 let [a,b,c]=open()
 assert.equal(a.lot,.01);assert.equal(a.sl,3000-d*4)
 action(c.id,'be');assert.equal(c.sl,3000-d*4)
 tick(3000+d);action(c.id,'be');assert.equal(c.sl,3000+d*.5)
 tick(3000+d*5);assert(a.closed&&b.trail&&c.trail)
 assert(!tighten(c,3000,'loosen'))
 tick(3000+d*10);assert(b.closed);assert.equal(c.tp,3000+d*15);tick(3000+d*13.5);assert.equal(c.tp,null)
 tick(3000+d*16);assert.equal(c.sl,3000+d*13)
 tick(3000+d*14);assert.equal(c.sl,3000+d*13)
 tick(3000+d*13);assert(c.closed);assert.equal($('pl').textContent,"0.00 USD");assert.equal($('session').textContent,d===1?"28.00 USD":"56.00 USD")
}
$('pip').value=.01;$('dist').selectedIndex=1;convertDistance();assert.equal(v('s1'),400);$('dist').selectedIndex=0;convertDistance();assert.equal(v('s1'),4);$('mode').selectedIndex=1;$('size').value=25;assert.equal(estimate().lot,.02)
`,{document:{addEventListener(){},querySelector:el,getElementById:el,querySelectorAll:()=>[]},setInterval:()=>{},performance,assert})
console.log('PASS: buy/sell, guard, duplicate, BE, SL, linked targets, runner, dollar sizing')
const market=fs.readFileSync('market.js','utf8').split('setInterval(()=>refreshSessions()')[0]
vm.runInNewContext(market+`
const overlap=schedule(new Date('2026-12-16T14:00:00Z'))
assert.equal(overlap.active.length,2)
assert.equal(overlap.active[0].end,Date.parse('2026-12-16T17:00:00Z'))
assert.equal(overlap.next.at,Date.parse('2026-12-17T00:00:00Z'))
assert.equal(schedule(new Date('2026-12-19T14:00:00Z')).next.at,Date.parse('2026-12-21T00:00:00Z'))
assert.equal(schedule(new Date('2026-07-14T13:00:00Z')).active[0].end,Date.parse('2026-07-14T16:00:00Z'))
`,{assert})
el('mode').selectedIndex=0;el('size').value=.01
vm.runInNewContext(fs.readFileSync('desk.js','utf8')+'\n'+`
enter(1);assert.equal(openRisk(),12)
tick(2999);assert.equal($('dashboard').className,'loss');assert.match($('cards').innerHTML,/class="loss"/)
tick(3001);assert.equal($('dashboard').className,'gain');assert.match($('cards').innerHTML,/class="gain"/)
bulk('be');assert.equal(openRisk(),0)
`,{document:{addEventListener(){},querySelector:el,getElementById:el,querySelectorAll:()=>[]},setInterval:()=>{},performance,assert})
console.log('PASS: overlap, weekend, DST, risk and color states')
