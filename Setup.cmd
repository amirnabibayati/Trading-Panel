@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .venv || goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
"%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /win32icon:AB-Monogram.ico /out:AmirBayati-TradingPanel.exe StartPanel.cs || goto failed
echo Ready. Sign in to your demo account in MT5 before running Open-Panel.cmd.
pause
exit /b 0
:failed
echo Setup failed. Check Python 3.12 x64, network access and .NET Framework.
pause
exit /b 1
