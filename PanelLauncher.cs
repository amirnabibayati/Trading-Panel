using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.IO;
using System.Windows.Forms;
class PanelLauncher {
 delegate bool Callback(IntPtr h,IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumWindows(Callback callback,IntPtr l);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder s,int n);
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h,int cmd);
 [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
 [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h,IntPtr z,int x,int y,int w,int height,uint flags);
 [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr h,int index);
 static IntPtr Find(){
  IntPtr result=IntPtr.Zero;
  EnumWindows(delegate(IntPtr h,IntPtr l){
   if(!IsWindowVisible(h))return true;
   var title=new StringBuilder(512);GetWindowText(h,title,512);
   if(!title.ToString().StartsWith("AmirBayati-TradingPanel | MT5"))return true;
   int pid;GetWindowThreadProcessId(h,out pid);
   try{if(Process.GetProcessById(pid).ProcessName=="msedge"){result=h;return false;}}catch(ArgumentException){}
   return true;
  },IntPtr.Zero);
  return result;
 }
 static int Main(){
  CalendarFeed.Refresh(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"calendar-cache.js"));var h=Find();
  if(h==IntPtr.Zero){
   string edge=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),@"Microsoft\Edge\Application\msedge.exe");
   var url=new Uri(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"index.html")).AbsoluteUri;
   Process.Start(edge,"--app="+url+" --window-size=445,690");
   for(int i=0;i<100 && h==IntPtr.Zero;i++){ Thread.Sleep(150);h=Find(); }
  }
  if(h==IntPtr.Zero)return 2;
  if(IsIconic(h))ShowWindow(h,9);
  SetWindowPos(h,new IntPtr(-1),0,0,0,0,3);
  SetForegroundWindow(h);
  Thread.Sleep(400);
  return (GetWindowLong(h,-20)&8)!=0?0:3;
 }
}


