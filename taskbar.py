"""Set the shell identity and both window icons for the panel's Edge app window."""
import ctypes as c
from pathlib import Path
import uuid,time,sys
root=Path(__file__).resolve().parent
icon=str(root/'AB-Monogram.ico')
exe=str(root/'AmirBayati-TradingPanel.exe')
app_id='AmirBayati.TradingPanel.MT5'
title=('Trading Panel - Amir Bayati | MT5','AmirBayati-TradingPanel | MT5 Live')
ptr=c.c_void_p
user=c.windll.user32
shell=c.OleDLL('shell32')
ole=c.OleDLL('ole32')
def guid(value):
    return c.create_string_buffer(uuid.UUID(value).bytes_le)
def call(store,n,*args):
    v=c.cast(store,c.POINTER(c.POINTER(ptr))).contents
    result=c.WINFUNCTYPE(c.c_long,ptr,*([ptr]*len(args)))(v[n])(store,*args)
    if result<0:raise OSError(hex(result & 0xffffffff))
def set_identity(hwnd):
    store=ptr()
    shell.SHGetPropertyStoreForWindow(ptr(hwnd),guid('886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99'),c.byref(store))
    try:
        for pid,text in [(2,'"'+exe+'"'),(3,icon+',0'),(4,'Trading Panel'),(5,app_id)]:
            key=c.create_string_buffer(uuid.UUID('9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3').bytes_le+pid.to_bytes(4,'little'))
            value=c.create_string_buffer(24)
            buf=c.create_unicode_buffer(text)
            c.c_ushort.from_buffer(value).value=31
            ptr.from_buffer(value,8).value=c.addressof(buf)
            call(store,6,key,value)
        call(store,7)
        read=c.create_string_buffer(24)
        call(store,5,key,read)
        try:return c.c_ushort.from_buffer(read).value==31 and c.wstring_at(ptr.from_buffer(read,8).value)==app_id
        finally:ole.PropVariantClear(read)
    finally:call(store,2)
def matches_title(text):
    return text=='Trading Panel' or text.startswith(title+('Trading Panel - Microsoft Edge',))

def name(h):
    text=c.create_unicode_buffer(512)
    user.GetWindowTextW(ptr(h),text,512)
    return text.value
def message(h,msg,kind,handle=0):
    out=c.c_size_t()
    if not user.SendMessageTimeoutW(ptr(h),msg,kind,ptr(handle),2,300,c.byref(out)):return None
    return out.value
def run(h):
    if not matches_title(name(h)):return
    mutex=c.windll.kernel32.CreateMutexW(None,False,'Local\\AmirBayatiIcon'+str(h))
    if c.windll.kernel32.GetLastError()==183:return
    ole.CoInitialize(None)
    user.LoadImageW.restype=ptr
    icons={k:user.LoadImageW(None,c.c_wchar_p(icon),1,size,size,16) for k,size in [(0,24),(1,64)]}
    if not all(icons.values()):raise RuntimeError('ICO load failed')
    identity=set_identity(h)
    count=0
    while user.IsWindow(ptr(h)):
        if matches_title(name(h)):
            for k,handle in icons.items():
                if message(h,127,k)!=handle:message(h,128,k,handle)
            if count in (0,2):
                valid=[message(h,127,k)==handle for k,handle in icons.items()]
                with (root/'icon.log').open('a') as log:print(h,'AppID:',identity,'small/big:',valid,file=log)
        count+=1
        time.sleep(2)
if __name__=='__main__':
    if len(sys.argv)>1:run(int(sys.argv[1]))
    else:
        matches=[]
        @c.WINFUNCTYPE(c.c_bool,ptr,ptr)
        def visit(h,x):
            if user.IsWindowVisible(ptr(h)) and matches_title(name(h)):matches.append(h)
            return True
        user.EnumWindows(visit,0)
        if len(matches)==1:run(matches[0])
        else:print('matches',len(matches))
