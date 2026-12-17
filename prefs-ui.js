const preferenceKeys=['mode','size','n','dist','auto','voice','mins','method','release','gap','step','be','lock','pip','guard','cap','period','startDay','endDay']
function collectPrefs(){
 const data={version:1}
 const n=v('n')
 if(!Number.isInteger(n)||n<1||n>10)return null
 const keys=preferenceKeys.slice()
 for(let i=1;i<=n;i++)keys.push('s'+i,'t'+i,'a'+i)
 for(const k of keys){
  const el=$(k)
  if(!el)return null
  if(k==='mode'||k==='dist')data[k]=el.selectedIndex
  else if(el.type==='checkbox')data[k]=el.checked
  else if(el.type==='number'){
   const num=el.valueAsNumber
   if(!Number.isFinite(num)||(k==='mins'?num<0:num<=0))return null
   data[k]=num
  }else data[k]=el.value
 }
 if(data.be>=1||data.release<1||data.release>99)return null
 return data
}
function applyPrefs(data){
 for(const k of preferenceKeys){
  const el=$(k)
  if(k==='mode'||k==='dist')el.selectedIndex=data[k]
  else if(el.type==='checkbox')el.checked=data[k]
  else el.value=data[k]
 }
 $('legs').replaceChildren()
 rows()
 for(let i=1;i<=data.n;i++){
  $('s'+i).value=data['s'+i]
  $('t'+i).value=data['t'+i]
  $('a'+i).checked=data['a'+i]
 }
 gapUnit();estimate()
}
const initialPrefs=collectPrefs()
let prefsAccount=null,prefsTimer=0,prefsSeq=0,prefsSaved='',prefsQueue=Promise.resolve()
sections[2].querySelector('.tabs').insertAdjacentHTML('afterend','<div class="row" id="prefsBox"><small id="prefsStatus">در انتظار اتصال</small><small id="newsSaveStatus" role="status" hidden></small><small id="journalSaveStatus" role="status" hidden></small><small id="visualSaveStatus" role="status" hidden></small><button type="button" id="savePrefs">ذخیره تنظیمات</button></div>')
function restorePrefs(s){
 if(!s.binding||s.binding===prefsAccount)return
 if(!Object.hasOwn(s,'preferences')){
  $('prefsStatus').textContent='برای فعال شدن ذخیره خودکار، پنل را کامل ببندید و دوباره اجرا کنید'
  return
 }
 clearTimeout(prefsTimer);prefsSeq++
 prefsAccount=s.binding
 applyPrefs(s.preferences||initialPrefs)
 prefsSaved=s.preferences?JSON.stringify(collectPrefs()):''
 $('prefsStatus').textContent=s.preferencesError?'فایل تنظیمات خوانده نشد؛ مقادیر را بررسی کنید':s.preferences?'تنظیمات این حساب بازیابی شد':'ذخیره خودکار فعال است'
}
function commitPrefs(force=false){
 clearTimeout(prefsTimer)
 const binding=prefsAccount
 if(!binding||binding!==feed?.binding){$('prefsStatus').textContent='برای ذخیره ابتدا اتصال به حساب را بررسی کنید';return}
 const data=collectPrefs(),seq=++prefsSeq,mode=feed.mode
 const note=$('prefsStatus')
 if(!data){note.textContent='ذخیره نشد؛ مقدار خالی یا نامعتبر است';return}
 const json=JSON.stringify(data)
 note.textContent='در حال ذخیره…'
 prefsQueue=prefsQueue.then(async()=>{
  if(binding!==prefsAccount)return
  try{
   if(force||prefsSaved!==json){
    const saved=await api('preferences',{preferences:data,binding,mode})
    if(!saved.saved)throw Error('Save failed')
    if(binding===prefsAccount)prefsSaved=json
   }
   if(seq===prefsSeq)note.textContent='تنظیمات ذخیره شد ✓'
  }catch(err){if(seq===prefsSeq)note.textContent='ذخیره نشد؛ اتصال و مقدارها را بررسی کنید'}
 })
}
$('savePrefs').onclick=async function(){
 if($('learningPage')?.hidden===false)return $('learnSave').click()
 if($('aiSettings')?.hidden===false)return window.saveEntryReview()
 if($('newsSettings')?.hidden===false){saveNewsSettings();return saveAI()}
 if(!$('visualSettings').hidden){
  $('lookTheme').onchange()
  return
 }
 if(!$('journalSettings').hidden){
  const msg=$('journalSaveStatus')
  this.disabled=true
  try{
   if(!await $('saveTrader').onclick()){msg.textContent=$('nameStatus').textContent;return}
   saveLimit()
   if(!await $('reportTheme').onchange())return
   if(($('journalPhotos').value==='on')!==photosEnabled)await $('journalPhotos').onchange()
  }catch(e){msg.textContent=e.message}
  finally{this.disabled=false}
  return
 }
 commitPrefs(true)
 await prefsQueue
}
function preferenceEvent(e){
 const k=e.target.id
 if(!preferenceKeys.includes(k)&&!(/^[sta]\d+$/.test(k)))return
 clearTimeout(prefsTimer)
 if(e.type==='change')commitPrefs()
 else if(e.target.type==='number'&&k!=='n')prefsTimer=setTimeout(()=>commitPrefs(),400)
}
document.addEventListener('change',preferenceEvent)
document.addEventListener('input',preferenceEvent)
window.addEventListener('pagehide',()=>{if(prefsAccount&&JSON.stringify(collectPrefs())!==prefsSaved)commitPrefs()})
