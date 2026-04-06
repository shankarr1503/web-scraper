# EdTech Author — Create Desktop Shortcut
$PythonExe  = "C:\Users\Shankar R\AppData\Local\Programs\Python\Python311\python.exe"
$ProjectDir = "C:\Users\Shankar R\Downloads\Project\Web Scraper"
$MainScript = "$ProjectDir\app\main.py"
$IconFile   = "$ProjectDir\app\assets\icon.ico"
$Desktop    = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = "$Desktop\EdTech Author.lnk"

$WScriptShell = New-Object -ComObject WScript.Shell
$Shortcut = $WScriptShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath       = $PythonExe
$Shortcut.Arguments        = "`"$MainScript`""
$Shortcut.WorkingDirectory = $ProjectDir
$Shortcut.IconLocation     = $IconFile
$Shortcut.Description      = "EdTech Author - Course & Book Writing Platform"
$Shortcut.WindowStyle      = 1   # Normal window
$Shortcut.Save()

Write-Host "Desktop shortcut created: $ShortcutPath"
