"""Maintain topmost without activating, moving or restoring a minimized panel."""
import ctypes as c
import sys,time
u=c.windll.user32
ptr=c.c_void_p
title=('Trading Panel - Amir Bayati | MT5','AmirBayati-TradingPanel | MT5 Live')
def valid(h):
    name=c.create_unicode_buffer(512)
    u.GetWindowTextW(ptr(h),name,512)
    return name.value=='Trading Panel' or name.value.startswith(title+('Trading Panel - Microsoft Edge',))
def locate():
    hits=[]
    @c.WINFUNCTYPE(c.c_bool,ptr,ptr)
    def visit(h,_):
        if u.IsWindowVisible(ptr(h)) and valid(h):hits.append(h)
        return True
    u.EnumWindows(visit,0)
    return hits[0] if len(hits)==1 else None
def pinned(h):
    return bool(u.GetWindowLongW(ptr(h),-20)&8)
def maintain(h):
    if not u.IsWindowVisible(ptr(h)) or u.IsIconic(ptr(h)):return
    if not pinned(h):
        u.SetWindowPos(ptr(h),ptr(-1),0,0,0,0,0x0013)
def watch(h):
    if not h or not valid(h):return
    mutex=c.windll.kernel32.CreateMutexW(None,False,'Local\\AmirBayatiAlwaysOnTop'+str(h))
    if c.windll.kernel32.GetLastError()==183:return
    while u.IsWindow(ptr(h)):
        if valid(h):maintain(h)
        time.sleep(.25)
if __name__=='__main__':
    watch(int(sys.argv[1]) if len(sys.argv)>1 else locate())
