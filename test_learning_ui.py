"""Isolated browser smoke test with a mock backend and disposable profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    page=Path(tmp)/'test.html'
    page.write_text("""<html lang="fa"><meta charset="utf-8"><body>
    <div id="learningBox"></div><button id="savePrefs"></button>
    <script>
    const $=id=>document.getElementById(id),feed={binding:'fake'},busy=false,settings={}
    async function api(op,d){
      if(d.action==='save')settings[d.source]=d.engine
      return {engine:settings[d.source]||'stats',history:[],mode:'manual',count:50,postMinutes:15}
    }
    </script><script>"""+Path('learning.js').read_text('utf8')+"""</script>
    <script>
    (async()=>{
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
