"""Create desktop shortcut for EdTech Author app."""
import os
import subprocess
import sys

PROJECT_DIR = r"C:\Users\Shankar R\Downloads\Project\Web Scraper"
PYTHON_EXE  = r"C:\Users\Shankar R\AppData\Local\Programs\Python\Python311\python.exe"
MAIN_SCRIPT = os.path.join(PROJECT_DIR, "app", "main.py")
ICON_FILE   = os.path.join(PROJECT_DIR, "app", "assets", "icon.ico")

def create_shortcut_vbs():
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    shortcut_path = os.path.join(desktop, "EdTech Author.lnk")

    vbs = f'''
Set oWS = WScript.CreateObject("WScript.Shell")
sLinkFile = "{shortcut_path}"
Set oLink = oWS.CreateShortcut(sLinkFile)
oLink.TargetPath = "{PYTHON_EXE}"
oLink.Arguments = """{MAIN_SCRIPT}"""
oLink.WorkingDirectory = "{PROJECT_DIR}"
oLink.IconLocation = "{ICON_FILE}"
oLink.Description = "EdTech Author - Course & Book Writing Platform"
oLink.WindowStyle = 1
oLink.Save
WScript.Echo "Shortcut created: " & sLinkFile
'''
    vbs_path = os.path.join(PROJECT_DIR, "_temp_shortcut.vbs")
    with open(vbs_path, "w") as f:
        f.write(vbs)

    result = subprocess.run(
        ["cscript", "//Nologo", vbs_path],
        capture_output=True, text=True
    )
    os.remove(vbs_path)

    if result.returncode == 0:
        print(result.stdout.strip() or f"Shortcut created at: {shortcut_path}")
    else:
        print(f"Error: {result.stderr}")
        sys.exit(1)

if __name__ == "__main__":
    create_shortcut_vbs()
