import json,re
from pathlib import Path
from functools import lru_cache
@lru_cache(maxsize=2)
def translator(lang):
    if lang!='en':return lambda s:s
    mapping=json.loads(Path(__file__).with_name('panel-en.json').read_text('utf8'))
    regex=re.compile(r'(?<![آ-ی‌])(?:'+'|'.join(map(re.escape,sorted(mapping,key=len,reverse=True)))+r')(?![آ-ی‌])')
    return lambda text:regex.sub(lambda m:mapping[m[0]],text)
