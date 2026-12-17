const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const fields={},events={},saved={}
function $(k){return fields[k]??={value:'',type:'text',get valueAsNumber(){return this.value===''?NaN:Number(this.value)},replaceChildren(){}}}
for(const k of ['mode','dist'])$(k).selectedIndex=0
for(const [k,v] of Object.entries({n:3,mins:15,release:90,be:.5,lock:1,step:1,gap:3,cap:50,pip:.01,size:.01,s1:4,t1:5,s2:4,t2:10,s3:4,t3:15})){Object.assign($(k),{type:'number',value:v})}
for(const k of ['auto','guard','voice','a1','a2','a3'])Object.assign($(k),{type:'checkbox',checked:k==='auto'})
$('method').value='Fixed';$('period').value='today'
const ctx={$,v:k=>Number($(k).value),sections:[{},{},{querySelector:()=>({insertAdjacentHTML(){}})}],document:{addEventListener:(name,fn)=>events[name]=fn},window:{addEventListener(){}},feed:{binding:'demo',mode:0,preferences:null},clearTimeout,setTimeout,rows(){},estimate(){},gapUnit(){},api:async(op,args)=>{saved[args.binding]=args.preferences}}
vm.runInNewContext(fs.readFileSync('prefs-ui.js','utf8'),ctx)
;(async()=>{
 ctx.restorePrefs(ctx.feed)
 $('visualSettings').hidden=true
 $('journalSettings').hidden=true
 $('management').hidden=true
 await $('savePrefs').onclick()
 assert.equal(saved.demo.n,3)
 $('journalSettings').hidden=false
 ctx.saveLimit=()=>{}
 ctx.photosEnabled=false
 $('reportTheme').onchange=async()=>true
 $('traderName').value='Test'
 let nameSaved=false,appearanceSaved=false
 $('saveTrader').onclick=async()=>nameSaved=true
 await $('savePrefs').onclick()
 assert(nameSaved)
 $('journalSettings').hidden=true
 $('visualSettings').hidden=false
 $('lookTheme').onchange=()=>appearanceSaved=true
 await $('savePrefs').onclick()
 assert(appearanceSaved)
 $('visualSettings').hidden=true
 $('management').hidden=true
 $('voice').checked=true;$('a2').checked=true;$('mode').selectedIndex=1;$('size').value=35;$('t2').value=41;$('guard').checked=true;$('period').value='week'
 events.change({type:'change',target:{id:'period'}})
 await vm.runInNewContext('prefsQueue',ctx)
 assert.equal(saved.demo.t2,41)
 ctx.restorePrefs({binding:'live',preferences:null})
 assert.equal($('size').value,.01);assert.equal($('voice').checked,false)
 ctx.restorePrefs({...ctx.feed,preferences:saved.demo})
 assert.equal($('voice').checked,true);assert.equal($('t2').value,41);assert.equal($('period').value,'week');assert.equal($('mode').selectedIndex,1)
 $('size').value='';ctx.commitPrefs();assert.equal(saved.demo.size,35)
 console.log(JSON.stringify(saved.demo))
})()

