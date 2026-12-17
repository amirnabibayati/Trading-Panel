const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const fields={lookup:'',startDay:'2026-11-10',endDay:'2026-11-10'}
const ctx={$:id=>({value:fields[id]})}
vm.runInNewContext(fs.readFileSync('market.js','utf8').match(/const tehran=.*$/m)[0]+'\n'+fs.readFileSync('live.js','utf8').match(/function historyRows[\s\S]*?(?=function showHistory)/)[0],ctx)
const now=new Date('2026-12-16T08:00:00Z')
const groups=['2026-11-10T10:00','2026-12-10T11:00','2026-12-11T20:30','2026-12-15T20:29','2026-12-15T20:30','2026-12-16T07:45'].map((t,i)=>({time:Date.parse(t+'Z')/1000,number:i+1,members:[{id:String(i+200)}]}))
const state={groups,opened:Date.parse('2026-12-16T07:30Z')/1000}
for(let [mode,n] of Object.entries({today:2,launch:1,week:4,seven:5,custom:1,all:6})){
 fields.period=mode;assert.equal(ctx.historyRows(state,now).length,n)
}
for(const term of ['#۰۰۰۱','۲۰۰']){fields.lookup=term;assert.equal(ctx.historyRows(state,now)[0].number,1)}
assert.equal(groups.length,6)
console.log('PASS history boundaries, search and retention')

const nodes={}
ctx.$=id=>nodes[id]??={value:fields[id]}
Object.assign(ctx,{document:{documentElement:{lang:'en'}},journalPage:0,journalLimit:10,extra:()=>({result:'ok'}),tradeCode:g=>g.number,units:String})
ctx.$('lookup').value=''
ctx.$('period').value='all'
vm.runInNewContext(fs.readFileSync('live.js','utf8').split('function showHistory(s){')[1].split('const noteDrafts')[0].replace(/^/,'function showHistory(s){'),ctx)
const archive={groups:Array.from({length:23},(_,i)=>({...groups[0],number:i+1,id:String(i+1),count:3,pnl:1}))}
ctx.showHistory(archive)
assert.equal(nodes.trades.innerHTML.match(/data-ticket/g).length,10)
assert.equal(nodes.journalPageNumber.textContent,'1 / 3')
ctx.journalPage=2
ctx.showHistory(archive)
assert.equal(nodes.trades.innerHTML.match(/data-ticket/g).length,3)
assert.equal(ctx.historyRows(archive).length,23)
ctx.$('lookup').value='2'
ctx.showHistory(archive)
assert.equal(nodes.journalPages.hidden,true)
assert.equal(ctx.journalPage,0)
console.log('PASS grouped pagination, search, complete export range')

const evening=new Date('2026-12-17T22:41:00+03:30')
const trade18={time:1797540198-7200,number:18,members:[{id:'18'}]}
const eveningState={groups:[trade18],opened:Date.parse('2026-12-17T21:57:54+03:30')/1000}
ctx.$('lookup').value='۱۸'
ctx.$('startDay').value=ctx.$('endDay').value='2026-12-17'
for(const mode of ['today','launch','week','seven','custom','all']){
 ctx.$('period').value=mode
 assert.equal(ctx.historyRows(eveningState,evening)[0]?.number,18,mode)
}
ctx.$('period').value='launch'
assert.equal(ctx.historyRows({...eveningState,opened:trade18.time+1},evening).length,0)
ctx.$('period').value='today'
assert.equal(ctx.historyRows(eveningState,new Date('2026-12-18T00:00:00+03:30')).length,0)
console.log('PASS trade 18, all six filters, later launch and Tehran midnight')
