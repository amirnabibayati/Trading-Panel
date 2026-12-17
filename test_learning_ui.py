"""Isolated browser smoke test with a mock backend and disposable profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    page=Path(tmp)/'test.html'
    desk=Path('desk.js').read_text('utf8')
    navigation=desk[desk.index('function tab(i)'):desk.index('function toggleSettings')]
    navigation+=desk[desk.index('function settingsTab(i)'):desk.index('function gapUnit()')]
    page.write_text("""<html lang="fa"><meta charset="utf-8"><body>
    <nav></nav><button id="settingsMenu"></button><section></section><section></section>
    <section id="panelSettings"><div class="tabs"></div><div id="entry"></div><div id="management"></div><div id="visualSettings"></div><div id="aiSettings"></div></section><section></section><section></section><button id="savePrefs"></button>
    <script>
    const $=id=>document.getElementById(id),feed={binding:'fake'},busy=false,settings={}
    const sections=document.querySelectorAll('section')
    function render(){}
    async function api(op,d){
      if(op==='labConfig')return {profile:'balanced',quote:200,signal:12}
      if(d.action==='save')settings[d.source]=d.engine
      return {engine:settings[d.source]||'stats',history:[],mode:'manual',count:50,postMinutes:15}
    }
    </script><script>"""+navigation+Path('lab.js').read_text('utf8')+Path('learning.js').read_text('utf8')+"""</script>
    <script>
    (async()=>{
      await Promise.resolve()
      tab(2);settingsTab(5)
      if(!$('learningPage').hidden||!$('aiSettings').contains($('labSave'))||$('aiSettings').contains($('learningBox')))throw Error('settings')
      if(document.querySelector('nav #learningTab'))throw Error('main nav')
      $('learningTab').click()
      if($('learningPage').hidden||$('panelSettings').hidden||!$('aiSettings').hidden||!$('learningPage').contains($('labDeep')))throw Error('tab')
      await Promise.resolve()
      for(const src of ['combined','market','journal']){
        document.querySelector('#memoryChoices [value='+src+']').click()
        await Promise.resolve()
        for(const b of document.querySelectorAll('#engineChoices button')){
          b.click()
          $('learnSave').click()
          await Promise.resolve()
          if(settings[src]!==b.value||b.getAttribute('aria-pressed')!=='true'||$('learnTrain').disabled)throw Error(src+b.value)
        }
      }
      document.title='PASS_UI'
    })()
    </script></body></html>""",'utf8')
    result=subprocess.run([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless','--disable-gpu','--no-first-run','--disable-background-networking','--user-data-dir='+str(Path(tmp)/'profile'),'--dump-dom',page.as_uri()],capture_output=True,timeout=25)
    assert b'<title>PASS_UI</title>' in result.stdout, result.stderr[-400:]
    print('PASS 3 memories x 4 engine button selections and saves')
