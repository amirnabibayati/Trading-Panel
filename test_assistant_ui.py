"""Isolated browser smoke test with a mock backend and disposable profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    page=Path(tmp)/'test.html'
    page.write_text("""<html lang="fa"><meta charset="utf-8"><body>
    <div id="quoteBar"></div><div></div><div id="aiSettings"></div><div id="aiSaveStatus"></div>
    <input id="guard" type="checkbox" checked><input id="cap" value="50"><select id="mode"><option>lot</option></select>
    <script>
    const $=id=>document.getElementById(id),v=id=>Number($(id).value)
    let selectedMode=0,connected=true,busy=false,feed={binding:'x',mode:0,enabled:true,risk:0,ask:3000,bid:2999.9,spread:.1}
    let cfg={enabled:true,signal:'python',provider:'off',adaptive:true,threshold:40,frameWeights:{M1:10,M3:20,M5:40,M15:30,M30:15,H1:10,H4:5},frames:['M1','M3','M5','M15'],base:'M1',fast:20,slow:50,atrPeriod:14,rsiPeriod:14,lookback:20,atrFactor:1,maxSpread:0,minRR:0,newsMinutes:30,maxCalls:3,detail:'full',validity:60}
    cfg.profiles=Object.fromEntries(['trend','range','breakout','reversal'].map(key=>[key,Array(7).fill(10)]))
    let refresh,side=1,now=Date.now(),calls=0
    Date.now=()=>now
    window.setInterval=(f,t)=>{if(t===250)refresh=f}
    function estimate(){return {lot:.01,legs:[{s:4,t:5}]}}
    async function api(op,args){
      if(op==='reviewSignal'){calls++;return {direction:side,price:3000,atr:2,risk:4,market:{score:side*63},stamp:now/1000,waitMs:3000}}
      if(op==='reviewSave')cfg={...cfg,...args}
      return cfg
    }
    </script><script>"""+Path('entry-review.js').read_text('utf8')+"""</script>
    <script>
    (async()=>{
      await Promise.resolve()
      const btn=$('reviewOpen')
      for(let i=0;i<1200;i++){
        side=i%3-1;now+=3000
        await refresh()
        if((btn.dataset.side||'')!==['sell','','buy'][side+1])throw Error('direction')
        await refresh()
      }
      if(calls!==1200)throw Error('cadence')
      $('regimeProfile').value='range';$('regimeProfile').onchange()
      if(!$('weightstrend').hidden||$('weightsrange').hidden)throw Error('profile')
      $('algorange1').value=0
      $('weightM5').value=45
      await window.saveEntryReview()
      if(cfg.frameWeights.M5!==45||cfg.profiles.range[1]!==0)throw Error('weight')
      $('reviewAdaptive').value='no'
      await window.saveEntryReview()
      if(cfg.adaptive||!$('regimeSettings').hidden)throw Error('classic')
      $('reviewEnabled').checked=false
      await window.saveEntryReview()
      await refresh()
      if(!btn.hidden||calls!==1200)throw Error('disabled')
      document.title='PASS_UI'
    })()
    </script></body></html>""",'utf8')
    result=subprocess.run([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless','--disable-gpu','--no-first-run','--disable-background-networking','--user-data-dir='+str(Path(tmp)/'profile'),'--dump-dom',page.as_uri()],capture_output=True,timeout=25)
    assert b'<title>PASS_UI</title>' in result.stdout, result.stderr[-400:]
    print('PASS 1200 signal cycles, 3s throttle, direction, weight, classic and off')
