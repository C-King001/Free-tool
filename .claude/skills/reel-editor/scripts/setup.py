#!/usr/bin/env python3
"""One-time setup. Makes a private Python in ~/.reel-editor (nothing else on the computer changes).
   python3 setup.py      -> last line is PYTHON=<path>; run reel.py with that Python."""
import os, subprocess, sys, venv
if sys.version_info < (3, 9): sys.exit('Python 3.9 or newer is needed: python.org/downloads')
home = os.path.join(os.path.expanduser('~'), '.reel-editor'); env = os.path.join(home, 'venv')
py = os.path.join(env, 'Scripts', 'python.exe') if os.name == 'nt' else os.path.join(env, 'bin', 'python')
if not os.path.exists(py):
    print('Making the private Python folder...', flush=True); venv.create(env, with_pip=True)
print('Installing the editing tools (once; 5 to 15 minutes depending on your internet)...', flush=True)
r = subprocess.run([py, '-m', 'pip', 'install', '--disable-pip-version-check',
                    'numpy', 'opencv-python-headless', 'pillow', 'faster-whisper', 'onnxruntime', 'imageio-ffmpeg', 'yt-dlp[default]'])
if r.returncode: sys.exit('Install failed. Check the internet connection and run this again.')
t = subprocess.run([py, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reel.py'), 'check'])
if t.returncode: sys.exit(t.returncode)
print('PYTHON=' + py)
