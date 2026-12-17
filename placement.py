"""Store the panel's normal window rectangle in physical desktop pixels."""
from topmost import locate,valid,u,ptr
from ctypes import Structure,byref,sizeof,windll
from ctypes.wintypes import RECT,DWORD
from pathlib import Path
import time,sys,json
file=Path(__file__).with_name('window-position.json')
class MonitorInfo(Structure):
    _fields_=[('size',DWORD),('monitor',RECT),('work',RECT),('flags',DWORD)]
def fit(rect,area):
    x,y,w,h=rect
    left,top,right,bottom=area
    w=min(w,right-left);h=min(h,bottom-top)
    return (min(max(x,left),right-w),min(max(y,top),bottom-h),w,h)
def bounds(rect):
    x,y,w,h=rect
    u.MonitorFromRect.restype=ptr
    monitor=u.MonitorFromRect(byref(RECT(x,y,x+w,y+h)),2)
    info=MonitorInfo();info.size=sizeof(info)
    if not u.GetMonitorInfoW(ptr(monitor),byref(info)):return None
    r=info.work
    return fit(rect,(r.left,r.top,r.right,r.bottom))
def read():
    try:
        values=json.loads(file.read_text('utf8'))
        rect=tuple(values[k] for k in ('x','y','width','height'))
        if all(type(v)==int and abs(v)<1000000 for v in rect) and min(rect[2:])>100:
            return bounds(rect)
    except (OSError,ValueError,TypeError,KeyError):pass
def save(rect):
    tmp=file.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(zip(('x','y','width','height'),rect))),encoding='utf8')
    tmp.replace(file)
def current(h):
    if not u.IsWindowVisible(ptr(h)) or u.IsIconic(ptr(h)) or u.IsZoomed(ptr(h)):return None
    r=RECT()
    if u.GetWindowRect(ptr(h),byref(r)) and min(r.right-r.left,r.bottom-r.top)>100:
        return r.left,r.top,r.right-r.left,r.bottom-r.top
def watch(h,restore):
    if not h or not valid(h):return
    mutex=windll.kernel32.CreateMutexW(None,False,'Local\\AmirBayatiPlacement'+str(h))
    if windll.kernel32.GetLastError()==183:return
    last=read() if restore else None
    if last and current(h):
        u.SetWindowPos(ptr(h),None,*last,0x14)
    while u.IsWindow(ptr(h)) and valid(h):
        value=current(h)
        if value and value!=last:
            try:save(value);last=value
            except OSError:pass
        time.sleep(.25)
if __name__=='__main__':
    try:u.SetThreadDpiAwarenessContext(ptr(-4))
    except AttributeError:u.SetProcessDPIAware()
    watch(int(sys.argv[1]) if len(sys.argv)>1 else locate(),len(sys.argv)>1)
