const fs=require('fs'),vm=require('vm'),assert=require('assert'),src=fs.readFileSync('live.js','utf8'),nodes={}
const ctx={document:{querySelector:()=>null,documentElement:{dataset:{}}},$:id=>nodes[id]??={},api:async()=>{},previousExits:new Map(),deskVersion:0,focusId:'',status:m=>{throw Error(m)}}
vm.runInNewContext(src.slice(src.indexOf('let photosEnabled'),src.indexOf('function tradeCode')),ctx)
;(async()=>{
 const t=nodes.journalPhotos
 assert.equal(t.value,'off')
 for(const mode of ['on','off']){
  t.value=mode
  await t.onchange()
  assert.equal(ctx.document.documentElement.dataset.journalPhotos,mode)
  assert(nodes.exitNotice.hidden)
 }
 console.log('PASS photo toggle')
})()
