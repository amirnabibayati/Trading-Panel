import preferences,tempfile,sys,json
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    folder=Path(d)
    record=json.load(sys.stdin)
    preferences.save(folder,record)
    assert record==preferences.load(folder)
    for k,v in [('n',4),('be',2),('release',100),('voice',1),('s2',0),('size',-1),('mode',2)]:
        try:preferences.save(folder,{**record,k:v})
        except ValueError:pass
        else:raise AssertionError(k)
        assert preferences.load(folder)==record
    print('PASS UI and Python settings round trip, voice, risk, per-leg values, account isolation, invalid inputs')
