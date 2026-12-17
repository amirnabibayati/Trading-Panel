;(()=>{
 const box=$('learningBox')
 let current,account,lang,source='journal',comparison=0,loading=false,dirty=false
 const t=(fa,en)=>lang==='en'?en:fa
 function build(){
  comparison=0;dirty=false;current=null
  box.innerHTML=`
  <label>${t('حافظه مستقل','Independent memory')}<select id="learnSource">
   <option value="journal">${t('رفتار من · ژورنال','My trades · Journal')}</option>
   <option value="market">${t('رفتار بازار · مجازی','Market · Simulated')}</option>
  </select></label>
  <small>${source==='journal'?t('هر ورود گروهی بسته یک نمونه است.','Each closed group counts once.'):t('سیگنال تأییدشدهٔ پایتون، یک بار در هر کندل و جهت. حدهای ثابت و قیمت‌های مشاهده‌شده، بدون کارمزد و تریل.','Aligned Python signals once per candle and side. Observed quotes and fixed stops and targets, without fees or trailing.')}</small>
  <p id="learnInfo"></p>
  <label>${t('برنامه آموزش','Training schedule')}<select id="learnMode">
  ${[['manual','دستی','Manual'],['daily','روزانه','Daily'],['weekly','هفتگی','Weekly'],['count','تعداد نمونه جدید','New sample count'],['off','فقط ذخیره','Record only']].map(([v,f,e])=>'<option value="'+v+'">'+t(f,e)+'</option>').join('')}
  </select></label>
  <input id="learnN" type="number" min="1" max="10000" value="50" hidden>
  <small>${t('آموزش زمان‌بندی‌شده فقط با پنل باز، داده جدید و بدون پوزیشن باز انجام می‌شود. حداقل ۲۰ نمونه آموزش و ۱۰ نمونه ارزیابی لازم است.','Scheduled training requires a running panel, new data and no open positions. Minimum 20 training and 10 evaluation samples.')}</small>
  <div class="grid">
  <button type="button" id="learnSave">${t('ذخیره برنامه','Save schedule')}</button>
  <button type="button" id="learnTrain">${t('شروع یادگیری','Train now')}</button>
  </div>
  <p id="learnMsg" role="status"></p>
  <button type="button" id="learnCompare">${t('مقایسه نتایج','Compare results')}</button>
  <div id="learnReport"></div>
  <div class="grid">
  <button type="button" id="learnAccept" hidden>${t('تأیید و فعال‌سازی','Approve and activate')}</button>
  <button type="button" id="learnReject" hidden>${t('حفظ مدل فعلی','Keep current')}</button>
  </div>
  <div id="learnHistory" hidden>
  <label>${t('نسخهٔ قبلی','Earlier version')}<select id="learnTarget"></select></label>
  <button type="button" id="learnRollback">${t('بازگشت به نسخه انتخابی','Roll back to selection')}</button>
  </div>
  <div class="grid">
  <button type="button" id="learnRestore" hidden></button>
  <button type="button" id="learnPrune" hidden></button>
  </div>`
  $('learnSource').value=source
  $('learnSource').onchange=e=>{source=e.target.value;build();request()}
  $('learnMode').onchange=()=>{dirty=true;$('learnTrain').disabled=true;$('learnN').hidden=$('learnMode').value!=='count'}
  $('learnN').oninput=()=>dirty=true
  $('learnCompare').onclick=()=>request('compare')
  for(const a of ['Save','Train','Accept','Reject','Rollback','Restore','Prune']){
   $('learn'+a).onclick=()=>request(a.toLowerCase())
  }
  box.querySelectorAll('button').forEach(b=>b.disabled=true)
 }
 function render(s){
  current=s
  const ver=n=>n?'v'+n:t('بدون فیلتر','Unfiltered')
  if(!dirty){$('learnMode').value=s.mode;$('learnN').value=s.count;$('learnN').hidden=s.mode!=='count'}
  $('learnInfo').textContent=t('تکمیل‌شده ','Completed ')+s.total+t(' · باز ',' · Open ')+s.opened+t(' · جدید ',' · New ')+s.fresh+
   t(' · فعال ',' · Active ')+ver(s.active)+(s.pending?t(' · منتظر تأیید ',' · Pending ')+ver(s.pending):'')+
   (s.created?t(' · آخرین آموزش ',' · Last trained ')+new Date(s.created*1000).toLocaleString():'')
  const msg={short:t('نمونه مستقل کافی نیست.','Insufficient independent samples.'),same:t('داده جدیدی نیست.','No new data.'),failed:t('آموزش ناموفق بود','Training failed')}
  $('learnMsg').textContent=s.issue?t('خطا در ذخیره حافظه','Storage error'):s.busy?t('در حال پردازش…','Working…'):msg[s.message]||''
  $('learnTrain').disabled=s.busy||!!s.pending||s.mode==='off'||dirty
  $('learnSave').disabled=s.busy
  $('learnCompare').disabled=!s.last
  const select=$('learnTarget')
  $('learnHistory').hidden=!!s.pending||!s.history.length
  if(select.dataset.ids!==s.history.join(',')){
   select.dataset.ids=s.history.join(',')
   select.replaceChildren(...s.history.map(v=>new Option(ver(v),v)))
  }
  $('learnRestore').hidden=!!s.pending||!s.forward?.length
  $('learnRestore').textContent=t('بازگردانی ','Restore ')+ver(s.forward?.[0])
  $('learnPrune').hidden=!s.newer
  $('learnPrune').textContent=t('حذف نسخه‌های جدیدتر','Delete newer versions')+' ('+s.newer+')'
  $('learnAccept').hidden=$('learnReject').hidden=!s.pending||comparison!==s.pending
  for(const a of ['Accept','Reject','Rollback','Restore','Prune'])$('learn'+a).disabled=s.busy
  const out=$('learnReport')
  out.replaceChildren()
  if(!s.last||comparison!==s.last)return
  const r=s.report
  const row=(...values)=>{
   const div=document.createElement('div')
   div.style.cssText='display:grid;grid-template-columns:1.6fr 1fr 1fr;gap:4px;padding:4px;border-bottom:1px solid #8883'
   for(const v of values){const el=document.createElement('small');el.textContent=v??'—';div.append(el)}
   out.append(div)
  }
  row(t('آموزش / تست','Fit / Test')+' '+r.fit+'/'+r.test,ver(r.base),ver(s.last))
  for(const [k,f,e] of [['n','تعداد','Trades'],['rate','برد ٪','Win %'],['net','خالص $','Net $'],['mean','میانگین $','Mean $'],['drawdown','افت $','Drawdown $'],['pf','ضریب سود','Profit factor']]){
   const fmt=a=>k==='rate'?(a.n?(a.wins*100/a.n).toFixed(1):'—'):a[k]
   row(t(f,e),fmt(r.old),fmt(r.new))
  }
  out.append(t('نتیجهٔ تاریخی است. مدل فقط برآورد نشان می‌دهد و سفارش را تغییر نمی‌دهد.','Historical evaluation. Models display estimates only and never alter orders.'))
 }
 async function request(action='status'){
  if(loading||!feed?.binding||feed.binding!==account)return
  const key=account,src=source,s=current
  const confirmed=['accept','reject','rollback','restore','prune'].includes(action)
  const target=action==='rollback'?Number($('learnTarget').value):s?.forward?.[0]
  if(confirmed){
   let prompt=$('learnSource').selectedOptions[0].text+' · '+$('learn'+action[0].toUpperCase()+action.slice(1)).textContent
   if(action==='rollback')prompt+=' · '+$('learnTarget').selectedOptions[0].text
   if(action==='accept'||action==='reject')prompt+=' v'+s.pending
   if(action==='prune'){
    const active=s.active?'v'+s.active:t('بدون فیلتر','Unfiltered')
    if(!s.active)prompt+='\n'+t('همهٔ نسخه‌ها و گزارش‌های این حافظه برای همیشه حذف می‌شوند. نمونه‌های آموزشی حفظ می‌شوند.','Permanently delete ALL versions and reports in this memory. Training samples are kept.')
    else prompt+='\n'+t('نسخه فعال حفظ می‌شود. تمام مدل‌ها و گزارش‌های جدیدتر تا نسخه ','Keep active selection. Permanently delete newer models and reports through v')+s.last+
      t(' برای همیشه حذف می‌شوند. نمونه‌های آموزشی حفظ می‌شوند.','; training samples are kept.')+'\n'+active
   }
   if(!confirm(prompt+'؟'))return
  }
  loading=true
  try{
   const r=await api('learning',{source:src,action,confirmed,active:s?.active,pending:s?.pending,target,last:s?.last,newer:s?.newer,compared:comparison,modeName:$('learnMode').value,threshold:+$('learnN').value})
   if(feed?.binding!==key||src!==source)return
   if(action==='compare')comparison=r.last
   if(action==='save')dirty=false
   if(confirmed)comparison=0
   render(r)
  }catch(e){$('learnMsg').textContent=e.message}
  finally{loading=false}
 }
 function poll(){
  if(account!==feed?.binding||lang!==document.documentElement.lang){
   lang=document.documentElement.lang;account=feed?.binding;build()
  }
  if(!document.hidden&&box.getClientRects().length&&!busy)request()
 }
 $('savePrefs').addEventListener('click',()=>{if(!$('aiSettings').hidden&&dirty)request('save')})
 poll()
 setInterval(poll,2500)
})()
