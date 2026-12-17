import base64
from io import BytesIO
from PIL import Image
def paths(storage,key):
    if not key.isascii() or not key.isdigit():raise ValueError('شناسه نامعتبر')
    return [storage/f'{key}-{slot}.jpg' for slot in ('before','after')]
def photos(storage,key):
    return [p.read_bytes() if p.exists() else None for p in paths(storage,key)]
def charts(storage,data):
    files=paths(storage,data['id'])
    if data['op']=='attach':
        slot=data['slot']
        if slot not in (0,1):raise ValueError('جایگاه نامعتبر')
        p=files[slot]
        if data['image'] is None:
            p.unlink(missing_ok=True)
        else:
            raw=base64.b64decode(data['image'],validate=True)
            with Image.open(BytesIO(raw)) as im:
                if im.format!='JPEG' or max(im.size)>2400:raise ValueError('تصویر نامعتبر')
                im.load()
            temp=p.with_suffix('.tmp')
            temp.write_bytes(raw)
            temp.replace(p)
        return {'ok':True}
    return [base64.b64encode(b).decode() if b else None for b in photos(storage,data['id'])]
