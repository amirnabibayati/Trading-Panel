;(()=>{
 const tr=(fa,en)=>document.documentElement.lang==='en'?en:fa
 const performanceBox=document.createElement('article')
 performanceBox.innerHTML=`
 <h3>عملکرد و منابع سیستم</h3>
 <label>حالت عملکرد<select id="labProfile"><option value="eco">سبک</option><option value="balanced" selected>متعادل</option><option value="fast">سریع</option><option value="custom">سفارشی</option></select></label>
 <div class="grid"><label>قیمت خانه (میلی‌ثانیه)<input id="labQuote" type="number" min="100" max="1000" value="200"></label>
 <label>بررسی پایتون (ثانیه)<input id="labSignal" type="number" min="3" max="18" value="12"></label></div>
 <small>زمان‌بندی سفارش و مدیریت حدها مستقل است.</small>
 <button type="button" id="labSave">ذخیره عملکرد</button>
 <p dir="ltr" id="labUsage"></p>
 <small role="status" id="performanceStatus"></small>`
 $('aiSettings').append(performanceBox)
 sections[2].querySelector('.tabs').insertAdjacentHTML('beforeend','<button type="button" id="learningTab" onclick="settingsTab(6)">یادگیری</button>')
 $('aiSettings').insertAdjacentHTML('afterend','<div hidden id="learningPage"><article id="researchLab"></article></div>')
 const box=$('researchLab')
 box.innerHTML=`<h3>یادگیری و بهینه‌سازی</h3>
 <div class="grid"><div id="learningBox" style="grid-column:1/-1"></div>

 <button type="button" data-task="test">بک‌تست ژورنال</button>
 <button type="button" data-task="report">گزارش رفتار معاملاتی</button></div>
 <label>موضوع بررسی<select id="labTopic"><option value="behavior">روش معاملاتی</option><option value="engine">موتور دستیار</option><option value="panel">عملکرد پنل</option></select></label>
 <label>تحلیل عمیق<select id="labProvider"><option value="off">خاموش</option><option value="ollama">Ollama</option><option value="codex">ChatGPT · Codex</option></select></label>
 <small>با اجرای تحلیل، آمار تجمیعی معاملات و کارایی به موتور انتخابی داده می‌شود. Codex آنلاین است. پیشنهادها خودکار اعمال نمی‌شوند.</small>
 <button type="button" id="labDeep" disabled>اجرای تحلیل عمیق</button>
 <p id="labResult" style="white-space:pre-wrap;overflow-wrap:anywhere" dir="auto" role="status"></p>`

 const profile=$('labProfile'),quote=$('labQuote'),signal=$('labSignal'),result=$('labResult'),provider=$('labProvider')
 let running=false,key,seq=0
 function buttons(){
  box.querySelectorAll('[data-task]').forEach(b=>b.disabled=running)
  $('labDeep').disabled=running||provider.value==='off'
 }
 function change(){
  const preset={eco:[450,16],balanced:[200,12],fast:[120,5]}[profile.value]
  quote.disabled=signal.disabled=!!preset
  if(preset){quote.value=preset[0];signal.value=preset[1]}
 }
 profile.onchange=change
 provider.onchange=buttons
 async function request(op,task){
  const n=++seq,account=feed?.binding
  if(op==='labRun'){running=true;buttons();result.textContent=tr('در حال اجرا…','Running…')}
  try{
   const s=await api(op,{task,memory:$('learnSource')?.value,version:Number($('learnManagement')?.dataset.version),profile:profile.value,quote:+quote.value,signal:+signal.value,provider:provider.value,ms:window.quoteRoundTrip})
   if(n!==seq||(op!=='labConfig'&&account!==feed?.binding))return
   if(op==='labConfig'||op==='labSave'){
    profile.value=s.profile;quote.value=s.quote;signal.value=s.signal;window.quoteDelay=s.quote;change()
    if(op==='labSave')$('performanceStatus').textContent=tr('ذخیره شد','Saved')
    return
   }
   $('labUsage').textContent='CPU '+(s.cpu??'—')+'% · RAM '+(s.ram??'—')+'% · '+(s.freeMB??'—')+' MB free · Last quote RTT '+(window.quoteRoundTrip??'—')+' ms'
   running=s.busy
   if(s.busy)result.textContent=tr('در حال اجرا…','Running…')
   else if(s.failed)result.textContent=tr('اجرا ناموفق بود. موتور انتخابی و ژورنال را بررسی کنید.','Check provider and journal.')
   else if(s.text)result.textContent=s.text
  }catch(e){if(n===seq){running=false;$(op==='labSave'||op==='labConfig'?'performanceStatus':'labResult').textContent=e.message}}
  finally{buttons()}
 }
 $('labSave').onclick=()=>request('labSave')
 $('savePrefs').addEventListener('click',()=>{if(!$('aiSettings').hidden)request('labSave')})
 box.addEventListener('click',event=>{
  if(event.target.id!=='managementAI')return
  if(provider.value==='off'){
   result.textContent=tr('ابتدا موتور تحلیل عمیق را انتخاب کنید','Select a deep analysis provider first')
   provider.focus()
  }else if(!running){
   request('labRun','management')
   result.scrollIntoView({block:'nearest'})
  }
 })
 $('labDeep').onclick=()=>request('labRun',$('labTopic').value)
 box.querySelectorAll('[data-task]').forEach(b=>b.onclick=()=>request('labRun',b.dataset.task))
 change()
 request('labConfig')
 setInterval(()=>{
  if(key!==feed?.binding){key=feed?.binding;result.textContent='';running=false;buttons()}
  if(key&&!document.hidden&&(box.getClientRects().length||performanceBox.getClientRects().length)&&!busy)request('labStatus')
 },3000)
})()
