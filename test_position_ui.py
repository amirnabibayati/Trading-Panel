"""Isolated browser smoke test with a mock backend and disposable profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    page=Path(tmp)/'test.html'
    src=Path('live.js').read_text('utf8')
    code=src[src.index('const tradeNotice='):src.index('function tradePath(')]
    page.write_text("""<html lang="fa"><meta charset="utf-8"><body>
    <div id="cards"></div><input id="pip" value=".1"><input id="be" value=".5">
    <select id="dist"><option>USD</option><option selected>pip</option></select>
    <script>
    const $=id=>document.getElementById(id),v=id=>Number($(id).value)
    let busy=false,connected=true,request,feed={binding:'x'}
    async function command(op,args){request={op,...args};return true}
    """+code+"""
    ;(async()=>{
      for(const d of [1,-1]){
        const r={id:'123',entry:3000,currentSL:3000-4*d,currentTP:3000+10*d,current:3000+d,buy:d===1,plan:{group:'g'}}
        feed.rows=[r]
        await doTrade('123','edit')
        if(v('editSL')!==40||v('editTP')!==100)throw Error('pip')
        $('editUnit').selectedIndex=2;$('editUnit').onchange()
        if(v('editSL')!==r.currentSL||v('editTP')!==r.currentTP)throw Error('absolute')
        $('editUnit').selectedIndex=0;$('editUnit').onchange()
        if(v('editSL')!==4||v('editTP')!==10)throw Error('usd')
        request=null
        $('editSL').value=5;await $('applyEdit').onclick()
        if(request?.sl!==3000-d*5)throw Error('manual widening')
        await doTrade('123','edit')
        $('editUnit').selectedIndex=0;$('editUnit').onchange()
        $('editSL').value=3;$('editTP').value=7;$('editTrail').click()
        await $('applyEdit').onclick()
        if(!request.trail||request.sl!==3000-d*3||request.tp!==3000+d*7)throw Error('edit')
        await doTrade('123','edit')
        $('editUnit').selectedIndex=2;$('editUnit').onchange()
        $('editSL').value=3000+d*.5;$('editTP').value=3000+d*6.75
        $('editUnit').selectedIndex=1;$('editUnit').onchange()
        if(v('editSL')!==-5||v('editTP')!==67.5)throw Error('profit stop')
        $('editUnit').selectedIndex=2;$('editUnit').onchange()
        await $('applyEdit').onclick()
        if(request.sl!==3000+d*.5||request.tp!==3000+d*6.75)throw Error('price edit')
        r.currentTP=0
        await doTrade('123','edit')
        $('editUnit').selectedIndex=2;$('editUnit').onchange()
        if(v('editTP')!==0)throw Error('released TP')
        $('exitEdit').click()
        feed.nativeMode=true;feed.nativeVersion=0;request=null
        await doTrade('123','be')
        if(request||!tradeNotice.textContent.includes('ABEngine111'))throw Error('version guard')
        feed.nativeVersion=111
        await doTrade('123','be')
        if(request.cancel||request.be!==.5)throw Error('arm')
        r.bePending=.5
        await doTrade('123','be')
        if(!request.cancel)throw Error('cancel')
      }
      document.title='PASS_UI'
    })()
    </script></body></html>""",'utf8')
    result=subprocess.run([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless','--disable-gpu','--no-first-run','--disable-background-networking','--user-data-dir='+str(Path(tmp)/'profile'),'--dump-dom',page.as_uri()],capture_output=True,timeout=25)
    assert b'<title>PASS_UI</title>' in result.stdout, result.stderr[-400:]
    print('PASS buy/sell pip conversion, manual SL widening, edit, BE and cancel')
