const fs=require('fs'),vm=require('vm'),assert=require('assert')
const els={}
const ctx={$:id=>els[id]??={insertAdjacentHTML(){},dataset:{},hidden:true,replaceChildren(...args){this.options=args;this.value=args[0]?.value}},Option:class{constructor(t,v){this.value=v}},units:String}
vm.runInNewContext(fs.readFileSync('live.js','utf8').match(/let captureRev[\s\S]*?(?=async function snap)/)[0],ctx)
const a={id:'11',end:null},b={id:'21',end:null}
const update=()=>ctx.syncExits({groups:[a,b],binding:'demo',capture:{}})
update();assert(els.exitPhoto.disabled);assert(els.exitNotice.hidden)
a.end=2;update();assert.equal(els.exitChoice.value,'11');assert(!els.exitNotice.hidden)
els.later.onclick();update();assert(els.exitNotice.hidden)
b.end=3;update();assert.equal(els.exitChoice.value,'21');assert.equal(els.exitChoice.options.length,2)
b.hasExit=true;update();assert.equal(els.exitChoice.value,'11')
a.hasExit=true;update();assert(els.exitPhoto.disabled)
console.log('PASS exit notice / queue / dismissal')

