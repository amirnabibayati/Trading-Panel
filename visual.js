;(()=>{
 const root=document.documentElement,byId=id=>document.getElementById(id)
 const theme=byId('lookTheme'),status=byId('lookStatus')
 const chips=[...byId('lookColors').querySelectorAll('button')]
 const controls=['Font','Size','Weight','Spacing','Corners'].map(k=>byId('look'+k))
 const file=location.protocol==='file:',key='abVisual'
 const read=()=>file?localStorage.getItem(key):document.cookie.split('; ').find(x=>x.startsWith(key+'='))?.slice(key.length+1)
 function apply(color,save){
  const values=[color]
  root.dataset.accent=color
  for(const chip of chips)chip.setAttribute('aria-pressed',String(chip.dataset.color===color))
  for(const field of controls){
   root.dataset[field.id]=field.value
   values.push(field.value)
  }
  if(!save)return
  try{
   const value=values.join('.')
   if(file)localStorage.setItem(key,value)
   else document.cookie=key+'='+value+'; Max-Age=31536000; Path=/; SameSite=Strict'
   status.textContent=read()===value?'ظاهر ذخیره شد':'ذخیره ظاهر انجام نشد'
  }catch{status.textContent='ذخیره ظاهر انجام نشد'}
  const summary=byId('visualSaveStatus')
  if(summary)summary.textContent=status.textContent
 }
 function restore(values,save){
  controls.forEach((field,i)=>{
   field.value=[...field.options].some(o=>o.value===values[i+1])?values[i+1]:field.options[0].value
   if(field.id==='lookSize'&&!['small','normal','large','xl'].includes(values[i+1]))field.value='normal'
  })
  apply(chips.some(b=>b.dataset.color===values[0])?values[0]:'mint',save)
 }
 let values=[]
 try{values=(read()||'').split('.')}catch{}
 restore(values,false)
 for(const chip of chips)chip.onclick=()=>apply(chip.dataset.color,true)
 for(const field of controls)field.onchange=()=>apply(root.dataset.accent,true)
 const sync=()=>theme.value=root.dataset.theme||'dark'
 sync()
 new MutationObserver(sync).observe(root,{attributes:true,attributeFilter:['data-theme']})
 theme.onchange=()=>{setPanelTheme(theme.value==='light',true);apply(root.dataset.accent,true)}
 byId('lookReset').onclick=()=>{setPanelTheme(false,true);restore([],true)}
})()
