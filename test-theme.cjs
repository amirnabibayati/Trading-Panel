const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const html=fs.readFileSync('index.html','utf8')
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n')
const click=html.match(/id="appearance" onclick="([^"]+)"/)[1]
for(const protocol of ['http:','file:']){
 let saved='',cookie=''
 function start(){
  const span={},button={querySelector:()=>span,setAttribute(){}}
  const document={documentElement:{dataset:{}},getElementById:()=>button,get cookie(){return cookie},set cookie(x){cookie=x.split(';')[0]}}
  const ctx=vm.createContext({document,location:{protocol},localStorage:{getItem:()=>saved,setItem:(k,v)=>saved=v}})
  vm.runInContext(scripts,ctx)
  return {state:document.documentElement.dataset,click:()=>vm.runInContext(click,ctx)}
 }
 const a=start();assert.equal(a.state.theme,'dark');a.click();assert.equal(a.state.theme,'light')
 const b=start();assert.equal(b.state.theme,'light');b.click();assert.equal(start().state.theme,'dark')
}
console.log('PASS dark/light toggle and persistence on HTTP and file')
