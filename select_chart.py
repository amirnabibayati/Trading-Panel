"""One explicit rectangle selection. No clipboard access or background recording."""
import ctypes,sys,time
from PIL import ImageGrab
import tkinter as tk
u=ctypes.windll.user32
u.SetProcessDPIAware()
x,y,w,h=[u.GetSystemMetrics(k) for k in (76,77,78,79)]
root=tk.Tk()
root.overrideredirect(True)
root.attributes('-topmost',True)
root.attributes('-alpha',0.28)
root.geometry(f'{w}x{h}+0+0')
canvas=tk.Canvas(root,bg='#081629',highlightthickness=0,cursor='crosshair')
canvas.pack(fill='both',expand=True)
root.update_idletasks()
u.SetWindowPos(u.GetParent(root.winfo_id()) or root.winfo_id(),-1,x,y,w,h,0)
start=None
region=None
def begin(e):
    global start
    start=(e.x_root,e.y_root)
def move(e):
    if start:
        canvas.delete('box')
        canvas.create_rectangle(start[0]-canvas.winfo_rootx(),start[1]-canvas.winfo_rooty(),e.x,e.y,outline='#56ffcb',width=5,fill='white',tags='box')
def end(e):
    global region
    if not start:return
    a,b=sorted((start[0],e.x_root));c,d=sorted((start[1],e.y_root))
    if b-a>=32 and d-c>=32:region=(a,c,b,d)
    root.destroy()
canvas.bind('<ButtonPress-1>',begin)
canvas.bind('<B1-Motion>',move)
canvas.bind('<ButtonRelease-1>',end)
root.bind('<Escape>',lambda e:root.destroy())
root.bind('<Button-3>',lambda e:root.destroy())
root.after(60000,root.destroy)
root.focus_force()
root.mainloop()
if not region:sys.exit(2)
time.sleep(.16)
im=ImageGrab.grab(bbox=region,all_screens=True)
im.thumbnail((2400,2400))
im.convert('RGB').save(sys.argv[1],format='JPEG',quality=94)
