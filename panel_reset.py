"""Reset only panel-owned local files. Never send a trading request."""
import json,re,tempfile
from pathlib import Path

def reset(root,engine,capture,archive,confirmation):
    if confirmation!='RESET':raise ValueError('RESET')
    account,_=engine.account()
    if capture.job or (archive.job and not archive.job.done()):
        raise ValueError('صبر کنید تا ذخیره فایل یا برش عکس تمام شود')
    root=Path(root).resolve()
    files=[root/n for n in ('performance.json','review-settings.json','news-ai.json','dark-journal.flag','journal-photos.flag','trader-name.txt','window-position.json')]
    journals=root/'journals'
    if journals.resolve()!=journals:raise ValueError('Invalid journal path')
    for folder in journals.iterdir():
        if not re.fullmatch('[a-f0-9]{16}',folder.name):continue
        if folder.resolve()!=folder:raise ValueError('Invalid account path')
        state=folder/'state.json'
        if state.exists():
            records=json.loads(state.read_text('utf8'))
            if any(not item.get('end') for item in records.values()):
                raise ValueError('ابتدا وضعیت معاملات باز یا نامشخص همه حساب‌ها را بررسی کنید')
        for directory in (folder,folder/'progress'):
            if directory.resolve()!=directory:raise ValueError('Invalid photo path')
            if not directory.exists():continue
            for f in directory.iterdir():
                if re.fullmatch(r'(?:journal-clock[.]json|native[.]json|(?:journal|market|combined)[.]sqlite(?:-journal|-wal|-shm)?|learning[.]json|state[.]json|settings[.]json|Trading-History[.]xlsx|Trade-[0-9]+[.](?:pdf|xlsx)|[0-9]+-(?:before|after)[.]jpg)',f.name):
                    files.append(f)
    if any(f.resolve()!=f or (f.exists() and not f.is_file()) for f in files):
        raise ValueError('Invalid reset path')
    if engine.m.positions_get()!=() or any(not r.get('end') for r in engine.db.values()):
        raise ValueError('ابتدا وضعیت معاملات باز یا نامشخص همه حساب‌ها را بررسی کنید')
    engine.account()
    # Stage every file before removing anything, so locked Excel files abort cleanly.
    stage=Path(tempfile.mkdtemp(prefix='.reset-',dir=root))
    moved=[]
    try:
        for i,f in enumerate(files):
            if f.exists():
                target=stage/str(i)
                f.rename(target)
                moved.append((f,target))
    except OSError:
        for f,target in reversed(moved):target.rename(f)
        stage.rmdir()
        raise ValueError('فایل‌های باز ژورنال را ببندید و دوباره تلاش کنید')
    engine.db.clear()
    engine.base=account.equity
    archive.job=archive.last=None
    archive.retry=0
    archive.issue=''
    capture.pending=None
    capture.message=''
    capture.revision+=1
    for _,target in moved:target.unlink()
    stage.rmdir()
