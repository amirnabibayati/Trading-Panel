const labels={"Duplicate entry blocked":"کلیک تکراری مسدود شد","Check size, targets, stops and settings":"حجم، هدف‌ها، حد ضرر و تنظیمات را بررسی کنید","Require lock < TP1 < TP2 < TP3":"فاصله قفل سود و سپس اهداف اول تا سوم باید به ترتیب افزایش یابند","Open risk limit exceeded":"ریسک بالاتر از سقف مجاز است","Simulated group opened":"گروه آزمایشی باز شد","First level reached":"قیمت به هدف اول رسید","Runner active":"تریل بدون هدف نهایی فعال شد","BE unavailable or already protected":"انتقال به سربه‌سر ممکن نیست یا سود از قبل محافظت شده است","Break even protected":"سود جزئی محافظت شد","Stop unchanged":"حد ضرر تغییر نکرد","Opened":"باز شد","Stop hit":"برخورد با حد ضرر","Target hit":"رسیدن به هدف","Manual exit":"خروج دستی","Profit lock":"قفل سود","TP1 reached":"هدف اول","Runner target removed":"هدف سوم حذف شد","Break even":"سربه‌سر","Trail on":"فعال‌سازی تریل","Trail off":"توقف تریل","Trail":"تریل","Auto exits":"خروج خودکار","Manual exits":"خروج دستی","Edited stop":"ویرایش حد ضرر","Edited target · manual":"تغییر هدف و خروج دستی","Time alert for ":"هشدار زمانی پوزیشن ","Time alert":"هشدار زمانی","Fixed":"فاصله ثابت","Step":"پله‌ای","R multiple":"ضریب ریسک اولیه"}
function fa(t){if(labels[t])return labels[t];for(const k of Object.keys(labels))if(t.includes(k))return t.replace(k,labels[k]);return t}
const $=id=>document.getElementById(id), v=id=>Number($(id).value), f=x=>x.toFixed(2), round=x=>Math.round(x*1e8)/1e8
let q=3000, positions=[], events=[], seq=0, last=-Infinity
const open=()=>positions.filter(p=>!p.closed)
function tab(i){
 document.querySelectorAll('section').forEach((s,j)=>s.hidden=i!==j)
 document.querySelector('nav').hidden=i===2
 $('settingsMenu').setAttribute('aria-expanded',String(i===2))
 document.querySelectorAll('nav button').forEach(s=>s.classList.toggle('active',i===Number(s.dataset.page)))
 render()
}
function toggleSettings(){
 tab($('panelSettings').hidden?2:0)
 window.scrollTo(0,0)
}
document.addEventListener('keydown',event=>{
 if(event.key==='Escape'&&!event.defaultPrevented&&!event.repeat&&!$('panelSettings').hidden){
  toggleSettings()
  $('settingsMenu').focus()
 }
})
function say(t){
 $('msg').textContent=fa(t)
 if($('voice').checked && window.speechSynthesis){let u=new SpeechSynthesisUtterance(t);u.lang='en-US';speechSynthesis.speak(u)}
}
function record(p,t){
 events.push([new Date().toISOString(),p.id,p.d===1?'BUY':'SELL',p.lot,p.entry,q,p.sl,p.tp??'',t,f(profit(p))])
 $('log').textContent=events.slice().reverse().map(e=>e[0].slice(11,19)+'  '+e[1]+'  '+fa(e[8])+'  @ '+e[5]).join('\n')
}
function rows(){
 let n=Math.max(1,Math.min(10,Math.floor(v('n'))));$('n').value=n
 let html=''
 for(let i=1;i<=n;i++)html+='<tr><td>'+i+'</td>'+['s','t'].map(k=>'<td><input aria-label="'+k+i+'" id="'+k+i+'" type="number" step=".1" value="'+($(k+i)?.value??((k==='s'?4:5*i)/($('dist').selectedIndex?v('pip'):1)))+'"></td>').join('')+'<td><input type="checkbox" aria-label="Trail '+i+'" id="a'+i+'" '+($('a'+i)?.checked?'checked':'')+'></td><td id="r'+i+'"></td></tr>'
 $('legs').innerHTML=html;estimate()
}
function estimate(){
 const dollar=$('mode').selectedIndex===1, scale=$('dist').selectedIndex?v('pip'):1
 $('unit').textContent=dollar?'ریسک کل (دلار)':'لات هر پوزیشن'
 let legs=[]
 for(let i=1;i<=v('n')&&i<=10;i++)legs.push({i,s:v('s'+i)*scale,t:v('t'+i)*scale,trail:$('a'+i).checked})
 let cost=legs.reduce((a,l)=>a+l.s*v('oz'),0),lot=Math.floor((dollar?v('size')/cost:v('size'))*100+1e-9)/100
 let risk=cost*lot
 legs.forEach(l=>$('r'+l.i).textContent=f(l.s*lot*v('oz')))
 $('summary').textContent=legs.length+' × '+f(lot)+' لات'
 $('risk').textContent='ریسک کل $'+f(risk)
 $('plan').textContent=legs.length===3?'در هدف اول، سود پوزیشن‌های ۲ و ۳ قفل و تریل فعال می‌شود. با ادامه تریل نزدیک هدف آخر، آن هدف حذف می‌شود.':'هر پوزیشن حد ضرر و هدف مستقل دارد. خروج گروهی برای سه پوزیشن فعال است.'
 $('preview').textContent=$('summary').textContent
 $('total').textContent='ریسک ورود جدید $'+f(risk)
 $('plan').hidden=!$('auto').checked
 return {legs,lot,risk}
}
function enter(d){
 if(performance.now()-last<1200)return say('Duplicate entry blocked')
 const {legs,lot,risk}=estimate(),auto=$('auto').checked&&legs.length===3
 if(!Number.isFinite(risk)||!(lot>=.01&&v('oz')>0&&v('gap')>0&&v('step')>0&&v('be')>0&&v('be')<1&&v('lock')>0&&v('mins')>=0)||legs.some(l=>!(l.s>0&&l.t>0&&Math.max(l.t,l.s)<q)))return say('Check size, targets, stops and settings')
 if(legs.some(l=>l.trail)&&v('lock')>=legs[0].t)return say('فاصله قفل سود باید از هدف اول کمتر باشد')
 if(auto&&!(legs[0].t<legs[1].t&&legs[1].t<legs[2].t&&v('lock')<legs[0].t))return say('Require lock < TP1 < TP2 < TP3')
 if($('guard').checked&&round(risk+openRisk())>v('cap'))return say('Open risk limit exceeded')
 last=performance.now();seq++
 const finalLeg=legs.reduce((a,b)=>a.t>b.t?a:b)
 const release=v('release')||90
 for(const l of legs){
 let p={...l,release,finalLeg:l===finalLeg,id:seq+'.'+l.i,group:seq,d,lot,entry:q,units:lot*v('oz'),sl:round(q-d*l.s),tp:round(q+d*l.t),auto:auto&&l.i>1,first:legs[0].t,second:legs[1]?.t,stage:0,method:$('method').value,gap:v('gap'),step:v('step'),lock:v('lock'),be:v('be'),alertAt:v('mins')?Date.now()+60000*v('mins'):0}
 positions.push(p);record(p,'Opened')
 }
 tab(1);say('Simulated group opened')
}
function profit(p){return (q-p.entry)*p.d*p.units}
function tighten(p,x,reason){
 x=round(x)
 if((x-p.sl)*p.d<=0||(q-x)*p.d<=0)return false
 p.sl=x;record(p,reason);return true
}
function closeLeg(p,reason){p.realized=profit(p);p.closed=true;record(p,reason);say(p.id+' '+reason)}
function update(p){
 const d=p.d,move=round((q-p.entry)*d)
 if((q-p.sl)*d<=0)return closeLeg(p,'Stop hit')
 const near=p.finalLeg&&p.tp!==null&&move>=round(d*(p.tp-p.entry)*p.release/100)
 if((p.auto||p.trail)&&p.stage===0&&(p.finalLeg&&p.i===1?near:move>=p.first)&&move>p.lock){
 p.stage=1;p.lockedAt=q;p.trail=p.override??true;tighten(p,p.entry+d*p.lock,'Profit lock');record(p,'TP1 reached');say('First level reached')
 }
 if(p.trail&&near&&p.stage===1){
 p.stage=2;p.tp=null;record(p,'Runner target removed');say('Runner active')
 }
 if(p.tp!==null&&(q-p.tp)*d>=0)return closeLeg(p,'Target hit')
 if(p.trail&&p.stage>0&&d*(q-p.lockedAt)>0){
 let x=q-d*p.gap*(p.method==='R multiple'?p.s:1)
 if(p.method==='Step')x=p.sl+d*Math.floor(round((x-p.sl)*d/p.step))*p.step
 tighten(p,x,'Trail')
 }
}
function tick(x){
 // Walk every simulated price increment so crossing several targets preserves event order.
 x=Math.min(3030,Math.max(2970,x))
 while(Math.abs(x-q)>1e-7){q=round(q+Math.sign(x-q)*Math.min(.01,Math.abs(x-q)));open().forEach(update)}
 render()
}
function action(id,a){
 const p=open().find(p=>p.id===id);if(!p)return
 if(a==='close')closeLeg(p,'Manual exit')
 if(a==='be'){
 let target=p.entry+p.d*p.be/p.units
 if(!tighten(p,target,'Break even'))say('BE unavailable or already protected')
 else say('Break even protected')
 }
 if(a==='trail'){p.trail=!p.trail;p.override=p.trail;record(p,p.trail?'Trail on':'Trail off');update(p)}
 if(a==='pause'){p.auto=!p.auto;record(p,p.auto?'Auto exits':'Manual exits');update(p)}
 if(a==='edit'){
 let s=Number(prompt('قیمت حد ضرر را فقط در جهت کاهش ریسک تغییر دهید',p.sl))
 if(!s||!tighten(p,s,'Edited stop'))say('Stop unchanged')
 let t=Number(prompt('قیمت هدف جدید را وارد کنید. خروج این پوزیشن دستی می‌شود.',p.tp??''))
 if(Number.isFinite(t)&&t>0&&(t-q)*p.d>0){p.tp=t;p.auto=false;record(p,'Edited target · manual')}
 }
 render()
}
function bulk(a){
 for(const p of open())if(!(a==='trail'&&p.trail||a==='pause'&&!p.auto))action(p.id,a)
}
function openRisk(){return open().reduce((a,p)=>a+Math.max(0,(p.entry-p.sl)*p.d*p.units),0)}
function tone(value){return round(value)>0?"gain":round(value)<0?"loss":""}
function render(){
 $('price').textContent=f(q);$('slider').value=q;$('count').textContent=open().length

 $('quote').textContent=f(q)
 const floating=open().reduce((a,p)=>a+profit(p),0)
 const net=floating+positions.reduce((a,p)=>a+(p.realized??0),0)
 $('dashboard').className=tone(net)
 $('openRisk').textContent=f(openRisk())+' USD'
 for(const [id,value] of [['pl',floating],['session',net]]){
  $(id).textContent=f(value)+' USD'
  $(id).style.color=value<0?'var(--minus)':value>0?'var(--plus)':'inherit'
 }
 $('cards').innerHTML=open().map(p=>{
 const btn=(a,t)=>'<button onclick="action(\''+p.id+'\',\''+a+'\')">'+t+'</button>'
 return '<article class="'+tone(profit(p))+'"><div class="row"><b>#'+p.id+' '+(p.d>0?'خرید':'فروش')+' · '+f(p.lot)+'</b><em>$'+f(profit(p))+'</em></div><p>ورود '+f(p.entry)+'　حد ضرر '+f(p.sl)+'　هدف '+(p.tp===null?'باز':f(p.tp))+'<br>'+fa(p.method)+' · '+(p.auto?'خروج گروهی بر اساس سطوح اولیه':'خروج مستقل')+'</p><div class="row">'+btn('be','سربه‌سر')+btn('trail',p.trail&&!p.stage?'انتظار هدف اول':p.trail?'تریل روشن':'تریل خاموش')+(p.i>1&&p.second&&positions.filter(l=>l.group===p.group).length===3?btn('pause',p.auto?'خودکار':'دستی'):'')+btn('edit','ویرایش')+btn('close','بستن')+'</div></article>'
 }).join('')||'<p>معامله بازی ندارید. برای ورود به خانه بروید.</p>'
}
setInterval(()=>open().forEach(p=>{if(p.alertAt&&Date.now()>=p.alertAt){p.alertAt=0;record(p,'Time alert');say('Time alert for '+p.id)}}),1000)
function download(){
 let a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob(['\uFEFFTime UTC,Leg,Side,Lot,Entry,Quote,SL,TP,Event,PL USD\r\n'+events.map(e=>e.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
 a.download='Trading Panel - Amir Bayati-journal.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}

function settingsTab(i){
 $('entry').hidden=i!==0;$('management').hidden=i!==1
 $('visualSettings').hidden=i!==2
 if($('journalSettings'))$('journalSettings').hidden=i!==3
 if($('newsSettings'))$('newsSettings').hidden=i!==4
 if($('aiSettings'))$('aiSettings').hidden=i!==5
 if($('learningPage'))$('learningPage').hidden=i!==6
 if($('prefsBox')){
  if($('aiSaveStatus'))$('aiSaveStatus').hidden=i!==5
  $('newsSaveStatus').hidden=i!==4
  $('journalSaveStatus').hidden=i!==3
  $('prefsStatus').hidden=i>=2
  $('visualSaveStatus').hidden=i!==2
 }
 document.querySelectorAll('.tabs button').forEach((b,j)=>b.classList.toggle('active',i===j))
}
function gapUnit(){
 $('gapUnit').textContent=$('method').value==='R multiple'?'فاصله تریل (ضریب R)':'فاصله تریل (دلار/اونس)'
}
function convertDistance(){
 const pip=v('pip'),usePips=$('dist').selectedIndex
 if(!(pip>0)){$('dist').selectedIndex=1-usePips;return say('ابتدا مقدار هر پیپ را تعیین کنید')}
 for(let i=1;i<=v('n');i++)for(let k of ['s','t'])$(k+i).value=round(v(k+i)*(usePips?1/pip:pip))
 estimate()
}
rows();tab(0)
