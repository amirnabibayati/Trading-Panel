;(()=>{
 const box=$('learningBox')
 let current,account,lang,source='journal',comparison=0,loading=false,dirty=false
 const t=(fa,en)=>lang==='en'?en:fa
 function build(){
  comparison=0;dirty=false;current=null
  box.innerHTML=`
  <div>${t('حافظه آموزش و بهینه‌سازی','Training and optimization data')}</div>
  <input hidden id="learnSource">
  <div id="memoryChoices" class="grid" style="grid-template-columns:repeat(3,1fr)">
   <button type="button" value="journal">${t('ژورنال','Journal')}</button>
   <button type="button" value="market">${t('بازار مجازی','Simulation')}</button>
   <button type="button" value="combined">${t('هر دو · مشترک','Both · Combined')}</button>
  </div>
  <small>${source==='combined'?t('یک مدل از مجموع دو حافظه. هر نمونه یک رأی دارد و داده‌های مجازی بدون تریل و کارمزد هستند.','One model from both memories. Each sample has equal weight. Simulations exclude trailing and fees.'):source==='journal'?t('هر ورود گروهی بسته یک نمونه است.','Each closed group counts once.'):t('سیگنال‌های مجازی با حد ثابت، بدون کارمزد و تریل.','Simulations with fixed exits, no fees or trailing.')}</small>
  <p id="learnInfo"></p>
  <div>${t('الگوریتم آموزش','Training algorithm')}</div>
  <input hidden id="learnEngine">
  <div class="grid" id="engineChoices">
   <button type="button" value="stats">${t('آماری سبک','Statistical')}</button>
   <button type="button" value="sklearn">Random Forest</button>
   <button type="button" value="lightgbm">LightGBM</button>
   <button type="button" value="river">River</button>
  </div>
  <small id="engineHint"></small>
  <label>${t('برنامه آموزش','Training schedule')}<select id="learnMode">
  ${[['manual','دستی','Manual'],['daily','روزانه','Daily'],['weekly','هفتگی','Weekly'],['count','تعداد نمونه جدید','New sample count'],['off','فقط ذخیره','Record only']].map(([v,f,e])=>'<option value="'+v+'">'+t(f,e)+'</option>').join('')}
  </select></label>
  <label>${t('ثبت قیمت پس از خروج نهایی (دقیقه)','Record quotes after final exit (minutes)')}<input id="learnPost" type="number" min="0" max="1440" step="1" value="15"></label>
  <small>${t('۰ تا ۱۴۴۰ دقیقه · صفر فقط ثبت پس از خروج را خاموش می‌کند. برای خروج‌های بعدی همین حافظه اعمال می‌شود. پنل باید باز و متصل باشد.','0–1440 min · Zero disables only post-exit capture. Applies to future exits in this memory. Keep the panel open and connected.')}</small>
  <p id="pathCount"></p>
  <input id="learnN" type="number" min="1" max="10000" value="50" hidden>
  <small>${t('آموزش زمان‌بندی‌شده فقط با پنل باز، داده جدید و بدون پوزیشن باز انجام می‌شود. حداقل ۲۰ نمونه آموزش و ۱۰ نمونه ارزیابی لازم است.','Scheduled training requires a running panel, new data and no open positions. Minimum 20 training and 10 evaluation samples.')}</small>
  <div class="grid">
  <button type="button" id="learnSave">${t('ذخیره تنظیمات آموزش','Save training settings')}</button>
  <button type="button" id="learnTrain">${t('شروع یادگیری','Train now')}</button>
  </div>
  <details style="margin:10px 0">
   <summary style="cursor:pointer">${t('انتقال مدل بین سرور و لپ‌تاپ','Transfer model between server and laptop')}</summary>
   <small>${t('فایل شامل مدل، ویژگی‌های بازار و سود و زیان نمونه‌های ارزیابی است. فقط فایل مطمئن همین حافظه را باز کنید.','Includes model, market features and evaluation P/L. Use only a trusted file from the same memory.')}</small>
   <button id="exportActive" type="button">${t('دریافت مدل فعال','Export active')}</button>
   <button id="exportPending" type="button">${t('دریافت مدل پیشنهادی','Export candidate')}</button>
   <button id="importModel" type="button">${t('ورود فایل برای مقایسه','Import for comparison')}</button>
   <input type="file" id="modelFile" accept=".abmodel" hidden>
   <p role="status" id="fileStatus"></p>
  </details>
  <p id="learnMsg" role="status"></p>
  <button type="button" id="learnCompare">${t('مقایسه نتایج','Compare results')}</button>
  <div id="learnReport"></div>
  <details id="learnManagement" hidden>
   <summary style="cursor:pointer;font-weight:bold;padding:10px 0">${t('گزارش مدیریت معامله پس از آموزش','Post-training management review')}</summary>
   <div id="managementData" style="white-space:pre-line;line-height:1.9"></div>
   <small>${t('تحلیل تکمیلی با موتور انتخابی پایین صفحه، فقط با کلیک شما. Codex آمار تجمیعی را آنلاین دریافت می‌کند.','Optional analysis uses the provider below on click only. Codex receives aggregates online.')}</small>
   <button id="managementAI" type="button">${t('پیشنهاد هوش مصنوعی برای تنظیمات و موتور','AI settings and engine review')}</button>
  </details>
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
  const paint=(id,value)=>$(id).querySelectorAll('button').forEach(b=>{
   const on=b.value===value
   b.setAttribute('aria-pressed',String(on))
   b.style.cssText='white-space:normal;min-width:0;'+(on?'background:#087567;color:white;outline:2px solid #45d6bd':'')
  })
  paint('memoryChoices',source)
  $('learnPost').parentElement.hidden=$('learnPost').parentElement.nextElementSibling.hidden=$('pathCount').hidden=source==='combined'
  $('memoryChoices').onclick=e=>{
   const next=e.target.closest('button')?.value
   if(!next||next===source)return
   if(dirty&&!confirm(t('تغییرات ذخیره نشده کنار گذاشته شود؟','Discard unsaved changes?')))return
   source=next;build();request()
  }
  $('engineChoices').onclick=e=>{
   const next=e.target.closest('button')?.value
   if(!next||!current)return
   $('learnEngine').value=next
   paint('engineChoices',next)
   dirty=true;$('learnTrain').disabled=true
   $('engineHint').textContent=t('برای اعمال انتخاب، ذخیره تنظیمات آموزش را بزنید.','Click Save training settings to apply.')
  }
  $('learnEngine').paint=()=>paint('engineChoices',$('learnEngine').value)
  $('exportActive').onclick=()=>transfer(current.active)
  $('exportPending').onclick=()=>transfer(current.pending)
  $('importModel').onclick=()=>$('modelFile').click()
  $('modelFile').onchange=event=>{
   const f=event.target.files[0]
   event.target.value=''
   if(f)transfer(0,f)
  }
  $('learnMode').onchange=()=>{dirty=true;$('learnTrain').disabled=true;$('learnN').hidden=$('learnMode').value!=='count'}
  $('learnPost').oninput=$('learnN').oninput=()=>{dirty=true;$('learnTrain').disabled=true}
  $('learnCompare').onclick=()=>request('compare')
  for(const a of ['Save','Train','Accept','Reject','Rollback','Restore','Prune']){
   $('learn'+a).onclick=()=>request(a.toLowerCase())
  }
  box.querySelectorAll('button').forEach(b=>b.disabled=!b.closest('#memoryChoices'))
 }
 async function transfer(version,file){
  const key=account,src=source,s=current,el=$('fileStatus')
  if(!s||s.busy||!key||key!==feed?.binding||el.dataset.working)return
  el.dataset.working='yes'
  try{
   if(file){
    if(file.size>1000000||!file.name.toLowerCase().endsWith('.abmodel'))throw Error('ABM1 · max 1 MB')
    const payload=await file.text()
    if(key!==feed?.binding||src!==source)return
    const r=await api('learning',{source:src,action:'import',package:payload,active:s.active})
    if(key!==feed?.binding||src!==source)return
    comparison=0
    render(r)
    el.textContent=t('مدل وارد شد. برای بررسی «مقایسه نتایج» را بزنید.','Model imported. Click Compare results.')
   }else{
    const r=await api('learning',{source:src,action:'export',version})
    if(key!==feed?.binding||src!==source)return
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([r.package],{type:'application/octet-stream'}))
    a.download='XAUUSD-'+src+'-v'+version+'.abmodel'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),30000)
    el.textContent=t('فایل برای دانلود آماده شد','Download requested')
   }
  }catch(e){el.textContent=e.message}
  finally{delete el.dataset.working}
 }
 function render(s){
  current=s
  $('engineChoices').querySelectorAll('button').forEach(b=>b.disabled=!!s.busy)
  if(!dirty)$('engineHint').textContent=s.pending?t('مدل پیشنهادی قبلی را ابتدا مقایسه و تعیین تکلیف کنید.','Review the pending model before training.') : ''
  const ver=n=>n?'v'+n:t('بدون فیلتر','Unfiltered')
  $('pathCount').textContent=t('در حال ثبت پس از خروج · ','Recording after exit · ')+(s.following||0)
  $('exportActive').disabled=s.busy||!s.active
  $('exportPending').disabled=s.busy||!s.pending
  $('importModel').disabled=s.busy||!!s.pending
  if(!dirty){$('learnEngine').value=s.engine||'stats';$('learnPost').value=s.postMinutes;$('learnMode').value=s.mode;$('learnN').value=s.count;$('learnN').hidden=s.mode!=='count'}
  $('learnEngine').paint()
  $('learnInfo').textContent=(s.parts?.journal!=null?t('ژورنال ','Journal ')+s.parts.journal+t(' + مجازی ',' + Simulation ')+s.parts.market+' · ':'')+t('تکمیل‌شده ','Completed ')+s.total+t(' · باز ',' · Open ')+s.opened+t(' · جدید ',' · New ')+s.fresh+
   t(' · فعال ',' · Active ')+ver(s.active)+(s.pending?t(' · منتظر تأیید ',' · Pending ')+ver(s.pending):'')+
   (s.created?t(' · آخرین آموزش ',' · Last trained ')+new Date(s.created*1000).toLocaleString():'')
  const msg={dependency:t('ابتدا Setup-ML.cmd را اجرا کنید.','Run Setup-ML.cmd first.'),short:t('نمونه مستقل کافی نیست.','Insufficient independent samples.'),same:t('داده جدیدی نیست.','No new data.'),failed:t('آموزش ناموفق بود','Training failed')}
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
  management(s)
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
  out.append((r.engine||'stats')+(r.imported?t(' · ارزیابی روی نمونه‌های فایل ورودی',' · Imported evaluation sample'):t(' · ارزیابی محلی',' · Local evaluation')))
  row(t('آموزش / تست','Fit / Test')+' '+r.fit+'/'+r.test,ver(r.base),ver(s.last))
  for(const [k,f,e] of [['n','تعداد','Trades'],['rate','برد ٪','Win %'],['net','خالص $','Net $'],['mean','میانگین $','Mean $'],['drawdown','افت $','Drawdown $'],['pf','ضریب سود','Profit factor']]){
   const fmt=a=>k==='rate'?(a.n?(a.wins*100/a.n).toFixed(1):'—'):a[k]
   row(t(f,e),fmt(r.old),fmt(r.new))
  }
  out.append(t('نتیجهٔ تاریخی است. مدل فقط برآورد نشان می‌دهد و سفارش را تغییر نمی‌دهد.','Historical evaluation. Models display estimates only and never alter orders.'))
 }
 function management(s){
  const panel=$('learnManagement'),a=s.report?.management
  panel.hidden=!a
  $('managementAI').disabled=s.busy
  if(!a){panel.dataset.version='';return}
  if(panel.dataset.version===String(s.last))return
  panel.dataset.version=s.last
  const lines=['v'+s.last+' · '+t('همه نمونه‌های بسته تا زمان آموزش، میانگین دلار هر گروه','Closed samples at training · mean USD per group')]
  const show=(key,fa,en)=>{
   const r=a[key]
   lines.push(t(fa,en)+'  ·  '+(r?'n='+r.n+'  |  '+r.mean+' USD':t('داده کافی نیست','Insufficient data')))
  }
  show('all','کل گروه‌ها','All groups')
  show('stop4','حداقل یک استاپ اولیه ۴ دلاری','At least one initial $4 stop')
  if(a.stop4)lines.push(t('از این گروه‌ها، تعداد دارای حداقل یک خروج با استاپ ','Of these, groups with any stop exit ')+(a.stop4andSL?.n||0)+' / '+a.stop4.n)
  show('legs2','دو پوزیشن','Two legs')
  show('legs3','سه پوزیشن','Three legs')
  if(source==='combined'){
   show('journal','ژورنال','Journal')
   show('market','بازار مجازی','Simulation')
  }
  if(source!=='market'){
   show('autoSL','تغییر خودکار استاپ','Automatic SL adjustment')
   show('lock1','قفل خودکار یک دلار بر اونس','Automated $1/oz lock')
   show('removed3','حذف خودکار هدف سوم','Automatic third TP removal')
   lines.push(t('گروه‌های دارای سابقه خروج ثبت‌شده ','Groups with exit logs ')+(a.tracked?.n||0))
  }else lines.push(t('شبیه‌سازی با حد ثابت، بدون تریل و کارمزد.','Fixed simulated exits without trailing or fees.'))
  lines.push(t('گروه‌ها همپوشانی دارند. برای بررسی خروج زودهنگام، مسیرهای ثبت‌شده باید جداگانه بازپخش شوند.','Cohorts overlap. Assessing early exits requires separate replay of recorded paths.'))
  const names={stop4:t('استاپ ۴ دلاری','$4 stop'),autoSL:t('استاپ خودکار','auto SL'),lock1:t('قفل یک دلار','$1 lock'),removed3:t('حذف هدف سوم','TP3 removal')}
  const weak=Object.keys(names).filter(k=>a[k]?.n>=10&&a[k].mean<0).map(k=>names[k])
  lines.push(weak.length?t('برای آزمون بعدی، گروه‌های با میانگین منفی را با ریسک یکسان مقایسه کنید.','Next test: compare negative cohorts at equal risk.')+' '+weak.join(' · '):
    t('شواهد کافی برای تغییر تنظیمات نداریم. ابتدا دو و سه پوزیشن را با ریسک یکسان آزمایش کنید.','Insufficient evidence to change settings. Compare two vs three legs at equal risk first.'))
  $('managementData').textContent=lines.join('\n')
 }
 async function request(action='status'){
  if(loading&&action==='save'){
   const session=account,selected=source
   setTimeout(()=>{if(session===account&&source===selected&&dirty)request('save')},150)
   return
  }
  if(loading||!feed?.binding||feed.binding!==account)return
  if(action==='save'&&(!$('learnPost').value||!$('learnPost').reportValidity())){if(!$('learnPost').value)$('learnMsg').textContent=t('مدت ثبت را وارد کنید','Enter a duration');return}
  const key=account,src=source,s=current
  const confirmed=['accept','reject','rollback','restore','prune'].includes(action)
  const target=action==='rollback'?Number($('learnTarget').value):s?.forward?.[0]
  if(confirmed){
   let prompt=$('memoryChoices').querySelector('[aria-pressed=true]').textContent+' · '+$('learn'+action[0].toUpperCase()+action.slice(1)).textContent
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
  if(action==='save')$('engineChoices').querySelectorAll('button').forEach(b=>b.disabled=true)
  try{
   const r=await api('learning',{source:src,action,confirmed,active:s?.active,pending:s?.pending,target,last:s?.last,newer:s?.newer,compared:comparison,engine:$('learnEngine').value,modeName:$('learnMode').value,postMinutes:+$('learnPost').value,threshold:+$('learnN').value})
   if(feed?.binding!==key||src!==source)return
   if(action==='compare')comparison=r.last
   if(action==='save')dirty=false
   if(confirmed)comparison=0
   render(r)
   if(action==='save')$('learnMsg').textContent=t('ذخیره شد ✓','Saved ✓')
  }catch(e){$('learnMsg').textContent=e.message}
  finally{
   loading=false
   if(src!==source)request()
   else if(action==='save')$('engineChoices').querySelectorAll('button').forEach(b=>b.disabled=!!current?.busy)
  }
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
