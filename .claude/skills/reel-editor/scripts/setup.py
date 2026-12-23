#!/usr/bin/env python3
"""One-time setup.
   python3 setup.py          a computer: makes a private Python in ~/.reel-editor, nothing else changes
   python3 setup.py --here   a chat app's sandbox: uses the Python that is there and adds only what is missing
   The last line is PYTHON=<path>: run reel.py with that Python."""
import importlib.util, os, shutil, subprocess, sys
if sys.version_info < (3, 9): sys.exit('Python 3.9 or newer is needed: python.org/downloads')
REEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reel.py'); here = '--here' in sys.argv
def pip(py, *what): return subprocess.run([py, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', *(['--retries', '0', '--timeout', '8'] if here else []), *what], stderr=subprocess.DEVNULL if here else None).returncode == 0
if here:
    py = sys.executable; need = [('numpy', 'numpy'), ('cv2', 'opencv-python-headless'), ('PIL', 'pillow')] + ([] if shutil.which('ffmpeg') else [('imageio_ffmpeg', 'imageio-ffmpeg')])
    sys.path.insert(0, os.path.dirname(REEL)); extra = [('yt_dlp', 'yt-dlp')]             # speech to text is in the skill: assets/ears
    try: import ears; own = ears.ready()
    except ImportError: own = os.path.isdir(os.path.join(os.path.dirname(REEL), '..', 'assets', 'ears'))
    if not own: extra = [('faster_whisper', 'faster-whisper'), ('pocketsphinx', 'pocketsphinx')] + extra
    for mod, name in need + extra:
        if importlib.util.find_spec(mod): continue
        print(f'Adding {name}...', flush=True)
        if not (pip(py, name) or pip(py, '--break-system-packages', name)):
            if (mod, name) in need: sys.exit(f'{name} could not be installed here, and the editor needs it.')
            print(f'  {name} is not available here. The editor works without it.', flush=True)
else:
    import venv
    env = os.path.join(os.path.expanduser('~'), '.reel-editor', 'venv'); py = os.path.join(env, 'Scripts', 'python.exe') if os.name == 'nt' else os.path.join(env, 'bin', 'python')
    if not os.path.exists(py): print('Making the private Python folder...', flush=True); venv.create(env, with_pip=True)
    print('Installing the editing tools (once; 5 to 15 minutes depending on your internet)...', flush=True)
    if not pip(py, 'numpy', 'opencv-python-headless', 'pillow', 'faster-whisper', 'onnxruntime', 'imageio-ffmpeg', 'yt-dlp[default]'): sys.exit('Install failed. Check the internet connection and run this again.')
t = subprocess.run([py, REEL, 'check'])
if t.returncode: sys.exit(t.returncode)
print('PYTHON=' + py)
