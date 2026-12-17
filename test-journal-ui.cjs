const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const code=fs.readFileSync('live.js','utf8')
const nodes={},$=id=>nodes[id]??={value:'',contains:()=>false,replaceChildren(){this.closed=true}}
const g={time:Date.parse('2026-12-16T22:00:00Z')/1000,id:'123',notes:['','','','']},feed={groups:[g],binding:'demo'}
let click,opened=0,loaded=''
const ctx={feed,$,busy:false,focusId:'123',status(){},noteLabels:g.notes,document:{documentElement:{lang:'fa'},addEventListener:(k,fn)=>click=fn},refreshDesk(){},journal(){opened++},command:async()=>true,api:async(op,args)=>{assert.equal(op,'pdf');assert.equal(args.id,'123');return {}},window:{panelText:t=>t,open:()=>({addEventListener(){},document:{createElement:()=>({style:{}}),body:{style:{},replaceChildren(a,f){loaded=f.src;assert.equal(a.download,'ژورنال ترید طلا 2026-12-17 01-30-00 - شماره 0001.pdf')}}}})},tradeCode:()=>"0001",extra:()=>({}),setTimeout(){},URL:{createObjectURL:()=> 'blob:test'}}
vm.runInNewContext(code.slice(code.indexOf('const noteDrafts'),code.indexOf("for(const id of ['period'"))+code.slice(code.indexOf('async function saveNotes'),code.indexOf('function file(')),ctx)
;(async()=>{
 $('note0').value='draft'
 const event={target:{closest:()=>({dataset:{pdf:'123'}})}}
 click(event)
 assert.equal(ctx.focusId,'')
 assert.equal(vm.runInNewContext("noteDrafts.get('demo:123')[0]",ctx),'draft')
 await $('trades').onclick(event)
 assert.equal(opened,0);assert.equal(loaded,'blob:test')
 ctx.focusId='123';await ctx.saveNotes(true);assert.equal(ctx.focusId,'')
 ctx.focusId='123';ctx.command=async()=>false;await ctx.saveNotes(true);assert.equal(ctx.focusId,'123')
 console.log('PASS: navigation, draft, separate PDF, save, failed save')
})()
