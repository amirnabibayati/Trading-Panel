const fs=require('fs'),vm=require('vm'),assert=require('assert/strict')
const html=fs.readFileSync('index.html','utf8')
const script=html.match(/<script data-locale>([\s\S]*?)<\/script>/)[1]
let cookie=''
function create(){
 const text={nodeType:3,data:'طراحی شده توسط امیر بیاتی'}
 const language={}
 const document={documentElement:{},body:{nodeType:1,childNodes:[text],matches:()=>false,hasAttribute:()=>false},get cookie(){return cookie},set cookie(x){cookie=x.split(';')[0]},getElementById:id=>id==='panelLanguage'?language:{textContent:html.match(/id="panelDictionary">([^<]+)/)[1]}}
 const window={confirm:t=>t,prompt:t=>t}
 vm.runInNewContext(script,{document,window,location:{protocol:'http:'},MutationObserver:class{disconnect(){} observe(){}}})
 return {text,window,language,document}
}
let t=create()
assert.equal(t.document.documentElement.dir,'rtl')
t.language.onchange({target:{value:'en'}})
assert.equal(t.text.data,'Designed by Amir Bayati')
assert.equal(t.window.confirm('ارسال به متاتریدر؟'),'Send to MetaTrader?')
assert.equal(t.window.panelText('خرید'),'Buy')
assert.equal(t.window.panelText('فروش'),'Sell')
assert.equal(t.window.panelText('واقعی'),'Live')
assert.equal(t.window.panelText('دمو'),'Demo')
assert.equal(create().document.documentElement.dir,'ltr')
t.language.onchange({target:{value:'fa'}})
assert.equal(t.text.data,'طراحی شده توسط امیر بیاتی')
assert.equal(create().document.documentElement.dir,'rtl')
console.log('PASS language switching, confirmation, signature and saved language')
