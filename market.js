const zones=[['آسیا (توکیو)','Asia/Tokyo',9],['لندن','Europe/London',8],['نیویورک','America/New_York',8]]
function localTime(d,timeZone){
 return new Intl.DateTimeFormat('en-GB',{timeZone,hourCycle:'h23',hour:'2-digit',minute:'2-digit',weekday:'short'}).format(d)
}
const formats=zones.map(([,zone])=>new Intl.DateTimeFormat('en-GB',{timeZone:zone,hourCycle:'h23',weekday:'short',hour:'2-digit',minute:'2-digit'}))
function schedule(now){
 const active=[],hour=3600000,base=Math.floor(+now/hour)*hour
 let next
 for(let i=0;i<zones.length;i++){
  const [name,,start]=zones[i]
  for(let offset=0;offset<=80;offset++){
   const at=base+offset*hour,local=formats[i].format(at)
   if(/Sat|Sun/.test(local))continue
   const h=Number(local.slice(-5,-3))
   if(!offset&&h>=start&&h<start+9)active.push({name,end:base+(start+9-h)*hour})
   if(offset&&h===start){
    if(!next||at<next.at)next={name,at}
    break
   }
  }
 }
 return {active,next}
}
let currentHour,calendar
function refreshSessions(now=new Date()){
 const hour=Math.floor(+now/3600000)
 if(currentHour!==hour){calendar=schedule(now);currentHour=hour}
 const {active,next}=calendar
 document.getElementById('sessions').innerHTML=active.map(({name,end})=>{
  const seconds=Math.ceil((end-now)/1000)
  return '<div><span>سشن '+name+'</span><span>تا پایان <bdi dir="ltr">'+new Date(seconds*1000).toISOString().slice(11,19)+'</bdi></span></div>'
 }).join('')||'خارج از سه سشن'
 const date=new Date(next.at)
 const weekday=date.toLocaleDateString(document.documentElement?.lang==='en'?'en-GB':'fa-IR',{weekday:'long',timeZone:tehran})
 document.getElementById('upcoming').textContent='سشن بعدی · '+next.name+'، '+weekday+' ساعت '+localTime(date,tehran).slice(-5)+' تهران'
}
const tehran='Asia/Tehran', day=d=>new Intl.DateTimeFormat('sv-SE',{timeZone:tehran}).format(d)
function eventTitle(title){
 const tags=[[/commitments? of traders|CFTC.*positions/i,'CFTC · COT'],[/non.farm employment change|nonfarm payrolls/i,'NFP'],[/consumer price index/i,'CPI'],[/producer price index/i,'PPI'],[/personal consumption expenditures/i,'PCE'],[/gross domestic product/i,'GDP'],[/philly fed manufacturing|philadelphia fed manufacturing/i,'Philly Fed · MBOS'],[/unemployment claims|initial jobless claims/i,'Initial Claims'],[/natural gas storage/i,'EIA'],[/pending home sales/i,'PHSI']]
 const tag=tags.find(([rule])=>rule.test(title))?.[1]
 return tag&&!title.includes(tag)?tag+' — '+title:title
}
function eventPublisher(e){
 if(e.source)return e.source
 const publishers=[
 [/commitments? of traders|CFTC/i,'Commodity Futures Trading Commission (CFTC)'],
 [/ADP/i,'ADP Research'],
 [/Philly Fed|Philadelphia Fed/i,'Federal Reserve Bank of Philadelphia'],
 [/Empire State/i,'Federal Reserve Bank of New York'],
 [/FOMC Member|Fed Chair/i,'Federal Reserve System'],
 [/FOMC|Federal Funds Rate/i,'Federal Open Market Committee (FOMC)'],
 [/TIC Long-Term/i,'U.S. Department of the Treasury'],
 [/API Weekly/i,'American Petroleum Institute (API)'],
 [/unemployment claims|jobless claims/i,'U.S. Department of Labor (DOL)'],
 [/\b(CPI|PPI|JOLTS)\b|consumer price index|producer price index|non.farm employment change|nonfarm payrolls|import prices|average hourly earnings|unemployment rate/i,'U.S. Bureau of Labor Statistics (BLS)'],
 [/pending home sales|existing home sales/i,'National Association of Realtors (NAR)'],
 [/building permits|housing starts|retail sales|business inventories|durable goods orders|factory orders|new home sales/i,'U.S. Census Bureau'],
 [/capacity utilization|industrial production/i,'Board of Governors of the Federal Reserve System'],
 [/\bISM\b/i,'Institute for Supply Management (ISM)'],
 [/^(Flash |Final )?(Manufacturing|Services) PMI/i,'S&P Global'],
 [/NAHB/i,'National Association of Home Builders (NAHB)'],
 [/crude oil inventories|natural gas storage/i,'U.S. Energy Information Administration (EIA)'],
 [/\b(GDP|PCE)\b|current account|personal income|personal spending/i,'U.S. Bureau of Economic Analysis (BEA)'],
 [/UoM/i,'University of Michigan Surveys of Consumers'],
 [/^CB (Leading Index|Consumer Confidence)/i,'The Conference Board']]
 return publishers.find(([rule])=>rule.test(e.title))?.[1]||''
}
function visibleNews(events,now,get){
 return events.filter(e=>get('news'+e.impact)?.checked!==false&&(!get('newsUpcoming')?.checked||e.d>=now))
}
let moveKey='',moveTime=0,moveBusy=false,observedMoves={}
async function updateMoves(shown,now){
 if(typeof api!=='function'||typeof feed==='undefined'||!feed?.binding||!connected||document.getElementById('news').closest('section').hidden)return
 const times=[...new Set(shown.map(e=>+e.d/1000).filter(t=>t+300<=+now/1000))]
 const key=feed.binding+'|'+feed.symbol+'|'+times.join(',')
 if(moveBusy||!times.length||(key===moveKey&&Date.now()-moveTime<60000))return
 moveBusy=true
 try{
  const result=await api('newsMoves',{times})
  if(result===null){setTimeout(()=>refreshMarket(),1500);return}
  if(!connected||!key.startsWith(feed.binding+'|'+feed.symbol+'|'))return
  moveKey=key;moveTime=Date.now();observedMoves=result
  refreshMarket()
 }catch{moveTime=Date.now();moveKey=key;observedMoves={}}
 finally{moveBusy=false}
}
function refreshMarket(now=new Date()){
 const get=id=>document.getElementById(id)
 refreshSessions(now)
 get('clock').textContent='تهران '+localTime(now,tehran).slice(-5)
 get('today').textContent=now.toLocaleDateString(document.documentElement?.lang==='en'?'en-GB':'fa-IR',{timeZone:tehran,dateStyle:'full'})+' · ساعت تهران'
 const box=get('news');box.replaceChildren()
 const list=(window.week||[]).map(e=>({...e,d:new Date(e.date)})).filter(e=>Number.isFinite(+e.d)&&e.country==='USD').sort((a,b)=>a.d-b.d)
 const today=list.filter(e=>day(e.d)===day(now))
 if(!today.length)box.textContent='برای امروز داده‌ای در دسترس نیست. تقویم اصلی را بررسی کنید.'
 const shown=visibleNews(today,now,get)
 if(today.length&&!shown.length)box.textContent='با فیلتر فعلی رویدادی برای نمایش نیست'
 const stamp=Number(document.querySelector('meta[name="calendar-time"]')?.content)
 for(const id of ['newsFreshness','newsCacheInfo']){
  const info=get(id)
  if(!info)continue
  const en=document.documentElement.lang==='en'
  const stale=!stamp||now-stamp>86400000
  info.style.color=stale?'var(--amber)':''
  info.textContent=(en?'Local calendar · ':'تقویم محلی · ')+(stamp?day(new Date(stamp))+' '+localTime(new Date(stamp),tehran).slice(-5):'—')+(stale?(en?' · Check the source':' · منبع را بررسی کنید'):'')
 }
 updateMoves(shown,now)
 for(const e of shown){
  const row=document.createElement('p'), title=document.createElement('div')
  row.className='row'
  row.style.color='inherit'
  row.textContent=localTime(e.d,tehran).slice(-5)+' · '+({High:'زیاد',Medium:'متوسط',Low:'کم',Holiday:'تعطیل'}[e.impact]||'نامشخص')+' · '+(e.d<now?'گذشته':'پیش رو')
  title.dir='auto';title.textContent=eventTitle(e.title)
  const card=document.createElement('div')
  const delta=moveKey&&connected&&moveKey.startsWith(feed?.binding+'|'+feed?.symbol+'|')?observedMoves[+e.d/1000]:null
  card.dataset.gold=delta>0?'up':delta<0?'down':'neutral'
  card.append(row,title)
  const publisher=eventPublisher(e)
  const info=document.createElement('small')
  info.dir='ltr';info.className='newsOriginal'
  title.className='newsOriginal';title.dir='ltr'
  const source=document.createElement('a')
  source.textContent='Forex Factory'
  source.href='https://www.forexfactory.com/calendar?day='+e.d.toLocaleDateString('en-US',{month:'short',timeZone:'America/New_York'}).toLowerCase()+e.d.toLocaleDateString('en-US',{day:'numeric',timeZone:'America/New_York'})+'.'+e.d.toLocaleDateString('en-US',{year:'numeric',timeZone:'America/New_York'})
  source.target='_blank';source.rel='noopener noreferrer'
  if(publisher)info.append(publisher,document.createElement('br'))
  info.append('Calendar · ',source)
  card.append(info)
  const stats=document.createElement('small')
  stats.dir='ltr';stats.className='newsOriginal'
  stats.textContent=[['Previous',e.previous],['Forecast',e.forecast],['Actual',e.actual]].map(([k,v])=>k+' '+(v==null||v===''?'—':v)).join('  ·  ')
  card.append(stats)
  if(Number.isFinite(delta)){
   const change=document.createElement('small')
   change.textContent=(document.documentElement.lang==='en'?'Observed 5 min · USD/oz ':'حرکت واقعی ۵ دقیقه · دلار بر اونس ')+(delta>0?'↑ +':delta<0?'↓ −':'')+Math.abs(delta)
   card.append(change)
  }
  box.append(card,document.createElement('hr'))
 }
}
setInterval(()=>refreshSessions(),1000);refreshMarket();setInterval(()=>refreshMarket(),30000)
function reloadNews(){
 const script=document.createElement('script')
 script.src='calendar-cache.js?time='+Date.now()
 script.onload=()=>{refreshMarket();script.remove()}
 document.head.append(script)
}

