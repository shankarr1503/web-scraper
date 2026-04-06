import subprocess, sys, os
subprocess.Popen(
    [sys.executable, r"C:\Users\Shankar R\Downloads\Project\Web Scraper\app\main.py"],
    cwd=r"C:\Users\Shankar R\Downloads\Project\Web Scraper",
    creationflags=0x00000008,  # DETACHED_PROCESS
)
