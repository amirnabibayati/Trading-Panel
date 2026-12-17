const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const html=fs.readFileSync('index.html','utf8'),js=fs.readFileSync('visual.js','utf8')
let cookie=''
function boot(){
 const nodes={},root={dataset:{theme:'dark'}}
 const chips=[...html.matchAll(/data-color="(.*?)"/g)].map(m=>({dataset:{color:m[1]},setAttribute(k,v){this[k]=v}}))
 nodes.lookColors={querySelectorAll:()=>chips}
 for(const m of html.matchAll(/<select[^>]*id="(look\w+)"[^>]*>(.*?)<\/select>/g))
  nodes[m[1]]={id:m[1],options:[...m[2].matchAll(/value="(.*?)"/g)].map(o=>({value:o[1]}))}
 const document={documentElement:root,getElementById:id=>nodes[id]??={},get cookie(){return cookie},set cookie(v){cookie=v.split(';')[0]}}
 vm.runInNewContext(js,{document,location:{protocol:'http:'},MutationObserver:class{observe(){}},setPanelTheme:v=>root.dataset.theme=v?'light':'dark'})
 return {nodes,root,chips}
}
const first=boot()
assert.equal(first.root.dataset.lookSize,'normal')
for(const [k,v] of Object.entries({Font:'tahoma',Size:'xl',Weight:'bold',Spacing:'compact',Corners:'round'})){
 const field=first.nodes['look'+k];field.value=v;field.onchange()
}
first.chips[2].onclick()
const next=boot()
assert.deepEqual(next.root.dataset,first.root.dataset)
assert.equal(next.root.dataset.accent,'iris')
next.nodes.lookReset.onclick()
assert.equal(boot().root.dataset.lookSize,'normal')
assert.equal(boot().root.dataset.accent,'mint')
console.log('PASS visual controls, persistence and reset')
