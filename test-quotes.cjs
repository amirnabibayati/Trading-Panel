const vm=require('vm'),fs=require('fs'),assert=require('node:assert/strict')
const code=fs.readFileSync('live.js','utf8'),nodes={tradeBid:{},tradeAsk:{},price:{},spread:{},home:{hidden:false}}
let calls=0
const ctx={sections:[{},{hidden:true}],Date,Event:class{},feed:{binding:'a',mode:0,tickMs:1},selectedMode:0,connected:true,busy:false,document:{hidden:false},$:k=>nodes[k],window:{panelText:v=>v},f:v=>v.toFixed(2),api:async op=>{calls++;assert.equal(op,'quote');return {bid:3000,ask:3000.21,tickMs:3}}}
vm.runInNewContext(code.slice(code.indexOf('function applyQuote'),code.indexOf('async function poll()')),ctx)
;(async()=>{
 await ctx.quickQuote()
 assert.equal(nodes.price.textContent,'3000.00')
 ctx.applyQuote(ctx.feed,{bid:2000,ask:2001,tickMs:2})
 assert.equal(ctx.feed.bid,3000)
 nodes.home.hidden=true;await ctx.quickQuote()
 assert.equal(calls,1)
 ctx.sections[1].hidden=false
 await ctx.quickQuote()
 assert.equal(calls,2)
 assert.equal(nodes.tradeBid.textContent,'3000.00')
 assert.equal(nodes.tradeAsk.textContent,'3000.21')
 ctx.showTradeQuote(null)
 assert.equal(nodes.tradeAsk.textContent,'—')
 console.log('PASS lightweight quotes, timestamp ordering and hidden tab')
})()
