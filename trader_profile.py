from pathlib import Path

PROFILE=Path(__file__).with_name('trader-name.txt')

def trader_name():
    try:return PROFILE.read_text('utf-8').strip() or 'Amir Bayati'
    except FileNotFoundError:return 'Amir Bayati'

def save_name(value):
    if not isinstance(value,str) or not 1<=len(value.strip())<=60 or any(ord(ch)<32 for ch in value):
        raise ValueError('نام معامله‌گر را وارد کنید')
    temp=PROFILE.with_suffix('.tmp')
    temp.write_text(value.strip(),'utf-8')
    temp.replace(PROFILE)
