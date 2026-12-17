;(()=>{
 const tr=(fa,en)=>document.documentElement.lang==='en'?en:fa
 $('quoteBar').nextElementSibling.insertAdjacentHTML('beforeend','<button type="button" id="reviewOpen" hidden>بررسی ورود</button>')
 $('aiSettings').insertAdjacentHTML('beforeend',`<article><h3>دستیار بررسی ورود</h3>
 <label><input id="reviewEnabled" type="checkbox"> نمایش در خانه</label>
 <label>موتور دستیار ورود<select id="reviewProvider"><option value="off">Python · فقط محلی</option><option value="codex">Python + Codex</option><option value="ollama">Python + Ollama</option></select></label>
 <p>بررسی اولیه با پایتون انجام می‌شود. توضیح مدل فقط با درخواست شما اجرا می‌شود.</p>
 <div class="grid"><label>نمایش نتیجه<select id="reviewDetail"><option value="short">خلاصه و سریع</option><option value="full">تفصیلی</option></select></label>
 <label>اعتبار نتیجه (ثانیه)<select id="reviewValidity"><option>30</option><option>60</option><option>120</option><option>300</option></select></label></div>
 <div id="reviewModelOptions"><label>سقف روزانه توضیح<select id="reviewMax"><option value="0">خاموش</option><option>1</option><option>2</option><option>3</option><option>5</option><option>10</option></select></label>
 <label id="reviewBriefRow"><input type="checkbox" id="reviewBrief"> استفاده از خلاصه اخبار روز در Codex</label>
 <small id="reviewUsage"></small></div></article>
 <article><h3>تنظیمات موتور پایتون</h3>
 <p>روند با میانگین‌های نمایی ۲۰ و ۵۰ کندل بسته بررسی می‌شود.</p>
 <div class="row" dir="ltr"><label><input type="checkbox" checked disabled> M5</label>
 <label><input id="frameM15" type="checkbox"> M15</label><label><input id="frameH1" type="checkbox"> H1</label><label><input id="frameH4" type="checkbox"> H4</label></div>
 <label><input id="reviewATR" type="checkbox"> هشدار فاصله استاپ کمتر از ATR</label>
 <label>هشدار قبل از خبر مهم (دقیقه)<select id="reviewMinutes"><option value="0">خاموش</option><option>5</option><option>15</option><option>30</option><option>60</option></select></label>
 <small>کنترل اسپرد و ریسک همیشه فعال است. این تنظیمات روی اجرای سفارش اثر ندارند.</small></article>`)
 document.body.insertAdjacentHTML('beforeend',`<dialog id="entryReview" aria-labelledby="reviewTitle">
 <div class="row"><b id="reviewTitle">بررسی ورود</b><button type="button" id="reviewClose">بستن ×</button></div>
 <p>بررسی محلی است و سفارشی ارسال نمی‌شود.</p>
 <div class="grid"><button type="button" id="reviewBuy">بررسی خرید</button><button type="button" id="reviewSell">بررسی فروش</button></div>
 <div id="reviewBody" aria-live="polite"></div><small id="reviewAge"></small>
 <p id="reviewMessage" role="status"></p><button id="reviewExplain" type="button" hidden>توضیح هوش مصنوعی</button>
 <small id="reviewLeft"></small></dialog>`)
 const dialog=$('entryReview'),body=$('reviewBody'),message=$('reviewMessage'),explain=$('reviewExplain')
 let cfg,result,account,working=false,timer,cycle=0
 const warnings={
 ollama:['اولاما یا مدل محلی در دسترس نیست','Ollama or local model unavailable'],
 cap:['عبور از سقف ریسک حساب','Account risk cap exceeded'],budget:['عبور از بودجه ورود','Entry risk budget exceeded'],
 unprotected:['ریسک باز نامشخص است','Unknown open risk'],tight:['حداقل یک استاپ از ATR کوتاه‌تر است','A stop is inside one ATR'],
 spread:['فاصله استاپ از اسپرد بیشتر نیست','Stop distance does not exceed spread'],event:['خبر مهم نزدیک است','High-impact event nearby'],
 unknown:['تقویم تازه در دسترس نیست','Fresh calendar unavailable'],mixed:['روندها یک‌جهت نیستند','Mixed trends'],opposed:['حداقل دو روند مخالف‌اند','At least two opposing trends'],
 history:['کندل تازه و کافی در دسترس نیست','Insufficient recent bars'],quote:['قیمت تازه نیست','Stale quote'],plan:['حجم و حدها را بررسی کنید','Check lot and distances'],
 failed:['بررسی انجام نشد. اتصال و داده‌ها را بررسی کنید.','Review failed. Check connection and data.'],limit:['سقف روزانه پر شده','Daily limit reached'],expired:['بررسی منقضی شد','Review expired']}
 function settings(s){
  cfg=s
  $('reviewModelOptions').hidden=s.provider==='off'
  $('reviewBriefRow').hidden=s.provider!=='codex'
  $('reviewDetail').value=s.detail
  $('reviewValidity').value=String(s.validity)
  $('reviewMinutes').value=String(s.newsMinutes)
  $('reviewATR').checked=s.checkATR
  $('reviewBrief').checked=s.useBrief
  for(const name of ['M15','H1','H4'])$('frame'+name).checked=s.frames.includes(name)
  $('reviewLeft').hidden=s.provider==='off'
  $('reviewProvider').value=s.provider
  explain.textContent=tr('توضیح با ','Explain with ')+(s.provider==='ollama'?'Ollama':'Codex')
  $('reviewEnabled').checked=s.enabled;$('reviewMax').value=String(s.maxCalls)
  $('reviewOpen').hidden=!s.enabled
  $('reviewLeft').textContent=$('reviewUsage').textContent=tr('مصرف دستیار ورود امروز ','Entry requests today ')+s.used+' / '+s.maxCalls
 }
 const inputs=[...$('aiSettings').querySelectorAll('input[id],select')]
 async function config(save){
  inputs.forEach(el=>el.disabled=true)
  $('reviewProvider').disabled=$('reviewEnabled').disabled=$('reviewMax').disabled=true
  try{
   settings(await api(save?'reviewSave':'reviewSettings',{provider:$('reviewProvider').value,enabled:$('reviewEnabled').checked,maxCalls:Number($('reviewMax').value),
    detail:$('reviewDetail').value,validity:Number($('reviewValidity').value),newsMinutes:Number($('reviewMinutes').value),
    useBrief:$('reviewBrief').checked,checkATR:$('reviewATR').checked,
    frames:['M5',...['M15','H1','H4'].filter(name=>$('frame'+name).checked)]}))
   if(save)$('aiSaveStatus').textContent=tr('تنظیمات ذخیره شد ✓','Settings saved ✓')
  }catch(e){if(cfg)settings(cfg);$('reviewUsage').textContent=e.message}
  finally{inputs.forEach(el=>el.disabled=false)}
 }
 window.saveEntryReview=()=>config(true)
 inputs.forEach(el=>el.onchange=window.saveEntryReview)
 function line(text,tag='div'){
  const el=document.createElement(tag);el.textContent=text;body.append(el)
 }
 function update(){
  const age=result?Math.max(0,Math.floor(Date.now()/1000-result.stamp)):0
  const expired=age>=(result?.validity||60)||!connected||account!==feed?.binding
  $('reviewAge').textContent=!result?'':expired?tr(...warnings.expired):tr('اعتبار باقی‌مانده ','Valid for ')+(result.validity-age)+tr(' ثانیه',' s')
  if(expired){body.dataset.gold='neutral';body.classList.add('outdated')}
  explain.hidden=cfg?.provider==='off'||!result||!!result.explanation||!cfg?.maxCalls
  explain.disabled=expired||working||cfg?.used>=cfg?.maxCalls
  $('reviewBuy').disabled=$('reviewSell').disabled=working
 }
 function paint(r){
  result=r;body.replaceChildren();body.classList.remove('outdated')
  body.dataset.gold={risk:'down',aligned:'up',check:'neutral'}[r.state]
  const label={risk:tr('ریسک یا تعارض','Risk or conflict'),aligned:tr('هم‌راستایی روندها','Trends aligned'),check:tr('نیاز به بررسی','Review needed')}
  line((r.d===1?tr('خرید','Buy'):tr('فروش','Sell'))+' · '+label[r.state],'b')
  line(r.symbol+'  ·  '+r.price+'  ·  '+tr('اسپرد ','Spread ')+r.spread)
  if(r.detail!=='short'){
  const trends=Object.entries(r.frames).map(([k,t])=>k+' '+(t.direction===1?'↑':t.direction===-1?'↓':'→')).join('   ')
  line(trends,'bdi')
  const m=r.frames.M5
  line('M5   ATR₁₄ '+m.atr+'   RSI₁₄ '+m.rsi,'bdi')
  line(tr('کف و سقف ۲۰ کندل ','20-bar range ')+m.low+' – '+m.high)
  line(tr('ریسک ورود / باز (دلار) ','Entry / open risk (USD) ')+r.risk+' / '+(r.openRisk??'—'))
  line(tr('پاداش به ریسک ','Reward / risk ')+r.ratios.join(' · '))
  }else line(tr('ریسک ورود (دلار) ','Entry risk (USD) ')+r.risk)
  for(const key of r.flags)line('• '+tr(...warnings[key]))
  if(r.near?.length)line(r.near.join(' · '))
  if(r.explanation)line(r.explanation,'p')
 }
 async function run(direction){
  if(working)return
  if(!connected||!feed?.binding){message.textContent=tr(...warnings.failed);return}
  if(!direction&&account!==feed.binding)return
  const serial=++cycle
  working=true
  account=feed.binding
  message.textContent=tr('در حال بررسی…','Reviewing…')
  try{
   if(direction){result=null;body.replaceChildren()}
   update()
   const {legs,lot}=estimate()
   let s=direction?await api('reviewStart',{legs,lot,d:direction,guard:$('guard').checked,cap:v('cap'),limit:$('mode').selectedIndex?v('size'):null}):await api('reviewExplain',{id:result.id})
   while(s.busy){
    await new Promise(resolve=>setTimeout(resolve,700))
    if(serial!==cycle||!dialog.open||account!==feed?.binding)return
    s=await api('reviewPoll')
   }
   if(serial!==cycle||!dialog.open||account!==feed?.binding)return
   if(s.enabled!==undefined)settings(s)
   message.textContent=s.error?tr(...(warnings[s.error]||warnings.failed)):''
   if(s.result)paint(s.result)
  }catch(e){message.textContent=e.message}
  finally{if(serial===cycle){working=false;update()}}
 }
 $('reviewBuy').onclick=()=>run(1);$('reviewSell').onclick=()=>run(-1)
 explain.onclick=()=>run(0)
 $('reviewOpen').onclick=()=>{dialog.showModal();update();timer=setInterval(update,1000);config(false)}
 $('reviewClose').onclick=()=>dialog.close()
 dialog.onclose=()=>{clearInterval(timer);cycle++;working=false;result=null;body.replaceChildren();message.textContent=''}
 config(false)
})()
