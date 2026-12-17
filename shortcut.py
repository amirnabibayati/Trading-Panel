import ctypes as c,uuid,sys
from pathlib import Path
ole=c.OleDLL('ole32')
ole.CoInitialize(None)
ptr=c.c_void_p
def guid(x):return c.create_string_buffer(uuid.UUID(x).bytes_le)
def call(obj,n,*args):
    v=c.cast(obj,c.POINTER(c.POINTER(ptr))).contents
    fn=c.WINFUNCTYPE(c.c_long,ptr,*[t for t,val in args])(v[n])
    result=fn(obj,*[val for t,val in args])
    if result<0:raise OSError(hex(result & 0xffffffff))
link=ptr()
ole.CoCreateInstance(guid('00021401-0000-0000-C000-000000000046'),None,1,guid('000214F9-0000-0000-C000-000000000046'),c.byref(link))
exe=str(Path('AmirBayati-TradingPanel.exe').resolve())
call(link,20,(c.c_wchar_p,exe))
call(link,9,(c.c_wchar_p,str(Path.cwd())))
icon=str(Path('AB-Monogram.ico').resolve(strict=True))
call(link,17,(c.c_wchar_p,icon),(c.c_int,0))
persist=ptr()
call(link,0,(ptr,guid('0000010b-0000-0000-C000-000000000046')),(ptr,c.byref(persist)))
dest=sys.argv[1]
call(persist,6,(c.c_wchar_p,dest),(c.c_int,1))
call(persist,5,(c.c_wchar_p,dest),(c.c_int,0))
buf=c.create_unicode_buffer(1024)
call(link,3,(c.c_wchar_p,buf),(c.c_int,1024),(ptr,None),(c.c_int,0))
assert buf.value==exe
print('Unicode shortcut OK')

idx=c.c_int()
call(link,16,(c.c_wchar_p,buf),(c.c_int,1024),(ptr,c.byref(idx)))
assert buf.value==icon and idx.value==0
c.windll.shell32.SHChangeNotify(0x2000,5,c.c_wchar_p(dest),None)
print('Icon verified')
