;(()=>{
 const frames=['M1','M3','M5','M15','M30','H1','H4']
 const params={fast:['EMA سریع',2,100],slow:['EMA کند',3,200],atrPeriod:['دوره ATR',2,100],rsiPeriod:['دوره RSI',2,100],lookback:['کندل‌های کف و سقف',5,200],atrFactor:['ضریب هشدار ATR',0.1,5,0.1],maxSpread:['سقف اسپرد دلار بر اونس',0,50,0.01],minRR:['حداقل پاداش به ریسک',0,10,0.1]}
 const tr=(fa,en)=>document.documentElement.lang==='en'?en:fa
 $('quoteBar').nextElementSibling.insertAdjacentHTML('beforeend','<button type="button" id="reviewOpen" hidden>دستیار ترید</button>')
 $('aiSettings').insertAdjacentHTML('beforeend',`<article><h3>دستیار ترید</h3>
 <label><input id="reviewEnabled" type="checkbox"> فعال‌سازی دستیار و نمایش در خانه</label>
 <label>رنگ دکمه دستیار ترید<select id="reviewSignal"><option value="off">بدون رنگ</option><option value="python">Python</option></select></label>
 <small>سبز برای خرید، قرمز برای فروش و بی‌رنگ برای نبود تأیید. این نشانگر سفارش نمی‌فرستد.</small>
 <label>موتور دستیار ترید<select id="reviewProvider"><option value="off">Python · فقط محلی</option><option value="codex">Python + Codex</option><option value="ollama">Python + Ollama</option></select></label>
 <p>بررسی اولیه با پایتون انجام می‌شود. توضیح مدل فقط با درخواست شما اجرا می‌شود.</p>
 <div class="grid"><label>نمایش نتیجه<select id="reviewDetail"><option value="short">خلاصه و سریع</option><option value="full">تفصیلی</option></select></label>
 <label>اعتبار نتیجه (ثانیه)<select id="reviewValidity"><option>30</option><option>60</option><option>120</option><option>300</option></select></label></div>
 <div id="reviewModelOptions"><label>سقف روزانه توضیح<select id="reviewMax"><option value="0">خاموش</option><option>1</option><option>2</option><option>3</option><option>5</option><option>10</option></select></label>
 <label id="reviewBriefRow"><input type="checkbox" id="reviewBrief"> استفاده از خلاصه اخبار روز در Codex</label>
 <small id="reviewUsage"></small></div></article>
 <article><h3>تنظیمات موتور پایتون</h3>
 <label>روش تحلیل<select id="reviewAdaptive"><option value="yes">وزن‌دهی بر اساس وضعیت بازار</option><option value="no">هم‌جهتی کلاسیک</option></select></label>
 <div id="regimeSettings">
 <label>حداقل امتیاز از ۱۰۰<input id="reviewThreshold" type="number" min="1" max="100" step="1" value="40"></label>
 <small>امتیاز، احتمال موفقیت نیست. در فشردگی یا وضعیت نامشخص، پیشنهاد ورود غیرفعال است.</small>
 <details><summary>وزن الگوریتم‌ها در هر وضعیت</summary>
 <small>صفر یعنی خاموش. وزن‌ها به نسبت مجموع محاسبه می‌شوند. صفر کردن تمام عوامل، سیگنال آن وضعیت را غیرفعال می‌کند.</small>
 <select id="regimeProfile"><option value="trend">رونددار</option><option value="range">رنج</option><option value="breakout">شکست محدوده</option><option value="reversal">احتمال برگشت</option></select>
 ${['trend','range','breakout','reversal'].map((key,i)=>'<div id="weights'+key+'" class="grid" '+(i?'hidden':'')+'>'+['ساختار قیمت','کانال قیمت','مومنتوم','واگرایی RSI','بازگشت از مرز','EMA','شکست'].map((title,j)=>'<label>'+title+'<input id="algo'+key+j+'" type="number" min="0" max="100" step="1"></label>').join('')+'</div>').join('')}
 </details>
 <details><summary>وزن نسبی تایم‌فریم‌ها</summary>
 <small>نصف امتیاز از تایم‌فریم اصلی و نصف دیگر از میانگین وزنی همه تایم‌فریم‌های فعال است.</small>
 <div class="grid">${frames.map(k=>'<label>'+k+'<input id="weight'+k+'" type="number" min="1" max="100" step="1"></label>').join('')}</div></details>
 </div>
 <label>تایم‌فریم اصلی<select id="reviewBase"><option>M1</option><option>M3</option><option selected>M5</option></select></label>
 <div dir="ltr" id="reviewFrames">${frames.map(k=>'<label><input type="checkbox" id="frame'+k+'"> '+k+'</label>').join('')}</div>
 <div dir="ltr" style="text-align:center">M1 · M3 · M5　|　M15 · M30　|　H1 · H4</div>
 <small id="classicHelp">هر گروه یک رأی دارد. اختلاف در یک گروه به معنی نیاز به بررسی است.</small>
 <div class="grid">${Object.entries(params).map(([k,[name,min,max,step=1]])=>'<label>'+name+'<input type="number" id="param'+k+'" min="'+min+'" max="'+max+'" step="'+step+'"></label>').join('')}</div>
 <small>صفر برای سقف اسپرد یا حداقل پاداش به ریسک، هشدار همان معیار را خاموش می‌کند.</small>
 <label><input id="reviewATR" type="checkbox"> هشدار فاصله استاپ کمتر از آستانه ATR</label>
 <label>هشدار قبل از خبر مهم (دقیقه)<select id="reviewMinutes"><option value="0">خاموش</option><option>5</option><option>15</option><option>30</option><option>60</option></select></label>
 <small>کنترل اسپرد و ریسک همیشه فعال است. این تنظیمات روی اجرای سفارش اثر ندارند.</small></article>`)
 document.body.insertAdjacentHTML('beforeend',`<dialog id="entryReview" aria-labelledby="reviewTitle">
 <div class="row"><b id="reviewTitle">دستیار ترید</b><button type="button" id="reviewClose">بستن ×</button></div>
 <p>بررسی محلی است و سفارشی ارسال نمی‌شود.</p>
 <div class="grid"><button type="button" id="reviewBuy">بررسی خرید</button><button type="button" id="reviewSell">بررسی فروش</button></div>
 <div id="reviewBody" aria-live="polite"></div><small id="reviewAge"></small>
 <p id="reviewMessage" role="status"></p><button id="reviewExplain" type="button" hidden>توضیح هوش مصنوعی</button>
 <small id="reviewLeft"></small></dialog>`)
 const dialog=$('entryReview'),body=$('reviewBody'),message=$('reviewMessage'),explain=$('reviewExplain')
 let cfg,result,account,working=false,timer,cycle=0
 const regimes={trend:['رونددار','Trend'],range:['رنج','Range'],breakout:['شکست محدوده','Breakout'],squeeze:['فشردگی','Squeeze'],reversal:['احتمال برگشت','Potential reversal'],uncertain:['نامشخص','Unclear']}
 const factors={structure:['ساختار','Structure'],channel:['کانال','Channel'],divergence:['واگرایی','Divergence'],momentum:['مومنتوم','Momentum'],rejection:['بازگشت از مرز','Rejection'],ema:['EMA','EMA'],breakout:['شکست','Breakout']}
 const warnings={
 uncertain:['امتیاز یا شواهد کافی نیست','Insufficient evidence or score'],contrary:['امتیاز در جهت مخالف است','Score favors the other side'],
 ollama:['اولاما یا مدل محلی در دسترس نیست','Ollama or local model unavailable'],
 cap:['عبور از سقف ریسک حساب','Account risk cap exceeded'],budget:['عبور از بودجه ورود','Entry risk budget exceeded'],
 wide:['اسپرد بیشتر از سقف بررسی است','Spread above threshold'],reward:['پاداش به ریسک حداقل یک هدف پایین است','A reward/risk ratio is below the minimum'],
 unprotected:['ریسک باز نامشخص است','Unknown open risk'],tight:['حداقل یک استاپ کمتر از آستانه ATR است','A stop is inside the ATR threshold'],
 spread:['فاصله استاپ از اسپرد بیشتر نیست','Stop distance does not exceed spread'],event:['خبر مهم نزدیک است','High-impact event nearby'],
 unknown:['تقویم تازه در دسترس نیست','Fresh calendar unavailable'],mixed:['روندها یک‌جهت نیستند','Mixed trends'],opposed:['حداقل دو گروه مخالف‌اند','At least two opposing groups'],
 history:['کندل تازه و کافی در دسترس نیست','Insufficient recent bars'],quote:['قیمت تازه نیست','Stale quote'],plan:['حجم و حدها را بررسی کنید','Check lot and distances'],
 failed:['بررسی انجام نشد. اتصال و داده‌ها را بررسی کنید.','Review failed. Check connection and data.'],limit:['سقف روزانه پر شده','Daily limit reached'],expired:['بررسی منقضی شد','Review expired']}
 function settings(s){
  cfg=s
  $('reviewAdaptive').value=s.adaptive?'yes':'no'
  $('regimeSettings').hidden=!s.adaptive
  $('classicHelp').hidden=s.adaptive
  $('reviewThreshold').value=s.threshold
  for(const [key,row] of Object.entries(s.profiles))row.forEach((value,i)=>$('algo'+key+i).value=value)
  for(const name of frames)$('weight'+name).value=s.frameWeights[name]
  $('reviewSignal').value=s.signal
  if(!s.enabled||s.signal==='off')neutral()
  if(!s.enabled&&dialog.open)dialog.close()
  $('reviewModelOptions').hidden=s.provider==='off'
  $('reviewBriefRow').hidden=s.provider!=='codex'
  $('reviewDetail').value=s.detail
  $('reviewValidity').value=String(s.validity)
  $('reviewMinutes').value=String(s.newsMinutes)
  $('reviewATR').checked=s.checkATR
  $('reviewBrief').checked=s.useBrief
  $('reviewBase').value=s.base
  for(const k of Object.keys(params))$('param'+k).value=s[k]
  for(const name of frames){
   const el=$('frame'+name)
   el.checked=s.frames.includes(name)
   el.parentElement.classList.toggle('baseFrame',name===s.base)
   el.parentElement.title=name===s.base?tr('تایم‌فریم اصلی','Primary timeframe'):''
  }
  $('reviewLeft').hidden=s.provider==='off'
  $('reviewProvider').value=s.provider
  explain.textContent=tr('توضیح با ','Explain with ')+(s.provider==='ollama'?'Ollama':'Codex')
  $('reviewEnabled').checked=s.enabled;$('reviewMax').value=String(s.maxCalls)
  $('reviewOpen').hidden=!s.enabled
  $('reviewLeft').textContent=$('reviewUsage').textContent=tr('مصرف دستیار ترید امروز ','Entry requests today ')+s.used+' / '+s.maxCalls
 }
 const inputs=[...$('aiSettings').querySelectorAll('input[id],select')]
 async function config(save){
  if(save){
   neutral()
   const base=$('reviewBase')
   if(cfg&&base.value===cfg.base&&!$('frame'+base.value).checked){
    const other=['M5','M3','M1'].find(k=>$('frame'+k).checked)
    if(other)base.value=other
    else{$('frame'+base.value).checked=true;$('aiSaveStatus').textContent=tr('ابتدا تایم‌فریم اصلی دیگری انتخاب کنید','Select another primary timeframe first');return}
   }
   $('frame'+base.value).checked=true
   if($('reviewEnabled').checked&&(inputs.some(el=>el.type==='number'&&(!el.value||!el.checkValidity()))||v('paramfast')>=v('paramslow'))){
    $('aiSaveStatus').textContent=tr('مقادیر را بررسی کنید. دوره سریع باید کمتر از دوره کند باشد.','Check ranges. Fast EMA must be shorter than slow EMA.')
    return
   }
  }
  inputs.forEach(el=>el.disabled=true)
  $('reviewProvider').disabled=$('reviewEnabled').disabled=$('reviewMax').disabled=true
  try{
   if(save&&!$('reviewEnabled').checked&&cfg){
    button.hidden=true
    settings(await api('reviewSave',{...cfg,enabled:false,op:'reviewSave'}))
    $('aiSaveStatus').textContent=tr('تنظیمات ذخیره شد ✓','Settings saved ✓')
    return
   }
   settings(await api(save?'reviewSave':'reviewSettings',{signal:$('reviewSignal').value,provider:$('reviewProvider').value,enabled:$('reviewEnabled').checked,maxCalls:Number($('reviewMax').value),
    detail:$('reviewDetail').value,validity:Number($('reviewValidity').value),newsMinutes:Number($('reviewMinutes').value),
    useBrief:$('reviewBrief').checked,checkATR:$('reviewATR').checked,
    profiles:Object.fromEntries(['trend','range','breakout','reversal'].map(key=>[key,Array.from({length:7},(_,i)=>v('algo'+key+i))])),
    adaptive:$('reviewAdaptive').value==='yes',threshold:v('reviewThreshold'),
    frameWeights:Object.fromEntries(frames.map(k=>[k,v('weight'+k)])),
    base:$('reviewBase').value,frames:frames.filter(name=>$('frame'+name).checked),
    ...Object.fromEntries(Object.keys(params).map(k=>[k,v('param'+k)]))}))
   if(save)$('aiSaveStatus').textContent=tr('تنظیمات ذخیره شد ✓','Settings saved ✓')
  }catch(e){if(cfg)settings(cfg);$('reviewUsage').textContent=e.message}
  finally{inputs.forEach(el=>el.disabled=false)}
 }
 window.saveEntryReview=()=>config(true)
 inputs.forEach(el=>el.onchange=window.saveEntryReview)
 $('regimeProfile').onchange=()=>{
  for(const key of ['trend','range','breakout','reversal'])$('weights'+key).hidden=key!==$('regimeProfile').value
 }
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
  const label={risk:tr('ریسک یا تعارض','Risk or conflict'),aligned:tr('تأیید شرایط','Checks passed'),check:tr('نیاز به بررسی','Review needed')}
  line((r.d===1?tr('خرید','Buy'):tr('فروش','Sell'))+' · '+label[r.state],'b')
  if(r.market){
   const m=r.market,base=r.frames[r.base].market
   line(tr(...regimes[m.regime])+' · '+tr('امتیاز جهت‌دار ','Directional score ')+(m.score>0?'+':'')+m.score+' / 100')
   if(r.detail!=='short'){
    line('ADX '+m.adx+' · ER '+m.efficiency+' · ATR %ile '+m.atrRank,'bdi')
    line(tr('سهم هر عامل در ','Contributions on ')+r.base+' · '+Object.entries(base.points).map(([k,p])=>tr(...factors[k])+' '+p).join(' | '))
    line(Object.entries(r.frames).map(([k,t])=>k+' '+t.market.score).join(' · '),'bdi')
   }
  }
  line(r.symbol+'  ·  '+r.price+'  ·  '+tr('اسپرد ','Spread ')+r.spread)
  if(r.detail!=='short'){
  const trends=Object.entries(r.frames).map(([k,t])=>k+' '+(t.direction===1?'↑':t.direction===-1?'↓':'→')).join('   ')
  line(trends,'bdi')
  const m=r.frames[r.base],opts=r.settings
  line(r.base+' · EMA '+opts.fast+'/'+opts.slow+' · ATR('+opts.atrPeriod+') '+m.atr+' · RSI('+opts.rsiPeriod+') '+m.rsi,'bdi')
  line(tr('کف و سقف ','Range ')+opts.lookback+' · '+m.low+' – '+m.high)
  line(tr('ریسک ورود / باز (دلار) ','Entry / open risk (USD) ')+r.risk+' / '+(r.openRisk??'—'))
  line(tr('پاداش به ریسک ','Reward / risk ')+r.ratios.join(' · '))
  }else line(tr('ریسک ورود (دلار) ','Entry risk (USD) ')+r.risk)
  for(const key of r.flags)line('• '+tr(...warnings[key]))
  if(r.near?.length)line(r.near.join(' · '))
  for(const [k,v] of Object.entries(r.learned||{})){
   const name=k==='combined'?tr('مشترک','Combined'):k==='journal'?tr('ژورنال','Journal'):tr('شبیه‌سازی','Simulation')
   line(name+' · '+(v.engine||'stats')+' v'+v.version+' · '+tr('برآورد تاریخی ','Historical estimate ')+(v.usd==null?tr('نمونه کم','Limited data'):v.usd+' USD'))
  }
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
    await new Promise(resolve=>setTimeout(resolve,200))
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
 const button=$('reviewOpen')
 let signal=null,inFlight=false,next=0,generation=0
 function neutral(){
  signal=null;generation++;next=0
  delete button.dataset.side
  button.textContent=tr('دستیار ترید','Trade Assistant')
  button.title=tr('بدون پیشنهاد','No suggestion')
 }
 function allowed(){
  return !document.hidden&&cfg?.enabled&&cfg.signal!=='off'&&connected&&feed?.binding&&
   feed.mode===selectedMode&&!dialog.open&&!button.hidden
 }
 function currentPlan(){
  const {legs,lot}=estimate()
  return {legs,lot,guard:$('guard').checked,cap:v('cap'),limit:$('mode').selectedIndex?v('size'):null}
 }
 async function refreshSignal(){
  if(!allowed()){if(signal||inFlight)neutral();return}
  if(signal){
   const price=signal.direction>0?feed.ask:feed.bid
   if(!feed.enabled||signal.key!==feed.binding||Date.now()/1000-signal.stamp>20||
      ($('guard').checked&&feed.risk+signal.risk>v('cap'))||
      Math.abs(price-signal.price)>Math.max(.01,signal.atr*.5)||feed.risk==null||
      (cfg.maxSpread>0&&feed.spread>cfg.maxSpread))neutral()
  }
  if(inFlight||busy||Date.now()<next)return
  const serial=generation,key=feed.binding
  inFlight=true
  try{
   const plan=currentPlan()
   const s=await api('reviewSignal',plan)
   if(serial!==generation||!allowed()||key!==feed.binding)return
   if(s.busy){next=Date.now()+200;return}
   const delay=s.waitMs||3000
   if(!feed.enabled||!s.direction||Date.now()/1000-s.stamp>20||feed.risk==null||
      (plan.guard&&feed.risk+s.risk>plan.cap)||
      Math.abs((s.direction>0?feed.ask:feed.bid)-s.price)>Math.max(.01,s.atr*.5)||
      (cfg.maxSpread>0&&feed.spread>cfg.maxSpread)){
    neutral();next=Date.now()+delay
    if(s.reason)button.title=tr(...(warnings[s.reason]||[tr('بدون تأیید','No confirmation'),'No confirmation']))
    return
   }
   signal={...s,key}
   button.dataset.side=s.direction===1?'buy':'sell'
   button.title=s.direction===1?tr('هم‌راستایی برای خرید','Buy alignment'):tr('هم‌راستایی برای فروش','Sell alignment')
   button.textContent=tr('دستیار ترید','Trade Assistant')+' · '+(s.direction===1?tr('خرید','Buy'):tr('فروش','Sell'))+(s.market?' · '+Math.abs(s.market.score)+'/100':'')
   next=Date.now()+delay
  }catch{neutral();next=Date.now()+5000}
  finally{inFlight=false}
 }
 document.addEventListener('change',neutral)
 window.addEventListener('quoteLost',neutral)
 document.addEventListener('visibilitychange',neutral)
 setInterval(refreshSignal,250)
 config(false)
})()
