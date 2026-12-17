const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const html=fs.readFileSync('index.html','utf8'),js=fs.readFileSync('desk.js','utf8')
const nav={},buttons=[...html.matchAll(/data-page="(\d)"/g)].map(m=>({dataset:{page:m[1]},classList:{toggle(_,v){this.active=v}}}))
assert.deepEqual(buttons.map(b=>b.dataset.page),['0','1','3','4'])
const sections=Array.from({length:5},()=>({})),menu={setAttribute(k,v){this[k]=v},focus(){}}
let key
const ctx={$:id=>id==='panelSettings'?sections[2]:menu,document:{querySelector:()=>nav,querySelectorAll:s=>s==='section'?sections:buttons,addEventListener:(k,fn)=>key=fn},window:{scrollTo(){}},render(){}}
vm.runInNewContext(js.slice(js.indexOf('function tab('),js.indexOf('function say(')),ctx)
for(const i of [0,1,3,4]){
 ctx.tab(i);assert(buttons.find(b=>+b.dataset.page===i).classList.active)
 ctx.toggleSettings();assert(nav.hidden&&!sections[2].hidden)
 ctx.toggleSettings();assert(!nav.hidden&&!sections[0].hidden)
}
ctx.toggleSettings();key({key:'Escape'});assert(!sections[0].hidden)
console.log('PASS menu, Escape and all four tabs')
