from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from learning import collect,train,status
from research import run

with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    legs=[dict(id=str(n),sl=96,entry=100) for n in range(3)]
    events=[dict(kind='Panel automation',ticket='2',before=[96,110,.01],after=[101,0,.01]),dict(kind='SL')]
    groups=[dict(number=i,time=i*60,end=i*60+20,session='test',symbol='XAUUSD',buy=True,
                 lot=.03,pnl=2,members=legs,events=events,notes=['private note']) for i in range(1,31)]
    collect(folder,groups,None)
    with patch('research.infer',return_value='suggestions') as llm:
        assert train(folder,'journal')=='ready'
        result=status(folder,'journal')
        assert not llm.called
        report=result['report']['management']
        for k in ('all','stop4','autoSL','lock1','removed3','tracked','legs3','stop4andSL'):
            assert report[k]==dict(n=30,mean=2,wins=30)
        for provider in ('ollama','codex'):
            assert run(folder,'management',provider,False,dict(memory='journal',version=1)).endswith('suggestions')
            prompt,engine=llm.call_args.args
            assert engine==provider and 'private note' not in prompt and 'ticket' not in prompt
        try:run(folder,'management','codex',False,dict(memory='journal',version=2))
        except ValueError:pass
        else:raise AssertionError()
        assert llm.call_count==2
print('PASS saved management report, manual aggregate-only prompts, stale version guard')
