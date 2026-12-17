const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const src=fs.readFileSync('live.js','utf8'),calls=[]
let time=5000
const ctx={last:0,busy:false,connected:true,feed:{enabled:true},performance:{now:()=>time},
 estimate:()=>({lot:.01,risk:12,legs:Array(3).fill({s:4,t:10})}),
 $:()=>({checked:true}),v:()=>1,status(){},command:async(op,args)=>calls.push([op,args])}
vm.runInNewContext(src.slice(src.indexOf('enter=async function(d)'),src.indexOf('const tradeNotice=')),ctx)
;(async()=>{
 for(const d of [1,-1]){
  const n=calls.length
  await ctx.enter(d);await ctx.enter(d)
  assert.equal(calls.length,n+1)
  const [op,data]=calls[n]
  assert.equal(op,'entry');assert.equal(data.d,d);assert.equal(data.legs.length,3)
  assert.equal(data.guard,true);assert.equal(data.legs[0].s,4)
  time+=2100
 }
 ctx.connected=false;await ctx.enter(1)
 ctx.connected=true;ctx.estimate=()=>({lot:0,risk:NaN});await ctx.enter(-1)
 assert.equal(calls.length,2)
 console.log('PASS single-click buy/sell, duplicate guard, disconnected and invalid inputs')
})()
