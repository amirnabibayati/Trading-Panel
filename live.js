'use strict'
const sections=document.querySelectorAll('section')
let feed=null,busy=false,selectedMode=0,focusId='',connected=false
const controls=document.querySelectorAll('.buy,.sell')
const noteLabels=['دلیل ورود به معامله','نوع استراتژی','روان‌شناسی و ذهنیت','نکات و برنامه بهبود']
function status(text){$('msg').textContent=text}
function modeName(mode){return mode===2?'واقعی':'دمو'}
async function api(op,args={}){
 const res=await fetch('/api',{method:'POST',keepalive:op==='journalPhotos'||op==='preferences'||op==='reportTheme',headers:{'X-Panel':sessionKey,'Content-Type':'application/json'},body:JSON.stringify({op,reportTheme:$('reportTheme')?.value,language:document.documentElement?.lang||'fa',mode:selectedMode,binding:feed?.binding,...args})})
 if(!res.ok)throw Error((await res.json()).message||'اتصال ناموفق')
 return ['excel','pdf'].includes(op)?res.blob():res.json()
}
if($('saveTrader')) $('saveTrader').onclick=async()=>{
 const input=$('traderName'),name=input.value.trim(),msg=$('nameStatus')
 if(!name){msg.textContent='نام معامله‌گر را وارد کنید';return}
 try{
  await api('trader',{name})
  input.defaultValue=name
  msg.textContent='نام ذخیره شد'
  return true
 }catch(e){msg.textContent=e.message}
}
document.querySelector('header em').id='badge'
document.querySelector('details').remove()
document.querySelector('main > p')?.remove()
document.querySelector('main').insertBefore($('msg'),sections[0])
$('quoteBar').querySelector('small:not([id])').textContent=' · M5'
$('clock').previousElementSibling.id='spread'
document.querySelector('.account').innerHTML='<div>نوع حساب <strong>Hedging</strong></div><div>حساب <strong id="accType">—</strong></div><div>بروکر <strong id="broker">—</strong></div><div>موجودی <strong dir="ltr" id="balance">—</strong></div>'
$('oz').value=100;$('oz').readOnly=true
$('management').insertAdjacentHTML('afterbegin','<article><h3>اتصال به حساب فعال MT5</h3><div class="grid"><button class="accountMode" data-mode="0" onclick="bindMode(0)">دمو</button><button class="accountMode" data-mode="2" onclick="bindMode(2)">واقعی</button></div><p>اول حساب را در متاتریدر تغییر دهید، سپس نوع آن را اینجا تأیید کنید. هنگام قطع اتصال، تریل و خروج گروهی متوقف می‌شوند. حدهای ثبت‌شده نزد بروکر باقی می‌مانند.</p></article>')
sections[1].firstElementChild.remove()
sections[1].insertAdjacentHTML('afterbegin','<div id="tradeQuote"><span>قیمت بازار<bdi id="tradeSymbol">XAUUSD</bdi></span><span>Bid<strong id="tradeBid">—</strong></span><span>Ask<strong id="tradeAsk">—</strong></span></div>')
sections[2].querySelector('.tabs').insertAdjacentHTML('beforeend','<button type="button" onclick="settingsTab(3)">ژورنال</button>')
$('management').insertAdjacentHTML('afterend',`<div id="journalSettings" hidden><article><h3>تنظیمات ژورنال</h3>
<label>عکس چارت در ژورنال<select id="journalPhotos"><option value="off">غیرفعال</option><option value="on">فعال</option></select></label>
<label>پس‌زمینه گزارش ژورنال<select id="reportTheme"><option value="light">زمینه روشن</option><option value="dark">زمینه تیره</option></select></label>
<label>تعداد معاملات در هر صفحه<select id="journalLimit"><option value="10">10</option><option value="25">25</option><option value="50">50</option><option value="100">100</option><option value="250">250</option><option value="0">نامحدود</option></select></label>
<p>هر ورود گروهی یک معامله است. آرشیو و خروجی اکسل کامل می‌مانند.</p>
<small id="archiveCount"></small></article></div>`)
$('journalSettings').querySelector('h3').after($('traderName').parentElement)
$('saveTrader').hidden=true
let journalLimit=Number(document.cookie.match(/(?:^|; )abJournalLimit=(10|25|50|100|250)(?:;|$)/)?.[1]||0),journalPage=0
$('journalLimit').value=String(journalLimit)
function saveLimit(){
 const value=$('journalLimit').value
 document.cookie='abJournalLimit='+value+'; Max-Age=31536000; Path=/; SameSite=Strict'
 if(!document.cookie.split('; ').includes('abJournalLimit='+value))throw Error('ذخیره نشد؛ اتصال و مقدارها را بررسی کنید')
 journalLimit=Number(value)
 journalPage=0
 showHistory(feed)
}
$('journalLimit').onchange=()=>{
 try{saveLimit();$('journalSaveStatus').textContent='تنظیمات ذخیره شد ✓'}
 catch(e){$('journalSaveStatus').textContent=e.message}
}
sections[2].querySelector('.tabs').insertAdjacentHTML('beforeend','<button type="button" onclick="settingsTab(4)">اخبار</button>')
$('journalSettings').insertAdjacentHTML('afterend',`<div id="newsSettings" hidden><article><h3>فیلتر تقویم دلار آمریکا</h3>
<p>اهمیت خبر در تقویم، جهت حرکت طلا را نشان نمی‌دهد.</p>
<div class="grid"><label><input id="newsHigh" type="checkbox"> اهمیت زیاد</label><label><input id="newsMedium" type="checkbox"> اهمیت متوسط</label><label><input id="newsLow" type="checkbox"> اهمیت کم</label><label><input id="newsHoliday" type="checkbox"> تعطیلات</label></div>
<label><input id="newsUpcoming" type="checkbox"> فقط رویدادهای پیش رو</label>
<small id="newsCacheInfo"></small></article></div>`)
const newsKeys=['High','Medium','Low','Holiday','Upcoming']
const newsSaved=document.cookie.match(/(?:^|; )abNews=([01]{5})(?:;|$)/)?.[1]||'11110'
function saveNewsSettings(){
 const bits=newsKeys.map(k=>$('news'+k).checked?'1':'0').join('')
 document.cookie='abNews='+bits+'; Max-Age=31536000; Path=/; SameSite=Strict'
 $('newsSaveStatus').textContent=document.cookie.split('; ').includes('abNews='+bits)?'تنظیمات ذخیره شد ✓':'ذخیره نشد؛ اتصال و مقدارها را بررسی کنید'
 refreshMarket()
}
newsKeys.forEach((k,i)=>{
 const el=$('news'+k)
 el.checked=newsSaved[i]==='1'
 el.onchange=saveNewsSettings
})
$('news').insertAdjacentHTML('beforebegin','<small id="newsFreshness"></small>')
refreshMarket()
sections[3].innerHTML=`<article><div class="row"><b>تاریخچه معاملات</b><button onclick="xlsx()">اکسل این بازه</button></div>
<div class="grid"><label>زمان ورود به وقت تهران<select id="period">
<option value="today">امروز</option><option value="launch">از شروع پنل</option><option value="week">این هفته از شنبه</option><option value="seven">۷ روز اخیر</option><option value="custom">بازه دلخواه</option><option value="all">کل آرشیو</option></select></label>
<label>شماره معامله یا پوزیشن<input type="search" dir="ltr" id="lookup" placeholder="MT5 / #"></label></div>
<div id="dates" hidden><label>از تاریخ<input type="date" id="startDay"></label><label>تا تاریخ<input type="date" id="endDay"></label></div>
<p id="historySummary"></p><div id="trades"></div><div id="journalPages" class="row" hidden><button id="prevJournal">قبلی</button><span dir="ltr" id="journalPageNumber"></span><button id="nextJournal">بعدی</button></div><small id="archiveState"></small></article><div id="editor"></div>`
$('reportTheme').value=document.querySelector('meta[name="dark-journal"]')?'dark':'light'
$('reportTheme').onchange=async()=>{
 try{await api('reportTheme');$('journalSaveStatus').textContent='تنظیمات ذخیره شد ✓';return true}
 catch(e){$('journalSaveStatus').textContent=e.message;return false}
}
let photosEnabled=!!document.querySelector('meta[name="journal-photos"]')
function photoVisibility(){
 document.documentElement.dataset.journalPhotos=photosEnabled?'on':'off'
 $('journalPhotos').value=photosEnabled?'on':'off'
}
photoVisibility()
$('journalPhotos').onchange=async function(){
 const enabled=this.value==='on'
 this.disabled=true
 try{
  await api('journalPhotos',{enabled})
  photosEnabled=enabled
  previousExits.clear()
  $('exitNotice').hidden=true
  $('discard').hidden=true
  $('captureState').textContent=''
  document.querySelector('.chartGroup')?.remove()
  if(enabled&&focusId)mountCharts(focusId)
  $('journalSaveStatus').textContent='تنظیمات ذخیره شد ✓'
  return true
 }catch(e){$('journalSaveStatus').textContent=e.message;return false}
 finally{photoVisibility();this.disabled=false}
}
function tradeCode(g){return String(g.number).padStart(4,'0')}
function historyRows(s,now=new Date()){
 const mode=$('period').value,today=day(now),midnight=Date.parse(today+'T00:00:00Z')
 const back=mode==='week'?(new Date(midnight).getUTCDay()+1)%7:mode==='seven'?6:0
 const lower=mode==='custom'?$('startDay').value:new Date(midnight-back*86400000).toISOString().slice(0,10)
 const upper=mode==='custom'?$('endDay').value:today
 const query=$('lookup').value.trim().replace(/[۰-۹]/g,c=>c.charCodeAt(0)-1776).replace(/[٠-٩]/g,c=>c.charCodeAt(0)-1632).replace(/^#/,'')
 return s.groups.filter(g=>{
  if(query&&Number(query)!==g.number&&!g.members.some(p=>p.id===query))return false
  if(mode==='all')return true
  if(mode==='launch')return g.time>=Math.floor(s.opened)
  const date=day(new Date(g.time*1000))
  return (!lower||date>=lower)&&(!upper||date<=upper)
 })
}
function showHistory(s){
 if(!s)return
 $('dates').hidden=$('period').value!=='custom'
 const items=historyRows(s)
 $('archiveState').textContent=s.archive||'برای فعال شدن آرشیو خودکار، پنل را دوباره اجرا کنید'
 $('historySummary').textContent=items.length+' معامله · '+units(items.reduce((sum,g)=>sum+g.pnl,0))+' با احتساب سود و زیان شناور'
 $('archiveCount').textContent=(document.documentElement.lang==='en'?'Archived trades: ':'تعداد معاملات آرشیو: ')+s.groups.length
 const count=journalLimit||items.length||1,pages=Math.max(1,Math.ceil(items.length/count))
 journalPage=Math.max(0,Math.min(journalPage,pages-1))
 $('journalPages').hidden=pages===1
 $('prevJournal').disabled=journalPage===0
 $('nextJournal').disabled=journalPage===pages-1
 $('journalPageNumber').textContent=(journalPage+1)+' / '+pages
 const list=items.slice(journalPage*count,(journalPage+1)*count).map(g=>'<div class="historyLine"><button class="row" data-ticket="'+g.id+'"><span>شماره '+tradeCode(g)+' · '+(g.buy?'خرید':'فروش')+' · '+g.count+' پوزیشن<br><small>'+new Date(g.time*1000).toLocaleString(document.documentElement?.lang==='en'?'en-GB':'fa-IR',{timeZone:'Asia/Tehran',dateStyle:'short',timeStyle:'short'})+'</small></span><span>'+extra(g).result+' · '+units(g.pnl)+'</span></button><button class="quickPdf" data-pdf="'+g.id+'" aria-label="باز کردن PDF معامله '+tradeCode(g)+'">PDF ↗</button></div>').join('')||'<p>معامله‌ای یافت نشد. برای جست‌وجو در همه تاریخ‌ها، کل آرشیو را انتخاب کنید.</p>'
 if($('trades').lastSource!==list){$('trades').lastSource=list;$('trades').innerHTML=list}
}
const noteDrafts=new Map()
function draftKey(id){return feed.binding+':'+id}
function closeJournal(saved=false){
 if(!focusId)return
 const id=focusId, key=draftKey(id)
 const notes=noteLabels.map((_,i)=>$('note'+i).value)
 const stored=feed.groups.find(g=>g.id===id)?.notes
 if(saved||JSON.stringify(notes)===JSON.stringify(stored))noteDrafts.delete(key)
 else noteDrafts.set(key,notes)
 focusId=''
 $('editor').replaceChildren()
}
document.addEventListener('click',event=>{
 if(focusId&&!$('editor').contains(event.target)&&event.target.closest('button,input,select,a'))closeJournal()
},true)
function journalName(group){
 const stamp=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tehran',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).format(new Date(group.time*1000)).replaceAll(':','-')
 return 'ژورنال ترید طلا '+stamp+' - شماره '+tradeCode(group)
}
async function openReport(id){
 const group=feed.groups.find(g=>g.id===id)
 if(!group)return status('گزارش این معامله در دسترس نیست')
 const viewer=window.open('about:blank','_blank')
 if(viewer){
  viewer.opener=null
  viewer.document.title=journalName(group)
  viewer.document.body.textContent=window.panelText('در حال آماده‌سازی گزارش…')
 }
 try{
  const blob=await api('pdf',{id,extra:{[id]:extra(group)}})
  const url=URL.createObjectURL(blob)
  if(viewer&&!viewer.closed){
   const doc=viewer.document,link=doc.createElement('a'),frame=doc.createElement('iframe')
   link.href=url
   link.download=journalName(group)+'.pdf'
   link.textContent=(document.documentElement.lang==='en'?'Download PDF':'دانلود PDF')+' · '+journalName(group)
   link.style.cssText='padding:12px;color:white;text-align:center;font:14px Tahoma'
   doc.body.style.cssText='margin:0;display:flex;flex-direction:column;height:100vh;background:#102840'
   frame.style.cssText='border:0;flex:1'
   frame.src=url
   doc.body.replaceChildren(link,frame)
   viewer.addEventListener('pagehide',()=>URL.revokeObjectURL(url),{once:true})
   return
  }
  else{
   file(url,journalName(group)+'.pdf')
   status('پنجره جدا باز نشد؛ PDF دانلود شد')
  }
  setTimeout(()=>URL.revokeObjectURL(url),120000)
 }catch(e){if(viewer&&!viewer.closed)viewer.close();status(e.message)}
}
$('trades').onclick=event=>{
 const b=event.target.closest('button')
 if(b?.dataset.pdf)return openReport(b.dataset.pdf)
 if(b?.dataset.ticket)journal(b.dataset.ticket)
}
for(const id of ['period','lookup','startDay','endDay'])$(id).oninput=()=>{journalPage=0;closeJournal();showHistory(feed)}
for(const [id,delta] of [['prevJournal',-1],['nextJournal',1]])$(id).onclick=()=>{
 journalPage+=delta;showHistory(feed);$('historySummary').scrollIntoView({block:'start'})
}

$('management').insertAdjacentHTML('beforeend','<article><button type="button" id="factoryReset" style="background:#982d42;color:white">بازگشت به تنظیمات اولیه و پاک‌سازی کامل</button><small id="resetStatus" role="status"></small></article>')
$('factoryReset').onclick=async function(){
 const en=document.documentElement.lang==='en'
 const msg=$('resetStatus')
 if(!connected||!feed?.binding){msg.textContent=en?'Connect to MT5 first':'ابتدا به متاتریدر متصل شوید';return}
 const warning=en?'Permanently erase journal history, notes, photos, internal Excel and PDF files and settings for ALL panel accounts? Your profile and display preferences will reset. MT5 history and external downloads are kept.':'ژورنال، یادداشت‌ها، عکس‌ها، اکسل و PDF داخلی و تنظیمات همه حساب‌های پنل برای همیشه حذف شوند؟ نام و تنظیمات نمایش هم بازنشانی می‌شوند. تاریخچه متاتریدر و دانلودهای خارجی باقی می‌مانند.'
 if(!window.confirm(warning))return
 const confirmation=window.prompt(en?'Type RESET to permanently delete the data':'برای حذف غیرقابل بازگشت، RESET را تایپ کنید')
 if(confirmation!=='RESET')return
 this.disabled=true
 try{
  clearTimeout(prefsTimer)
  await prefsQueue
  const result=await api('factoryReset',{confirmation})
  prefsAccount=''
  for(const key of ['abPanelTheme','abLanguage','abVisual','abJournalLimit','abNews','abAiDetail'])document.cookie=key+'=; Max-Age=0; Path=/; SameSite=Strict'
  location.replace(result.path)
 }catch(e){msg.textContent=e.message;this.disabled=false}
}
$('signature').insertAdjacentHTML('beforebegin','<footer>MT5  •  فقط هنگام اجرای پنل، مدیریت خودکار فعال است.</footer>')
$('dashboard').insertAdjacentHTML('beforebegin','<div class="row" id="photoActions"><button id="snapBefore">عکس قبل از ورود</button><button id="exitPhoto" disabled>عکس آخرین خروج</button></div><button id="discard" hidden>حذف عکس موقت</button>')
$('snapBefore').onclick=()=>snap('next')
$('discard').onclick=()=>snap('cancel')
$('msg').insertAdjacentHTML('afterend','<small id="captureState"></small>')
let captureRev=0,latestExit='',previousExits=new Map(),lastAccount=''
$('msg').insertAdjacentHTML('beforebegin','<article id="exitNotice" hidden><b id="closedName"></b><div class="row"><button id="photoNow">ثبت عکس خروج</button><button id="later">بعداً</button></div></article>')
$('later').onclick=()=>$('exitNotice').hidden=true
$('exitPhoto').onclick=()=>{if(latestExit)snap('single',latestExit,1)}
function syncExits(s){
 const pending=s.groups.filter(g=>g.end&&!g.hasExit).sort((a,b)=>b.end-a.end)
 const notice=$('exitNotice')
 if(lastAccount!==s.binding){
  lastAccount=s.binding;previousExits.clear();latestExit='';notice.hidden=true
 }
 const changed=pending.filter(g=>previousExits.get(g.id)===false)
 latestExit=pending[0]?.id||''
 $('exitPhoto').disabled=!pending.length||s.capture.busy
 if(!pending.some(g=>g.id===notice.dataset.id))notice.hidden=true
 if(changed.length){
  const g=changed[0]
  notice.dataset.id=g.id;notice.hidden=false
  $('closedName').textContent='معامله #'+g.id+' بسته شد · '+units(g.pnl)
  $('photoNow').onclick=()=>snap('single',g.id,1)
 }
 for(const g of s.groups)previousExits.set(g.id,!!g.end)
}

async function snap(target,id='',slot=1){
 if(!photosEnabled)return
 if(busy)return status('لحظه‌ای بعد دوباره امتحان کنید')
 if(feed?.capture===undefined)return status('برای فعال شدن برش، پنل را ببندید و دوباره باز کنید')
 if(target==='next'&&feed.capture.pending&&!confirm('عکس قبل جایگزین شود؟'))return
 await command('capture',{target,id,slot})
}
function createExitSpeaker(speak){
 let account=null
 const seen=new Map()
 return function observe(s){
  const first=account!==s.binding
  if(first){seen.clear();account=s.binding}
  for(const row of [...s.rows].reverse()){
   const closed=!!row.end
   if(!first&&closed&&seen.get(row.id)!==true){
    const leg=row.plan?.i
    const name=Number.isInteger(leg)?'Position '+(leg+1):'Position '+row.id
    const reason=row.exitReason==='Stop loss'?'Stop loss hit':row.exitReason==='Take profit'?'Take profit hit':'Closed'
    const amount=Math.abs(row.pnl).toFixed(2)
    const result=row.pnl===0?'Break even':(row.pnl>0?'Profit ':'Loss ')+amount+' dollars'
    speak(name+'. '+reason+'. '+result+'.')
   }
   if(closed||!seen.has(row.id))seen.set(row.id,closed)
  }
 }
}
const announceExits=createExitSpeaker(say)
const voiceTest=document.createElement('button')
voiceTest.textContent='تست صدا'
voiceTest.onclick=()=>{
 if(!window.speechSynthesis)return status('پخش گفتار در این مرورگر در دسترس نیست')
 const test=new SpeechSynthesisUtterance('Voice test. Trade alerts are ready.')
 test.lang='en-US'
 test.onerror=()=>status('خطا در پخش صدای انگلیسی')
 window.speechSynthesis.speak(test)
}
$('voice').parentElement.after(voiceTest)
$('voice').onchange=()=>{
 if($('voice').checked)voiceTest.click()
 else window.speechSynthesis?.cancel()
}
function units(x){return f(x)+' USD'}
function toggle(){
 document.querySelectorAll('.accountMode').forEach(button=>{
  const active=connected && feed?.mode===Number(button.dataset.mode)
  button.setAttribute('aria-pressed',String(active))
  button.title=active?'حساب متصل':'حساب غیرفعال'
 })
 controls.forEach(b=>b.disabled=busy||!connected||!feed?.enabled||feed.capture?.busy||feed.mode!==selectedMode)
}
async function bindMode(mode){
 if(busy)return
 if(mode===2&&!confirm('اتصال به حساب واقعی فعال؟ با یک کلیک روی خرید یا فروش، سفارش با سرمایه واقعی ارسال می‌شود.'))return
 selectedMode=mode;connected=false;focusId='';$('editor').replaceChildren()
 await command('bind',{mode})
}
$('management').querySelector('article').insertAdjacentHTML('afterend',`<article><h3>MT5 · MQL5</h3>
 <p id="nativeStatus" dir="auto"></p>
 <small id="nativeHelp"></small><button type="button" id="nativeSwitch" disabled></button></article>`)
$('nativeSwitch').onclick=async()=>{
 if(!feed||busy||!connected||feed.rows.some(r=>!r.end))return
 const native=!feed.nativeMode
 const ok=await command('switchEngine',{native})
 if(!ok)$('nativeHelp').textContent=document.documentElement.lang==='en'?'Check ABEngine and Algo Trading on the matching chart':'اتصال ABEngine و مجوز معامله روی چارت همان نماد را بررسی کنید'
}
let statePending=false,commandEpoch=0
async function command(op,args={}){
 if(busy)return false
 commandEpoch++
 busy=true;toggle()
 try{
  const result=await api(op,args)
  feed=result;connected=true;render();status(feed.error||'')
  if(op==='entry'){tab(1);say('Trade opened')}
  return true
 }catch(e){status(e.message);if(op==='bind')connected=false;return false}
 finally{busy=false;toggle()}
}
function applyQuote(target,tick){
 if(!tick||tick.tickMs<target.tickMs||!(tick.ask>=tick.bid&&tick.bid>0))return
 showTradeQuote(tick)
 Object.assign(target,{tickMs:tick.tickMs,bid:tick.bid,ask:tick.ask,spread:tick.ask-tick.bid})
 if($('price').textContent!==f(tick.bid))$('price').textContent=f(tick.bid)
 const label=window.panelText('اسپرد '+f(target.spread)+' دلار')
 if($('spread').textContent!==label)$('spread').textContent=label
}
function showTradeQuote(tick){
 for(const [id,key] of [['tradeBid','bid'],['tradeAsk','ask']]){
  const label=tick?f(tick[key]):'—'
  if($(id).textContent!==label)$(id).textContent=label
 }
}
async function quickQuote(){
 if(document.hidden||($('home').hidden&&sections[1].hidden)||!connected||busy||!feed?.binding||selectedMode!==feed.mode)return
 const binding=feed.binding
 try{
  const started=Date.now(),tick=await api('quote')
  window.quoteRoundTrip=Date.now()-started
  if(connected&&feed.binding===binding&&selectedMode===feed.mode)applyQuote(feed,tick)
 }catch{
  if(feed?.binding===binding){
   showTradeQuote(null);$('price').textContent='—';$('spread').textContent='—'
   connected=false;toggle();window.dispatchEvent(new Event('quoteLost'))
  }
 }
}
async function quoteLoop(){
 try{await quickQuote()}finally{setTimeout(quoteLoop,window.quoteDelay||200)}
}
async function poll(){
 if(busy||statePending)return
 statePending=true
 const epoch=commandEpoch
 try{
  const next=await api('state',{rendered:!!feed&&$('badge').textContent.includes(modeName(feed.mode))})
  if(epoch!==commandEpoch)return
  if(!connected)status('')
  if(next.error)status(next.error)
  if(feed?.binding===next.binding&&feed.tickMs>next.tickMs)applyQuote(next,feed)
  feed=next;selectedMode=next.mode;connected=true;render()
 }catch(e){
  if(epoch!==commandEpoch)return
  connected=false;status(e.message+' • تنظیمات ← پیشرفته')
  $('cards').lastSource=null
  $('cards').innerHTML='<article>اتصال قطع است؛ مسیر مدیریت قابل تأیید نیست.</article>'
  $('badge').textContent='قطع اتصال'
  showTradeQuote(null);$('price').textContent='—'
 }finally{statePending=false;toggle()}
}
enter=async function(d){
 if(busy||!connected||!feed.enabled||performance.now()-last<2000)return
 const {legs,lot,risk}=estimate()
 if(!lot||!Number.isFinite(risk))return status('حجم و حدها را بررسی کنید')
 last=performance.now()
 await command('entry',{legs,lot,d,release:v('release'),limit:$('mode').selectedIndex?v('size'):null,guard:$('guard').checked,cap:v('cap'),method:$('method').value,gap:v('gap'),step:v('step'),lock:v('lock'),be:v('be'),auto:$('auto').checked,mins:v('mins')})
}
const tradeNotice=document.createElement('p')
tradeNotice.setAttribute('role','status')
$('cards').before(tradeNotice)
const tradeText=(fa,en)=>document.documentElement.lang==='en'?en:fa
const editBox=document.createElement('article')
editBox.id='positionEdit'
editBox.hidden=true
$('cards').before(editBox)
let editing=null
function finishEdit(){
 editing=null;editBox.hidden=true;editBox.replaceChildren()
 $('cards').querySelectorAll('[data-op="edit"]').forEach(b=>b.setAttribute('aria-pressed','false'))
}
function startEdit(r){
 const same=editing?.id===r.id
 finishEdit()
 if(same)return
 const d=r.buy?1:-1,t=tradeText,pip=v('pip')
 let unit=$('dist').selectedIndex&&pip>0?1:0
 const fmt=n=>Number(n.toFixed(8))
 editing={id:r.id,binding:feed.binding}
 editBox.hidden=false
 editBox.innerHTML=`<div class="row"><b>${t('ویرایش پوزیشن','Edit position')} #${r.id}</b>
 <select id="editUnit"><option>${t('دلار / اونس','USD / oz')}</option><option>${t('پیپ','Pips')}</option><option>${t('قیمت طلا','Gold price')}</option></select></div>
 <div class="editEntry">${t('قیمت ورود','Entry price')} <strong dir="ltr">${r.entry}</strong></div>
 <div class="editValues"><label>SL<input id="editSL" type="number" step="any" required></label>
 <label>TP<input id="editTP" type="number" step="any" min="0" required></label>
 <label>${t('تریل','Trail')}<button id="editTrail" type="button"></button></label></div>
 <small id="editHelp"></small>
 <small>${t('ذخیره، سربه‌سر و خروج گروهی این پوزیشن را متوقف می‌کند.','Saving cancels BE and group automation for this leg.')}</small>
 <p id="editError" role="status"></p><div class="grid"><button id="applyEdit">${t('اعمال تغییرات','Apply')}</button><button id="exitEdit">${t('انصراف','Cancel')}</button></div>`
 $('editUnit').selectedIndex=unit
 $('editUnit').options[1].disabled=!(pip>0)
 const scale=()=>unit===1?pip:1
 const read=(key,sign)=>{
  const el=$(key)
  if(el.value==='')return null
  const n=el.valueAsNumber
  if(unit===2||key==='editTP'&&n===0)return n
  return fmt(r.entry+sign*d*n*scale())
 }
 const display=(sl,tp)=>{
  $('editSL').value=sl==null?'':unit===2?sl:fmt(d*(r.entry-sl)/scale())
  $('editTP').value=tp==null?'':unit===2||tp===0?tp:fmt(d*(tp-r.entry)/scale())
  $('editHelp').textContent=unit===2?t('قیمت دقیق حدها را وارد کنید.','Enter exact gold prices.'):t('فاصله از ورود · SL منفی یعنی استاپ در سود.','Distances from entry · Negative SL locks profit.')
  $('editError').textContent=''
 }
 display(r.currentSL||null,r.currentTP||0)
 $('editUnit').onchange=()=>{
  const sl=read('editSL',-1),tp=read('editTP',1)
  unit=$('editUnit').selectedIndex
  display(sl,tp)
 }
 let trail=!!r.plan.trail
 const update=()=>{$('editTrail').setAttribute('aria-pressed',String(trail));$('editTrail').textContent=trail?t('روشن','On'):t('خاموش','Off')}
 update()
 $('editTrail').disabled=!r.plan.group
 $('editTrail').onclick=()=>{trail=!trail;update()}
 $('exitEdit').onclick=finishEdit
 $('applyEdit').onclick=async()=>{
  if(busy||!connected||editing?.binding!==feed.binding)return
  const msg=$('editError'),live=feed.rows.find(x=>x.id===r.id&&!x.end)
  if(!live||live.controlVersion!==r.controlVersion||live.currentSL!==r.currentSL||live.currentTP!==r.currentTP){
   msg.textContent=t('پوزیشن تغییر کرده؛ ویرایش را دوباره باز کنید.','Position changed. Reopen editor.');return
  }
  if(!$('editSL').reportValidity()||!$('editTP').reportValidity())return
  const sl=read('editSL',-1),tp=read('editTP',1)
  if(!Number.isFinite(sl)||!Number.isFinite(tp)||sl<=0||tp<0||d*(live.current-sl)<=0||(!tp&&r.currentTP)||tp&&d*(tp-live.current)<=0){
   msg.textContent=t('حدها نسبت به قیمت فعلی معتبر نیستند.','Invalid levels for the current price.');return
  }
  if(await command('edit',{id:r.id,sl,tp,trail,controlVersion:r.controlVersion||0}))finishEdit()
  else msg.textContent=$('msg').textContent
 }
 $('cards').querySelectorAll('[data-op="edit"]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.id===r.id)))
 editBox.scrollIntoView({block:'nearest'})
}
async function doTrade(id,op){
 const r=feed.rows.find(x=>x.id===id&&!x.end)
 if(!r||busy||!connected)return
 if(feed.nativeMode&&['edit','be'].includes(op)&&feed.nativeVersion!==111){
  tradeNotice.textContent=tradeText('برای ویرایش و سربه‌سر، اتصال ABEngine111 لازم است.','Edit and BE require ABEngine111.');return
 }
 if(op==='edit')return startEdit(r)
 if(editing?.id===id)finishEdit()
 const ok=await command(op,{id,be:r.bePending||v('be'),cancel:!!r.bePending,controlVersion:r.controlVersion||0})
 tradeNotice.textContent=ok?'':$('msg').textContent
}
function tradePath(legs,enabled=true){
 const remaining=legs.filter(l=>!l.end)
 const steps=[],upcoming=[]
 function step(kind,label){steps.push('<li class="'+kind+'">'+label+'</li>')}
 function next(r,level,label){
  const gap=round((level-r.current)*(r.buy?1:-1))
  if(gap>=0)upcoming.push({level,label,gap})
 }
 step('done','ورود انجام شد · '+remaining.length+' از '+legs.length+' پوزیشن باز')
 if(remaining.some(l=>l.manual))step('now',document.documentElement.lang==='en'?'Manual control · automation paused on marked legs':'کنترل دستی · خودکارسازی پوزیشن‌های مشخص‌شده متوقف است')
 if(remaining.every(l=>l.currentSL>0))step('done','حد ضرر همهٔ پوزیشن‌های باز ثبت شده')
 else step('warn','هشدار: حد ضرر ثبت نشده است')
 for(const [i,r] of legs.entries()){
  const p=r.plan,d=r.buy?1:-1
  const label='پوزیشن '+((p.i??i)+1)
  if(r.end){
   const reason=({'Stop loss':'حد ضرر','Take profit':'هدف','Closed':'خروج'})[r.exitReason]||'بسته شد'
   step('done',label+' · '+reason+' در '+f(r.current))
   continue
  }
  if(r.bePending)step('now',label+tradeText(' · خروج در سود ',' · Exit at profit ')+f(r.bePending)+' USD')
  if(r.beFailed)step('warn',label+tradeText(' · خروج سربه‌سر ناموفق؛ وضعیت را بررسی کنید',' · BE exit failed, check position'))
  if(r.currentTP)next(r,r.currentTP,'هدف '+label)
  if(!p.group)continue
  const waiting=p.waitTP1&&!p.stage
  const armed=p.trail||p.auto&&p.override!==false
  if(p.stage>=2&&!r.currentTP)step('done',label+' · هدف نهایی حذف شد')
  if(r.currentSL&&d*(r.currentSL-r.entry)>0)
   step('done',label+' · استاپ در سود، '+f(d*(r.currentSL-r.entry))+' دلار/اونس از ورود')
  if(!enabled)continue
  const release=p.finalLeg&&r.currentTP&&armed?r.entry+(r.currentTP-r.entry)*p.releasePct/100:null
  if(waiting&&(p.auto||p.trail)){
   const level=release&&p.i===0?release:p.first
   if(level&&d*(level-r.current)>0)next(r,level,release===level?'قفل سود و حذف هدف':'قفل سود در هدف اول')
   else step('now',label+' · در انتظار تأیید قفل سود')
  }
  if(release&&(!waiting||p.i===0||d*(release-p.first)>=0))next(r,release,'حذف هدف آخر')
  if(!waiting&&p.trail){
   step('now',label+' · تریل '+fa(p.method)+' فعال')
   if(r.currentSL){
    const gap=p.gap*(p.method==='R multiple'?Math.abs(r.entry-r.sl):1)
    const threshold=r.currentSL+d*(gap+(p.method==='Step'?p.step:.01))
    next(r,d*Math.max(d*threshold,d*(p.lockedAt??r.entry)+.01),'گام بعدی تریل '+label)
   }
  }
 }
 if(!enabled)step('warn','مدیریت پنل غیرفعال است')
 const event=upcoming.sort((a,b)=>a.gap-b.gap||a.label.startsWith('هدف')-b.label.startsWith('هدف'))[0]
 if(event)step('next','در جهت سود · '+event.label+' در '+f(event.level)+' · فاصله '+f(event.gap)+' دلار/اونس')
 else if(!remaining.some(r=>r.currentTP||r.plan.trail))step('now','در انتظار خروج دستی یا حد ضرر')
 return '<ol class="path">'+steps.join('')+'</ol>'
}
function positionCards(s){
 const buckets=new Map()
 for(const r of s.rows){
  const key=r.plan.group||'ticket:'+r.id
  if(!buckets.has(key))buckets.set(key,[])
  buckets.get(key).push(r)
 }
 const html=[]
 for(const legs of buckets.values()){
  const active=legs.filter(r=>!r.end)
  if(!active.length)continue
  legs.sort((a,b)=>(a.plan.i??0)-(b.plan.i??0))
  const first=legs[0],ticket=active[0].id
  const g=s.groups.find(x=>x.id===first.id)
  const total=legs.reduce((a,r)=>a+r.pnl,0)
  const heading=g?'معامله '+tradeCode(g):'ورود #'+first.id
  const body=legs.map((r,index)=>{
   const p=r.plan
   if(r.end)return '<div class="row finished"><small>#'+r.id+' · بسته</small><bdi>'+units(r.pnl)+'</bdi></div>'
   const pressed={be:!!r.bePending,edit:editing?.id===r.id,trail:!!(p.trail||p.auto&&p.override!==false&&!p.stage),auto:!!p.auto}
   const btn=(op,name)=>'<button aria-pressed="'+!!pressed[op]+'" data-op="'+op+'" data-id="'+r.id+'">'+name+'</button>'
   const trailLabel=r.manual?(document.documentElement.lang==='en'?'Manual · enable trail':'دستی · فعال کردن تریل'):p.waitTP1&&!p.stage&&(p.trail||p.auto&&p.override!==false)?'تریل در انتظار':p.trail?'تریل روشن':'تریل خاموش'
   const level=(label,price,empty)=>'<div><span>'+label+'</span><strong dir="ltr">'+(price?f(price):empty)+'</strong>'+(price&&empty?'<bdi>('+f(Math.abs(price-r.entry))+')</bdi>':'')+'</div>'
   return '<div class="position '+tone(r.pnl)+'"><div class="row"><b>پوزیشن '+((p.i??index)+1)+' · '+r.lot+' لات</b><em>'+units(r.pnl)+'</em></div>'+
    '<small>#'+r.id+'</small><div class="tradeLevels">'+level('قیمت ورود',r.entry,'')+level('SL',r.currentSL,'ندارد')+level('TP',r.currentTP,'باز')+'</div>'+
    '<div class="row">'+btn('be',r.bePending?tradeText('انتظار ','Waiting ')+f(r.bePending)+' $':'سربه‌سر')+btn('edit','ویرایش')+(p.group?btn('trail',trailLabel):'')+(p.second&&p.i?btn('auto',p.auto?'خودکار':'دستی'):'')+btn('close','بستن')+'</div></div>'
  }).join('')
  html.push('<article class="tradeCard"><div class="row"><b>'+heading+' · '+(first.buy?'خرید':'فروش')+'</b><bdi class="amount '+tone(total)+'">'+units(total)+'</bdi></div>'+
   '<small>نتیجهٔ کل گروه به دلار حساب · اونس '+f(active[0].current)+'</small>'+tradePath(legs,s.enabled)+
   '<small>اعداد داخل پرانتز، فاصله از ورود به دلار برای هر اونس است.</small>'+body+
   '<div class="row groupTools"><button data-op="journal" data-id="'+ticket+'">ژورنال معامله</button><button data-op="group" data-id="'+ticket+'">عکس گروه</button></div></article>')
 }
 return html.join('')||'<article>پوزیشن بازی روی این نماد وجود ندارد.</article>'
}
$('cards').onclick=event=>{
 const b=event.target.closest('button[data-op]')
 if(!b)return
 const {op,id}=b.dataset
 if(op==='journal')return journal(id)
 if(op==='group')return snap('group',id)
 if(op!=='be')b.classList.add('tradePressed')
 Promise.resolve(doTrade(id,op)).finally(()=>setTimeout(()=>b.classList.remove('tradePressed'),250))
}

const notified=new Set()
render=function(){
 if(!feed)return
 if(feed.groups&&feed.groups.some(g=>!g.number)){
  const byId=[...feed.groups].sort((a,b)=>a.time-b.time||Number(a.id)-Number(b.id))
  byId.forEach((g,i)=>g.number=i+1)
 }
 feed.opened??=performance.timeOrigin/1000
 if(typeof restorePrefs==="function")restorePrefs(feed)
 announceExits(feed)
 const cap=feed.capture
 if(cap&&photosEnabled){
  if(!feed.groups)throw Error('برای ژورنال گروهی، پنل را کامل ببندید و دوباره باز کنید')
  syncExits(feed)
  $('captureState').textContent=cap.message
  $('snapBefore').textContent=cap.pending?'تعویض عکس ورود بعدی':'عکس قبل از ورود'
  $('discard').hidden=!cap.pending
  if(cap.revision!==captureRev||feed.groups.some(g=>g.id===focusId&&g.end&&!mountedClosed)){
   captureRev=cap.revision
   if(focusId&&document.querySelector('.chartGroup')){
    document.querySelector('.chartGroup').remove()
    mountCharts(focusId)
   }
  }
 }
 const s=feed,active=s.rows.filter(r=>!r.end)
 $('badge').textContent=(s.enabled?'● ':'غیرفعال · ')+modeName(s.mode)+(s.nativeMode?' · MQL5':'')
 if($('nativeSwitch')){
  const en=document.documentElement.lang==='en'
  $('nativeSwitch').textContent=s.nativeMode?(en?'Switch to Python':'انتقال به پایتون'):(en?'Connect MQL5 engine':'اتصال موتور مستقل MQL5')
  $('nativeSwitch').disabled=active.length>0
  $('nativeHelp').textContent=en?'Switch only while flat. Attach ABEngine on the same gold chart. Keep MT5 running. Manage external positions in MT5.':'تغییر موتور فقط بدون پوزیشن باز طلا. ABEngine را به چارت همان نماد وصل کنید و MT5 را باز نگه دارید. معاملات خارج از پنل را در MT5 مدیریت کنید.'
  $('nativeStatus').textContent=s.nativeMode&&s.nativeOnline&&s.nativeVersion!==111?tradeText('نسخه ناسازگار · ABEngine111 لازم است','Incompatible EA · ABEngine111 required'):s.nativeMode?(s.nativeOnline?'MQL5 1.11 ● '+(en?'Connected':'متصل'):'MQL5 ⚠ '+(en?'Disconnected. Check MT5':'اتصال قطع است، متاتریدر را بررسی کنید')):'Python · '+(en?'Panel must stay open':'پنل باید باز بماند')
 }
 $('badge').className=s.mode===2?'real':'demo'
 $('accType').textContent=modeName(s.mode)
 $('balance').textContent=units(s.balance)
 $('broker').textContent=s.broker
 $('instrument').textContent=s.symbol
 $('tradeSymbol').textContent=s.symbol
 showTradeQuote(s)
 $('price').textContent=f(s.bid)
 $('spread').textContent='اسپرد '+f(s.spread)+' دلار'
 $('count').textContent=new Set(active.map(r=>r.plan.group||r.id)).size+' معامله · '+active.length+' پوزیشن'
 $('openRisk').textContent=s.risk===null?'بدون استاپ':units(s.risk)
 $('dashboard').className=tone(s.net)
 for(const [id,value] of [['pl',s.floating],['session',s.net]]){
  $(id).textContent=units(value);$(id).style.color=value>0?'var(--plus)':value<0?'var(--minus)':'inherit'
 }
 for(const r of active){
  const p=r.plan
  if(p.mins>0&&Date.now()/1000>r.time+60*p.mins&&!notified.has(r.id)){notified.add(r.id);say('Time alert for '+r.id)}
 }
 if(editing&&(editing.binding!==s.binding||!active.some(x=>x.id===editing.id)))finishEdit()
 if(s.nativeMode&&s.nativeVersion!==111){
  tradeNotice.dataset.compat='1'
  tradeNotice.textContent=tradeText('سربه‌سر و ویرایش به ABEngine111 نیاز دارند. نسخه یا اتصال اکسپرت را بررسی کنید.','BE and Edit require ABEngine111. Check the EA and connection.')
 }else if(tradeNotice.dataset.compat){tradeNotice.textContent='';delete tradeNotice.dataset.compat}
 const cards=positionCards(s)
 if($('cards').lastSource!==cards||!$('cards').children.length){$('cards').lastSource=cards;$('cards').innerHTML=cards}
 if(focusId)refreshMembers(s.groups.find(g=>g.id===focusId))
 showHistory(s)
}
function refreshMembers(r){
 if(!$('memberRows')||!r)return
 $('memberRows').innerHTML=r.members.map(p=>'<div class="row"><small>#'+p.id+' · '+p.lot+' لات</small><small>'+(p.end?'بسته':'باز')+' · '+units(p.pnl)+'</small></div>').join('')+'<p>حجم کل '+r.lot+' لات · '+units(r.pnl)+'</p>'
 for(const ev of r.events||[]){
  const el=document.createElement('small')
  el.dir='ltr'
  el.style.display='block'
  el.textContent=new Date(ev.at*1000).toLocaleString()+' · #'+ev.ticket+' · '+ev.kind+' | SL / TP / Lot '+ev.before.join(' / ')+' → '+ev.after.join(' / ')
  $('memberRows').append(el)
 }
}
function extra(r){
 const when=new Date(r.time*1000)
 return {symbol:r.symbol||feed.symbol,session:schedule(when).active.map(a=>a.name).join(' + ')||'خارج سشن',duration:Math.floor(((r.end||Date.now()/1000)-r.time)/60),result:!r.end?'باز':r.pnl>0?'سود':r.pnl<0?'ضرر':'سربه‌سر'}
}
function journal(id){
 const group=feed.groups.find(g=>g.members.some(p=>p.id===id))
 if(!group)return status('در انتظار تأیید اطلاعات معامله')
 id=group.id
 closeJournal()
 tab(3);focusId=id
 const r=feed.groups.find(x=>x.id===id)
 $('editor').innerHTML='<article><h3>معامله '+tradeCode(r)+' · '+r.count+' پوزیشن</h3><button class="closeJournal" onclick="closeJournal()">بستن ×</button><div id="memberRows"></div>'+noteLabels.map((l,i)=>'<label>'+l+'<textarea id="note'+i+'" maxlength="450" rows="3"></textarea></label>').join('')+'<div class="row"><button onclick="saveNotes(true)">ذخیره و بستن</button><button onclick="xlsx(focusId)">اکسل معامله</button><button onclick="xlsx(focusId,true)">PDF فرم‌دار</button><button onclick="picture()">تصویر</button></div></article>'
 refreshMembers(r)
 const draft=noteDrafts.get(draftKey(id))
 const values=draft||r.notes
 values.forEach((v,i)=>$('note'+i).value=v)
 if(draft)status('پیش‌نویس این نشست بازیابی شد؛ برای ثبت، ذخیره و بستن را بزنید')
 mountCharts(id)
 $('editor').scrollIntoView()
}
async function saveNotes(collapse=false){
 if(!focusId)return true
 const notes=noteLabels.map((_,i)=>$('note'+i).value)
 const id=focusId,key=draftKey(id)
 if(busy){status('لطفاً دوباره ذخیره کنید');return false}
 const ok=await command('notes',{id,notes})
 if(ok){
  if(JSON.stringify(noteDrafts.get(key))===JSON.stringify(notes))noteDrafts.delete(key)
  if(collapse&&focusId===id&&notes.every((note,i)=>$('note'+i).value===note))closeJournal(true)
  status('یادداشت ذخیره شد')
 }
 return ok
}
function file(url,name){const a=document.createElement('a');a.href=url;a.download=name;a.click()}
async function xlsx(id,form=false){
 if(!await saveNotes())return
 try{
  const items=id?feed.groups.filter(g=>g.id===id):historyRows(feed)
  if(!items.length)return status('در این بازه معامله‌ای وجود ندارد')
  if(!id&&!feed.archive)return status('برای خروجی بازه، پنل را یک‌بار مجدداً اجرا کنید')
  const extraData=Object.fromEntries(items.map(r=>[r.id,extra(r)]))
  const url=URL.createObjectURL(await api(form?'pdf':'excel',{id,ids:items.map(r=>r.id),extra:extraData}))
  file(url,(id?journalName(items[0]):'Journal-History')+(form?'.pdf':'.xlsx'));setTimeout(()=>URL.revokeObjectURL(url),5000)
 }catch(e){status(e.message)}
}
async function picture(){
 const id=focusId
 if(!await saveNotes())return
 const r=feed.groups.find(t=>t.id===id),x=extra(r)
 const photos=photosEnabled?await loadPhotos(r.id):[]
 const canvas=document.createElement('canvas');canvas.width=1440;canvas.height=1920+photos.filter(Boolean).length*864+(r.count>1?r.count*90:0)
 const c=canvas.getContext('2d');c.scale(1.5,1.5);c.direction=document.documentElement.dir
 const dark=$('reportTheme').value==='dark'
 const palette=dark?{'#fff':'#091827','#eff4fa':'#192f43','#f4f7fb':'#192f43','#ffe9d1':'#204858'}:{}
 function box(a,b,w,h,color){c.fillStyle=palette[color]||color;c.beginPath();c.roundRect(a,b,w,h,14);c.fill()}
 function text(t,a,b,w,size=19,color=dark?'#eef6ff':'#142840'){c.fillStyle=color;c.font='bold '+size+'px Tahoma';c.textAlign='center';c.fillText(window.panelText(String(t)),a,b,w)}
 box(0,0,960,1280,'#fff');box(24,22,912,96,'#10253f');text('ژورنال معاملاتی',665,84,465,38,'white');box(42,40,306,60,'#ed821a');text('معامله '+tradeCode(r)+' · '+r.count+' پوزیشن',195,79,280,23,'white')
 const date=new Date(r.time*1000).toLocaleString(document.documentElement?.lang==='en'?'en-GB':'fa-IR',{timeZone:'Asia/Tehran',dateStyle:'short',timeStyle:'short'})
 function fields(y,items){items.forEach(([k,v],i)=>{const a=720-232*i;box(a,y,214,105,'#eff4fa');text(k,a+107,y+34,200,17);text(v,a+107,y+79,202,19)})}
 fields(145,[['تاریخ و ساعت تهران',date],['نماد',x.symbol],['نوع معامله',r.buy?'خرید':'فروش'],['سشن',x.session]])
 const rr=r.rr??'—'
 fields(725,[['قیمت ورود',r.entry],['حد ضرر اولیه',r.sl??'چند سطح'],['هدف اولیه',r.tp??'چند سطح'],['پاداش به ریسک',rr]])
 fields(846,[['حجم معامله',r.lot],['مدت (دقیقه)',x.duration],['نتیجه',x.result],['سود / زیان',units(r.pnl)]])
 noteLabels.forEach((label,i)=>{
  const a=i===3?24:640-308*i,y=i===3?977:277,w=i===3?912:295,h=i===3?243:422
  box(a,y,w,h,'#f4f7fb');box(a,y,w,58,'#ffe9d1');text(label,a+w/2,y+38,w-20,20)
  let size=22,lines
  do{
   c.font='bold '+size+'px Tahoma';lines=[]
   for(const paragraph of r.notes[i].split('\n')){
    let line=''
    for(const ch of paragraph){if(c.measureText(line+ch).width>w-32){lines.push(line);line=''}line+=ch}
    if(line)lines.push(line)
   }
   if(lines.length*(size+6)<h-76)break
  }while(--size>6)
  c.textAlign='center';lines.forEach((line,j)=>c.fillText(line,a+w/2,y+82+j*(size+6),w-30))
 })
 c.textAlign='center';c.fillStyle=dark?'#83e7da':'#175a67';c.font='bold 17px Tahoma';c.fillText($('traderName').defaultValue,480,138,835)
 let y=1280
 if(r.count>1)for(const leg of r.members){
  box(0,y,960,60,'#eff4fa')
  text('#'+leg.id+'    '+leg.lot+' lot    Entry '+leg.entry+'    SL '+leg.sl+'    TP '+leg.tp+'    '+units(leg.pnl),480,y+36,900,18)
  y+=60
 }
 for(const [i,img] of photos.entries()){
  if(!img)continue
  box(0,y,960,576,'#fff');box(24,y+8,912,44,'#ffe9d1')
  text(chartTitles[i],480,y+38,850)
  const scale=Math.min(912/img.width,506/img.height)
  c.fillStyle='#102840'
  c.fillRect(24,y+59,912,506)
  c.drawImage(img,480-img.width*scale/2,y+312-img.height*scale/2,img.width*scale,img.height*scale)
  y+=576
 }
 file(canvas.toDataURL('image/png'),journalName(r)+'.png')
}


const chartTitles=['چارت قبل از ورود','چارت خروج نهایی']
async function loadPhotos(id){
 const data=await api(id==='next'?'pending':'charts',{id})
 return Promise.all(data.map(async raw=>{
  if(!raw)return null
  const img=new Image()
  img.src='data:image/jpeg;base64,'+raw
  await img.decode()
  return img
 }))
}
let mountedClosed=false
async function mountCharts(id){
 if(!photosEnabled)return
 mountedClosed=!!feed.groups.find(g=>g.id===id)?.end
 const group=document.createElement('div')
 group.className='chartGroup'
 group.innerHTML='<h3>تصاویر چارت</h3><p>برای چسباندن عکس، کادر موردنظر را انتخاب کنید و Ctrl + V بزنید. عکس‌ها خودکار روی همین سیستم ذخیره می‌شوند.</p>'
 $('editor').querySelector('article > .row').before(group)
 const binding=feed.binding
 try{
  const pictures=await loadPhotos(id)
  const progress=await api('progress',{id})
  if(progress){
   const download=document.createElement('button')
   download.textContent='دانلود عکس میانی گروه'
   download.onclick=()=>file('data:image/jpeg;base64,'+progress,'Progress-'+id+'.jpg')
   group.append(download)
  }
  chartTitles.forEach((title,slot)=>{
   if(slot===1&&!feed.groups.find(g=>g.id===id)?.end){
    group.insertAdjacentHTML('beforeend','<p>تصویر خروج پس از بسته شدن آخرین پوزیشن فعال می‌شود.</p>')
    return
   }
   const card=document.createElement('div')
   card.tabIndex=0;card.className='chartSlot'
   card.innerHTML='<b>'+title+'</b><div class="shot"></div><input hidden type="file" accept="image/png,image/jpeg,image/webp"><div class="row"><button>انتخاب عکس</button><button>حذف</button></div><small></small>'
   group.append(card)
   const snip=document.createElement('button')
   snip.textContent='برش صفحه'
   snip.onclick=()=>{if(!pictures[slot]||confirm('تصویر جایگزین شود؟'))snap('single',id,slot)}
   card.querySelector('.row').append(snip)
   const [pick,remove]=card.querySelectorAll('button'),input=card.querySelector('input'),note=card.querySelector('small'),shot=card.querySelector('.shot')
   function show(img){
    shot.replaceChildren(img||'برای چسباندن اینجا کلیک کنید')
    remove.hidden=!img
    pick.textContent=img?'تعویض عکس':'انتخاب عکس'
   }
   show(pictures[slot])
   async function upload(file){
    if(pick.disabled||!card.isConnected)return
    pick.disabled=remove.disabled=true
    note.textContent='در حال ذخیره…'
    try{
     let image=null,preview=null
     if(file){
      if(!['image/png','image/jpeg','image/webp'].includes(file.type))throw Error('فرمت عکس باید PNG، JPEG یا WebP باشد.')
      const src=await createImageBitmap(file)
      const canvas=document.createElement('canvas'),scale=Math.min(1,2400/Math.max(src.width,src.height))
      canvas.width=Math.round(src.width*scale);canvas.height=Math.round(src.height*scale)
      const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height)
      ctx.drawImage(src,0,0,canvas.width,canvas.height);src.close()
      preview=new Image();preview.src=canvas.toDataURL('image/jpeg',.94);image=preview.src.split(',')[1]
     }
     if(!card.isConnected||binding!==feed.binding)throw Error('پوزیشن تغییر کرده است')
     await api('attach',{id,slot,image,binding})
     pictures[slot]=preview;show(preview);note.textContent=file?'ذخیره شد':'حذف شد'
    }catch(e){note.textContent=e.message}
    finally{pick.disabled=remove.disabled=false;input.value=''}
   }
   shot.onclick=()=>card.focus()
   pick.onclick=()=>input.click()
   input.onchange=()=>{if(input.files[0])upload(input.files[0])}
   remove.onclick=()=>{if(confirm('عکس این بخش حذف شود؟'))upload(null)}
   card.onpaste=e=>{const img=[...e.clipboardData.files].find(f=>f.type.startsWith('image/'));if(img){e.preventDefault();upload(img)}}
  })
 }catch(e){group.append('بارگذاری عکس‌ها انجام نشد. پنل را ببندید و دوباره باز کنید.')}
}
toggle();window.addEventListener('DOMContentLoaded',()=>{poll();setInterval(poll,1200);quoteLoop()})

async function syncCalendar(){
 let delay=900000
 try{
  const result=await api('calendarStatus')
  if(result.busy)delay=5000
  let meta=document.querySelector('meta[name="calendar-time"]')
  if(result.stamp&&Number(meta?.content)!==result.stamp){
   if(!meta){meta=document.createElement('meta');meta.name='calendar-time';document.head.append(meta)}
   meta.content=String(result.stamp)
   reloadNews()
  }
 }catch{}
 setTimeout(syncCalendar,delay)
}
syncCalendar()
