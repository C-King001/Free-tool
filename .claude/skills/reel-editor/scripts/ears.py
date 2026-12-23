"""Speech to text with no internet and nothing to install: whisper.cpp and a small English model travel in assets/ears.
Linux on a normal processor, which is what chat apps run on. Used when faster-whisper or its model can't be had."""
import glob, hashlib, json, lzma, os, platform, re, subprocess, sys, tempfile, wave
import numpy as np
HOME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'ears')
def ready(): return sys.platform.startswith('linux') and platform.machine().lower() in ('x86_64', 'amd64') and os.path.exists(os.path.join(HOME, 'whisper-linux-x64.xz')) and len(glob.glob(os.path.join(HOME, 'model.xz.*'))) == 2
def unpack():
    """once, into the first folder where programs are allowed to run"""
    for base in (os.path.join(os.path.expanduser('~'), '.reel-editor'), os.path.join(tempfile.gettempdir(), 'reel-editor'), os.path.join(os.getcwd(), '.reel-editor')):
        d = os.path.join(base, 'ears'); exe, model = os.path.join(d, 'whisper'), os.path.join(d, 'base.en.bin')
        try:
            os.makedirs(d, exist_ok=True)
            for out, parts in ((exe, [os.path.join(HOME, 'whisper-linux-x64.xz')]), (model, sorted(glob.glob(os.path.join(HOME, 'model.xz.*'))))):
                if os.path.exists(out): continue
                z = lzma.LZMADecompressor(); tmp = f'{out}.{os.getpid()}'
                with open(tmp, 'wb') as f:
                    for p in parts:
                        with open(p, 'rb') as g:
                            while b := g.read(1 << 20): f.write(z.decompress(b))
                if not z.eof: raise OSError('the speech model in this copy of the skill is damaged')
                os.chmod(tmp, 0o755); os.replace(tmp, out)
            if subprocess.run([exe, '-h'], capture_output=True, timeout=20).returncode == 0: return exe, model, d
        except (OSError, lzma.LZMAError, subprocess.SubprocessError): continue
    return None
def pieces(a, sr=16000):
    """up to 95 s each (short pieces make it guess more), cut at the quietest moment, so an interrupted run carries on where it was"""
    n = sr // 50; r = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)); r = np.convolve(r, np.ones(15) / 15, 'same'); out = []; s = 0
    while len(r) - s > 95 * 50: c = s + 60 * 50 + int(np.argmin(r[s + 60 * 50:s + 90 * 50])); out.append((s * n, c * n)); s = c
    return out + [(s * n, len(a))]
def listen(a):
    """16 kHz sound -> words with times, or None when it can't run here"""
    u = ready() and unpack()
    if not u: return None
    exe, model, d = u; W = []; P = pieces(a)
    for i, (s, e) in enumerate(P):
        pcm = (np.clip(a[s:e], -1, 1) * 32767).astype(np.int16); k = os.path.join(d, hashlib.sha1(pcm.tobytes()).hexdigest()[:16])
        if not os.path.exists(k + '.json'):
            t = f'{k}.{os.getpid()}'
            with wave.open(t + '.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(pcm.tobytes())
            q = subprocess.run([exe, '-m', model, '-f', t + '.wav', '-t', str(min(8, os.cpu_count() or 2)), '-l', 'en', '-ojf', '-of', t, '-dtw', 'base.en', '-sns', '-np'], capture_output=True); os.remove(t + '.wav')
            if q.returncode or not os.path.exists(t + '.json'): return None
            os.replace(t + '.json', k + '.json')
        if len(P) > 1: print(f'  listened to {e / 16000:.0f} of {len(a) / 16000:.0f} s', flush=True)
        now = []; pv = 0
        for x in (t for g in json.load(open(k + '.json', encoding='utf8', errors='replace'))['transcription'] for t in g['tokens'] if not t['text'].startswith('[_')):
            v = x['t_dtw'] / 100 if x.get('t_dtw', -1) >= 0 else pv; txt = x['text']
            if txt.startswith(' ') or not now: now.append([txt.strip(), pv, v])
            else:
                now[-1][0] += txt
                if re.search(r'\w', txt): now[-1][2] = v
            pv = max(pv, v)
        W += [[w, x + s / 16000 + .07, y + s / 16000 + .07] for w, x, y in now if re.search(r'\w', w) and w[0] not in '[(*']
    return tidy(a, W)
def tidy(a, W):
    """the times say when a word ends; it starts at the first real sound after the word before it, so a cut never clips speech"""
    n = 160; r = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)); r = np.convolve(r, np.ones(3) / 3, 'same'); hi, lo = np.percentile(r, 90), np.percentile(r, 5); loud = r > max(hi * .22, lo * 1.8); out = []
    for w, x, y in W:
        p = out[-1]['b'] if out else 0; x = max(p, min(x, y - .06)); y = max(y, x + .06); i, j = int((p if x - p < .6 else x) * 100), min(len(r), int(y * 100)); runs = []; k = i
        while k < j:                                               # stretches of sound, small dips allowed
            if loud[k]:
                e = k
                while e < j and loud[e:e + 9].any(): e += 1
                runs.append((k, e)); k = e
            k += 1
        real = [q for q in runs if q[1] - q[0] >= 8] or runs[-1:]
        if real: x = max(p, real[0][0] / 100 - .05)
        out.append(dict(a=round(float(min(x, y - .05)), 3), b=round(float(y), 3), w=w))
    for u, v in zip(out, out[1:]):                                 # the tail of a word, up to where its sound stops
        k = int(u['b'] * 100); e = min(int(v['a'] * 100), k + 25, len(r))
        while k < e and loud[k]: k += 1
        u['b'] = round(max(u['b'], min(k / 100, v['a'])), 3)
    return out
