'use strict'
sections[2].querySelector('.tabs').insertAdjacentHTML('beforeend','<button type="button" onclick="settingsTab(5)">دستیار ورود</button>')
$('savePrefs').insertAdjacentHTML('beforebegin','<small hidden id="aiSaveStatus" role="status"></small>')
$('newsSettings').insertAdjacentHTML('afterend',`<div id="aiSettings" hidden></div>`)
$('newsSettings').insertAdjacentHTML('beforeend',`<article id="newsAnalysis">
<h3>تحلیل اخبار طلا</h3>
<label>موتور اخبار<select id="newsProvider" disabled><option value="codex">Codex · ChatGPT</option><option value="ollama">Ollama · Qwen3 0.6B</option></select></label>
<label>نمایش تحلیل<select id="aiDetail"><option value="full">تفصیلی</option><option value="short">خلاصه</option></select></label>
<label>محدودیت اجرای دستی<select id="aiMode" disabled><option value="off">خاموش</option><option value="manual">فقط دستی</option><option value="six">با فاصله ۶ ساعت</option><option value="daily">حداکثر روزی یک بار</option><option value="weekly">حداکثر هفته‌ای یک بار</option></select></label>
<label id="aiLimitRow" hidden>سقف تلاش روزانه<select id="aiLimit" disabled><option>1</option><option>2</option><option>3</option><option selected>4</option></select></label>
<div id="aiBudget" dir="auto" style="white-space:pre-line"></div>
<p id="engineHint"></p>
<button type="button" id="aiRun" disabled>اجرای دستی تحلیل</button>
<p id="aiState" role="status"></p><div dir="auto" id="aiCopy"></div></article>`)
$('news').insertAdjacentHTML('beforebegin','<article id="aiCard" hidden><h3>تحلیل احتمالی اثر اخبار بر طلا</h3><small id="aiTime"></small><div dir="auto" id="aiText"></div></article>')
let aiTimer,aiPending=false,aiLast
function paintAI(s){
 const en=document.documentElement.lang==='en'
 const tr=(fa,eng)=>en?eng:fa
 const errors={
  ollama:tr('اولاما یا مدل محلی در دسترس نیست','Ollama or local model unavailable'),
  calendar:tr('تقویم تازه در دسترس نیست','Fresh calendar unavailable'),
  empty:tr('برای امروز رویداد دلاری ثبت نشده','No USD events for today'),
  model:tr('تحلیل انجام نشد. اتصال، ورود و سهمیه Codex را بررسی کنید','Check Codex connection, login and usage'),
  missing:tr('Codex پیدا نشد','Codex unavailable'),
  save:tr('ذخیره گزارش انجام نشد','Report could not be saved')
 }
 const off=s.mode==='off'
 const message=off?tr('خاموش · بدون درخواست جدید','Off · no new requests'):s.busy?tr('در حال تحلیل…','Analyzing…'):[s.report?(s.reportProvider==='ollama'?'Ollama':'Codex')+' · '+s.time+' · '+tr('تهران','Tehran'):'',errors[s.error]].filter(Boolean).join(' · ')||tr('آماده تحلیل','Ready')
 $('newsProvider').value=s.provider
 $('engineHint').textContent=off?tr('تحلیل خاموش است. تقویم مستقل به‌روز می‌شود.','Analysis off. Calendar updates separately.'):s.provider==='ollama'?tr('اولویت‌بندی محلی تقویم، بدون جست‌وجوی وب و مصرف سهمیه ChatGPT','Local calendar ranking, without web search or ChatGPT usage'):tr('تحلیل تقویم و جست‌وجوی وب از سهمیه Codex استفاده می‌کند.','Calendar analysis and web search use Codex allowance.')
 $('aiMode').value=s.mode
 $('aiLimitRow').hidden=s.mode!=='six'
 $('aiLimit').value=String(s.limit)
 $('aiRun').disabled=off||s.busy||s.waiting||!!s.nextTime
 const next=s.mode==='manual'?tr('امکان اجرای دستی از','Manual retry from'):tr('اولین فرصت بعدی','Next opportunity')
 $('aiBudget').textContent=off?'':tr('تلاش روز معاملاتی','Trading day attempts')+' · '+s.used+' / '+s.cap+
  (s.waiting?tr(' · در انتظار قیمت تازه طلا از متاتریدر',' · Waiting for a fresh MT5 gold quote'):s.nextTime?'\n'+next+' · '+s.nextTime+' '+tr('تهران','Tehran'):'')
 $('aiState').textContent=$('aiTime').textContent=message
 $('aiCard').hidden=off||!(s.report||s.error||s.busy)
 const bias=['up','down'].includes(s.bias)?s.bias:'neutral'
 const direction={up:tr('↑ احتمال صعود طلا','↑ Gold may rise'),down:tr('↓ احتمال نزول طلا','↓ Gold may fall'),neutral:tr('خنثی · جهت مشخص نیست','Neutral · no clear direction')}[bias]
 const brief=s.summary||s.report?.split('\n').filter(Boolean).slice(0,3).join('\n')
 const body=$('aiDetail').value==='short'?brief:s.report
 for(const id of ['aiText','aiCopy']){
  const el=$(id)
  el.dataset.gold=off||!s.report?'neutral':bias
  el.textContent=off||!s.report?'':(s.reportProvider==='ollama'?'':direction+'\n')+body
  if(!off&&s.report){
   for(const source of s.sources||[]){
    const link=document.createElement('a')
    link.href=source.url;link.target='_blank';link.rel='noopener noreferrer'
    link.dir='ltr';link.textContent=source.host+' · '+source.date
    el.append(link)
   }
   if(!s.sources?.length&&s.reportProvider!=='ollama'){
    const note=document.createElement('small')
    note.textContent=tr('منبع تازه برای جهت بازار تأیید نشد','No recent source confirmed for market direction')
    el.append(note)
   }
  }
 }
 $('aiText').style.whiteSpace=$('aiCopy').style.whiteSpace='pre-wrap'
}
async function requestAI(op){
 if(aiPending)return
 clearTimeout(aiTimer);aiPending=true
 $('newsProvider').disabled=$('aiLimit').disabled=$('aiMode').disabled=$('aiRun').disabled=true
 try{
  const s=await api(op,{provider:$('newsProvider').value,aiMode:$('aiMode').value,aiLimit:Number($('aiLimit').value)})
  aiLast=s;paintAI(s)
  if(op==='aiSave')$('newsSaveStatus').textContent='تنظیمات ذخیره شد ✓'
  if(s.stamp&&Number(document.querySelector('meta[name="calendar-time"]')?.content)!==s.stamp){
   const meta=document.querySelector('meta[name="calendar-time"]')||document.createElement('meta')
   meta.name='calendar-time';meta.content=String(s.stamp);document.head.append(meta);reloadNews()
  }
  if(s.busy||s.mode!=='off')aiTimer=setTimeout(()=>requestAI('aiStatus'),s.busy?2500:60000)
 }catch(e){
  if(aiLast)paintAI(aiLast)
  $('newsSaveStatus').textContent=$('aiState').textContent=e.message
  aiTimer=setTimeout(()=>requestAI('aiStatus'),60000)
 }finally{aiPending=false;$('newsProvider').disabled=$('aiLimit').disabled=$('aiMode').disabled=false}
}
$('aiDetail').value=document.cookie.split('; ').includes('abAiDetail=short')?'short':'full'
function saveDetail(){
 document.cookie='abAiDetail='+$('aiDetail').value+'; Max-Age=31536000; Path=/; SameSite=Strict'
 if(aiLast)paintAI(aiLast)
 $('newsSaveStatus').textContent='تنظیمات ذخیره شد ✓'
}
$('aiDetail').onchange=saveDetail
function saveAI(){return requestAI('aiSave')}
$('aiLimit').onchange=saveAI
$('newsProvider').onchange=$('aiMode').onchange=saveAI
$('aiRun').onclick=()=>requestAI('aiRun')
new MutationObserver(()=>{if(aiLast)paintAI(aiLast)}).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})
requestAI('aiStatus')
