@echo off
cd /d "%~dp0"

powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup') + '\DailyChecklist.lnk'); $s.TargetPath='%~dp0start_notifier.vbs'; $s.WorkingDirectory='%~dp0'; $s.Save()"

start "" wscript.exe "%~dp0start_notifier.vbs"
echo Auto-reminders enabled! You can close this window.
timeout /t 3 >nul