using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
class Panel {
 [STAThread] static void Main(){
 var folder=AppDomain.CurrentDomain.BaseDirectory;
 string exe=Path.Combine(folder,@".venv\Scripts\pythonw.exe");
 if(!File.Exists(exe))exe=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),@".cache\codex-runtimes\codex-primary-runtime\dependencies\python\pythonw.exe");
 if(!File.Exists(exe)){MessageBox.Show("Python runtime not found");return;}
 Process.Start(new ProcessStartInfo(exe,"panel.py"){WorkingDirectory=folder,UseShellExecute=false,CreateNoWindow=true});
 }
}
