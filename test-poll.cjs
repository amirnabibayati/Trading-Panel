const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const code=fs.readFileSync('live.js','utf8')
let finish,commands=0
const ctx={feed:{binding:'A',tickMs:1},connected:true,busy:false,selectedMode:0,
 $:()=>({textContent:''}),toggle(){},render(){},status(){},tab(){},say(){},modeName:()=>'',
 api:op=>op==='state'?new Promise(resolve=>{finish=resolve}):(++commands,{binding:'A',tickMs:2})}
vm.runInNewContext(code.slice(code.indexOf('let statePending'),code.indexOf('enter=async function(d)')),ctx)
;(async()=>{
 const pending=ctx.poll()
 const first=ctx.command('entry')
 assert.equal(await ctx.command('entry'),false)
 assert.equal(await first,true)
 finish({binding:'A',tickMs:1})
 await pending
 assert.equal(ctx.feed.tickMs,2)
 assert.equal(commands,1)
 assert.equal(ctx.busy,false)
 console.log('PASS command during refresh, duplicate guard and delayed state rejection')
})()
