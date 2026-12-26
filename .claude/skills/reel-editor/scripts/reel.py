#!/usr/bin/env python3
"""reel.py: the engine every style runs on. Each style is a folder in styles/ (style.json = numbers, style.md = taste).

  check                                         is everything installed?
  styles                                        list the styles
  words <video|audio> --out words.json          write down what is said, with a time for every word
        (no speech model? words captions.srt, or words <video> --script "text")
  draft <words.json> --voice <file> --style "big idea" --out plan.json     cut the pauses, start a plan
  script <plan.json>                            the edited script, with its times on the final timeline
  library <folder>                              every b-roll clip and photo as stills, to write down what each one shows
  match <plan.json>                             each clip beside the words said over it: does it belong?
  try <plan.json>                               a few seconds of the edit in every style, to pick from
  usual [style]                                 remember (or show) the style this person picked
  colour <plan.json> --auto [--like film.jpg]   correct the picture, then match the style's look (or any picture's)
  preview <plan.json> --at 1,3.5,8 | --every 1  contact sheet of the edit (look before rendering)
  render <plan.json> --out final.mp4 [--draft] [--seconds 40]    the finished reel (--seconds: stop in time, run again to carry on)
  study <video|link> --out folder [--from 0 --to 60]    take a reference video apart, or look closely at one moment
  learn <video|link> [more] --name my-style     study videos and start a personal style from them
  font "Montserrat" --weight 800 --style my-style       get a free Google font for a style
  share <style> --out style.zip | add style.zip         hand a personal style to someone else, or install theirs
Personal styles live in ~/.reel-editor/styles, so updating the skill never deletes them.
"""
import argparse, glob, hashlib, json, math, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request, wave, zipfile
os.environ.setdefault('OPENCV_LOG_LEVEL', 'ERROR')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
BUILTIN = os.path.join(ROOT, 'styles'); MINE = os.path.join(os.path.expanduser('~'), '.reel-editor', 'styles'); FONTS = [os.path.join(ROOT, 'assets', 'fonts')]
def die(m): sys.exit('STOP: ' + m)
try:
    import cv2, numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
except ImportError as e: die(f'{e.name} is not installed. Run setup.py first, then use the Python it prints.')
sys.path.insert(0, HERE); import sfx as SFX, looks as LOOKS, colour as COLOUR, choose as CHOOSE, ears as EARS, skin as SKIN
SR = 48000

def ffmpeg():
    if shutil.which('ffmpeg'): return 'ffmpeg'
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception: die('ffmpeg is missing. Run setup.py.')
FF = ffmpeg()
def run(a, **k):
    r = subprocess.run([FF, '-hide_banner', '-nostdin', '-y', *map(str, a)], capture_output=True, **k)
    if r.returncode: die('ffmpeg: ' + r.stderr.decode(errors='replace')[-700:])
    return r
def load(p):
    try: return json.load(open(p, encoding='utf8'))
    except FileNotFoundError: die(f'cannot find {p}')
    except json.JSONDecodeError as e: die(f'{p} has a typo at line {e.lineno}: {e.msg}')
def audio(path, sr=SR, ch=1):
    r = run(['-v', 'error', '-i', path, '-vn', '-ac', ch, '-ar', sr, '-f', 'f32le', '-'])
    return np.frombuffer(r.stdout, np.float32).copy()
def meta(path):
    c = cv2.VideoCapture(path)
    if not c.isOpened(): die(f'cannot open {path}')
    fps = c.get(cv2.CAP_PROP_FPS) or 30; n = c.get(cv2.CAP_PROP_FRAME_COUNT); w, h = c.get(3), c.get(4); c.release()
    return dict(fps=fps, dur=n / fps, w=int(w), h=int(h))
def probe(path):
    """what the file says about itself: HDR or not, bitrate"""
    e = subprocess.run([FF, '-hide_banner', '-nostdin', '-i', path], capture_output=True).stderr.decode(errors='replace'); v = next((l for l in e.splitlines() if 'Video:' in l), '')
    kb = re.search(r'(\d+) kb/s', v) or re.search(r'bitrate: (\d+) kb/s', e)
    return dict(hdr='hlg' if 'arib-std-b67' in v else 'pq' if 'smpte2084' in v else None, mbps=int(kb.group(1)) / 1000 if kb else None)
def warn_quality(path):
    m, q = meta(path), probe(path); lo = min(m['w'], m['h']); per = (q['mbps'] or 99) * 1e6 / max(1, m['w'] * m['h'] * min(m['fps'], 30))
    print(f"{os.path.basename(path)}: {m['w']}x{m['h']}, {m['fps']:.2f} fps" + (f", {q['mbps']:.1f} Mbps" if q['mbps'] else '') + (', HDR (converted for you)' if q['hdr'] else ''))
    if lo < 1040 or per < .08: print('QUALITY: ' + ('smaller than 1080p. ' if lo < 1040 else '') + ('heavily compressed. ' if per < .08 else '') + 'This is often a copy an app squeezed. Ask for the original through Google Drive before editing; lost detail cannot be put back.')
def hdr_cube(kind, path, n=33):
    """HDR phone colour -> normal colour, as a lookup table: linear light, roll off the brightest part, bt2020 to bt709"""
    x = np.linspace(0, 1, n); B, G, R = np.meshgrid(x, x, x, indexing='ij'); v = np.stack([R, G, B], -1).reshape(-1, 3)
    if kind == 'hlg':
        a, b, c = .17883277, .28466892, .55991073; l = np.where(v <= .5, v * v / 3, (np.exp((v - c) / a) + b) / 12); y = l @ [.2627, .678, .0593]; l = l * np.maximum(y, 1e-6)[:, None] ** .2 * 1000 / 203
    else:
        q = v ** (1 / 78.84375); l = (np.maximum(q - .8359375, 0) / (18.8515625 - 18.6875 * q)) ** (1 / .1593017578125) * 10000 / 203
    P, ex = 1000 / 203, 1.6; h = lambda q: (q * (.15 * q + .05) + .004) / (q * (.15 * q + .5) + .06) - .02 / .3; f = lambda q: h(np.minimum(q, P) * ex) / h(P * ex)      # film curve: bright windows keep detail, skin keeps its depth
    m = l.max(1, keepdims=True); l = .7 * l * f(m) / np.maximum(m, 1e-9) + .3 * f(l)
    l = np.clip(l @ np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]]).T, 0, 1); o = l ** (1 / 2.2)
    with open(path, 'w') as f: f.write(f'LUT_3D_SIZE {n}\n' + '\n'.join('%.6f %.6f %.6f' % tuple(z) for z in o))
PATIENCE = None
def sdr(path):
    """the file itself, or for HDR footage a converted copy kept in the reel-editor cache"""
    k = probe(path)['hdr']
    if not k: return path
    import hashlib; st = os.stat(path); d = os.path.join(os.path.expanduser('~'), '.reel-editor', 'cache'); os.makedirs(d, exist_ok=True)
    out = os.path.join(d, hashlib.sha1(f'{os.path.abspath(path)}{st.st_size}{st.st_mtime_ns}v2'.encode()).hexdigest()[:16] + '.mp4')
    if not os.path.exists(out):
        tmp = os.path.basename(out)[:-4] + '.part.mp4'; part = os.path.join(d, tmp); busy = lambda: os.path.exists(part) and time.time() - os.path.getmtime(part) < 40
        args = ['-i', os.path.abspath(path), '-an', '-vf', f'scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=gbrp10le,lut3d={k}.cube,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-fps_mode', 'passthrough', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10',
                '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
        if not busy(): print(f'{os.path.basename(path)} is HDR: converting its colours once. If this gets stopped, it goes on by itself; run the same command again.', flush=True); hdr_cube(k, os.path.join(d, k + '.cube'))
        if os.name == 'nt': run(args + [tmp], cwd=d); os.replace(part, out)
        else:                                                      # on its own, so a chat app that stops the command doesn't throw the work away
            q = None if busy() else subprocess.Popen(['sh', '-c', 'f="$1"; o="$2"; shift 2; "$@" "$f" && mv "$f" "$o"', 'sh', tmp, out, FF, '-hide_banner', '-loglevel', 'error', '-y', *args], cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); t0 = time.time()
            while not os.path.exists(out):
                time.sleep(.3)
                if q and q.poll() is not None and not os.path.exists(out): die(f'could not convert the colours of {os.path.basename(path)}. Is the disk full?')
                if not q and not busy() and not os.path.exists(out): return sdr(path)
                if PATIENCE and time.time() - t0 > PATIENCE: print('Still converting. Run the same command again.'); sys.exit(0)
    return out
def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def smooth(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3

# ---------- words
def hear(file, model='small', lang='en'):
    a = audio(file, 16000); o = argparse.Namespace(model=model, lang=lang)
    if not len(a) or np.abs(a).max() < 1e-4: return [], lang
    n = 1600; r = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)); a = np.clip(a * min(20, .1 / (np.percentile(r, 90) + 1e-5)), -1, 1)   # quiet phone audio
    m = why = None
    if model != 'built-in':
        try: from faster_whisper import WhisperModel; m = WhisperModel(o.model, compute_type='int8')
        except Exception as e: why = f'the bigger speech model is not available here ({type(e).__name__})'
    if m is None:
        W = EARS.listen(a) if lang in ('en', 'auto') else None
        if W is None: die((why or 'the built-in speech model cannot run here') + ('. The built-in one only knows English. ' if lang not in ('en', 'auto') else '. ') + NO_MODEL)
        print('Used the built-in speech model (English). It is smaller, so read the words against the sense of the video: names, numbers, "can" or "can\'t". Correct them with "fix" in the plan, and ask the person about any you are not sure of.'); long = [f"{w['w']} at {w['a']:.1f}" for w in W if w['b'] - w['a'] > 1.1]
        if long: print('CHECK: ' + ', '.join(long[:6]) + ' lasted long. There may be a stumble or a missed word there.')
        return W, 'en'
    if o.lang == 'auto':                                       # judge the language on the loud part, not on a silent start
        loud = np.repeat(r > np.percentile(r, 90) * .15, n); lang, pr, _ = m.detect_language(a[:len(loud)][loud])
        o.lang = lang; print(f'Language: {lang} ({pr:.0%} sure). Wrong? Name it, e.g. --lang en')
    segs, info = m.transcribe(a, word_timestamps=True, language=o.lang, condition_on_previous_text=False)
    W = [dict(a=round(w.start, 3), b=round(w.end, 3), w=w.word.strip()) for s in segs for w in s.words]
    return W, info.language
NO_MODEL = 'Two other ways: words captions.srt (CapCut, TikTok and YouTube can export one), or words <video> --script "everything that is said, mistakes included" (pip install pocketsphinx makes this exact)'
def spread(text, spans):
    """words over the stretches where someone speaks, longer words get longer"""
    ws = text.split(); n = [len(w) + 2 + (4 if w[-1] in '.?!' else 2 if w[-1] in ',;:' else 0) for w in ws]; T = sum(b - a for a, b in spans); out = []; c = 0
    def at(q):
        for a, b in spans:
            if q <= b - a: return a + q
            q -= b - a
        return spans[-1][1]
    for w, k in zip(ws, n): out.append(dict(a=round(at(c / sum(n) * T + 1e-4), 3), b=round(at((c + k * .85) / sum(n) * T), 3), w=w)); c += k
    return out
def from_captions(path):
    W = []; sec = lambda t: sum(float(v) * 60 ** i for i, v in enumerate(reversed(t.replace(',', '.').split(':'))))
    for b in re.split(r'\n\s*\n', open(path, encoding='utf-8-sig', errors='replace').read().replace('\r', '')):
        m = re.search(r'([\d:.,]+)\s*-->\s*([\d:.,]+)[^\n]*\n(.+)', b, re.S)
        if m and m.group(3).strip(): W += spread(re.sub(r'<[^>]+>', '', m.group(3)), [(sec(m.group(1)), sec(m.group(2)))])
    return W
def from_script(path, text):
    """times for words we already know, found in the sound by PocketSphinx (small, English only), or estimated from the pauses"""
    text = open(text, encoding='utf8').read() if os.path.isfile(text) else text; ws = text.split(); a = audio(path, 16000)
    try: from pocketsphinx import Decoder
    except ImportError: Decoder = None
    if Decoder:
        d = Decoder(lm=None, samprate=16000, loglevel='FATAL', beam=1e-80, pbeam=1e-80, wbeam=1e-60); say = [[v for v in re.findall(r"[a-z']+", w.lower().replace('\u2019', "'")) if d.lookup_word(v) is not None] for w in ws]; pcm = (np.clip(a / max(1e-4, np.abs(a).max()) * .9, -1, 1) * 32767).astype(np.int16)
        try: d.set_align_text(' '.join(v for x in say for v in x)); d.start_utt(); d.process_raw(pcm.tobytes(), full_utt=True); d.end_utt(); S = [(q.start_frame / 100, (q.end_frame + 1) / 100) for q in d.seg() if q.word[0] not in '<[+(']
        except (RuntimeError, TypeError): S = []
        if S and len(S) == sum(map(len, say)):
            out = []; k = 0
            for w, x in zip(ws, say): out.append(dict(a=round(S[k][0], 3), b=round(S[k + len(x) - 1][1], 3), w=w) if x else dict(a=None, b=None, w=w)); k += len(x)
            for n, w in enumerate(out):                        # names and numbers it does not know: share the gap between their neighbours
                if w['a'] is None:
                    e = next((m for m in range(n, len(out)) if out[m]['a'] is not None), None); lo = out[n - 1]['b'] if n else 0; hi = out[e]['a'] if e is not None else len(a) / 16000; g = (hi - lo) / ((e if e is not None else len(out)) - n); w['a'], w['b'] = round(lo, 3), round(lo + max(.05, g), 3)
            long = [w['w'] for w in out if w['b'] - w['a'] > 1.3]
            print('Timed from the script.' + (f' CHECK: {", ".join(long[:5])} last too long, so the script and the voice differ there. It must hold everything that is said, mistakes included.' if long else '')); return out
    print('ROUGH TIMES, up to a second or two off: use a caption file if there is one, and check the preview.'); n = 320; r = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)); r = np.convolve(r, np.ones(5) / 5, 'same'); spans = []
    for i in np.nonzero(r > max(np.percentile(r, 90) * .12, np.percentile(r, 5) * 2.2))[0]:
        t = i * n / 16000
        if spans and t - spans[-1][1] < .22: spans[-1][1] = t + n / 16000
        else: spans.append([t, t + n / 16000])
    return spread(text, [x for x in spans if x[1] - x[0] > .12] or [[0, len(a) / 16000]])
def cmd_words(o):
    if o.file.lower().endswith(('.srt', '.vtt')): W, lang = from_captions(o.file), 'from the caption file'
    elif o.script: W, lang = from_script(o.file, o.script), 'from the script'
    else: W, lang = hear(o.file, o.model, o.lang)
    if not W: die('no speech found in this file.')
    json.dump(W, open(o.out, 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    print(f'{len(W)} words, language {lang} -> {o.out}')
    for i, w in enumerate(W): print(f"[{i}]{w['w']}", end='\n' if w['w'][-1] in '.?!' else ' ')
    print()

# ---------- plan
def style_dirs():
    """personal styles and built-in ones, by name"""
    return {os.path.basename(os.path.dirname(f)): os.path.dirname(f) for base in (BUILTIN, MINE) for f in sorted(glob.glob(os.path.join(base, '*', 'style.json')))}
def find_style(name):
    """'3', 'style 3', 'style-3', 'Big Idea' and 'big-idea' all mean the same one"""
    D = style_dirs(); n = re.sub(r'[^a-z0-9]+', '-', str(name).lower()).strip('-')
    if n in D: return n
    for k, d in D.items():
        st = load(os.path.join(d, 'style.json')); num = str(st.get('number', '')); names = [clean_name(st['name'])] + [clean_name(a) for a in st.get('also', [])]
        if n in names or (num and n in (num, 'style-' + num, 'style' + num)): return k
    return name
def style_of(name):
    D = style_dirs(); name = find_style(name)
    if name not in D: die(f"no style '{name}'. There is: " + ', '.join(D))
    fd = os.path.join(D[name], 'fonts')
    if fd not in FONTS: FONTS.insert(0, fd)
    st = load(os.path.join(D[name], 'style.json'))
    for k, v in load(os.path.join(BUILTIN, 'quiet-tech', 'style.json')).items(): k in ('number', 'also', 'look') or st.setdefault(k, v)   # what a style leaves out
    if st.get('unfinished'): print(f"NOTE: style '{name}' is still a first draft: {st['unfinished']}")
    return st
def cmd_styles(o):
    for s, d in sorted(((load(os.path.join(d, 'style.json')), d) for d in style_dirs().values()), key=lambda v: v[0].get('number', 99)):
        print((f"{s['number']}. {s['name']}" if 'number' in s else os.path.basename(d)) + f" - {s['for']}" + ('' if d.startswith(BUILTIN) else '  [yours]') + ('  [unfinished]' if s.get('unfinished') else '') + ('  <- their usual' if os.path.basename(d) == usual() else ''))
    if not usual(): print('FIRST TIME: nobody has picked a style here yet. Cut their video, then run "try" so they can choose.')
def clean_name(n):
    n = re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-')
    return n or die('give the style a name made of letters or numbers')
def cmd_draft(o):
    W = load(o.words); st = style_of(o.style); gap = st['cut']['max_pause']; pad = st['cut']['pad']; drop = set()
    for r in (o.drop or '').split(','):
        if r: a, _, b = r.partition('-'); drop |= set(range(int(a), int(b or a) + 1))
    if drop and max(drop) >= len(W): die(f'--drop goes past the last word ({len(W) - 1})')
    seg = []; prev = None
    for i, w in enumerate(W):
        if i in drop: prev = None; continue
        lo = max(0, w['a'] - pad, W[i - 1]['b'] if i else 0)
        hi = min(w['b'] + pad, W[i + 1]['a']) if i + 1 < len(W) else w['b'] + pad * 2
        if prev is not None and w['a'] - prev <= gap: seg[-1][1] = round(hi, 3)
        else: seg.append([round(lo, 3), round(hi, 3)])
        prev = w['b']
    base = os.path.dirname(os.path.abspath(o.out)); rel = lambda p: os.path.relpath(os.path.abspath(p), base).replace('\\', '/')
    isvid = not o.voice.lower().endswith(('.wav', '.mp3', '.m4a', '.aac', '.ogg', '.flac'))
    if isvid: warn_quality(o.voice); sf = meta(o.voice)['fps']; fps = min((24, 25, 30), key=lambda v: abs(v - (sf / 2 if sf > 45 else sf)))
    plan = dict(style=find_style(o.style), voice=rel(o.voice), words=rel(o.words), fps=fps if isvid else st['fps'], segments=seg, v=2, fix={}, keep_case=[], captions=True, colour={}, measured={},
                shots=[dict(at=0, src='voice' if isvid else 'PUT-A-CLIP-HERE.mp4')], titles=[], flashes=[], popups=[], sfx=[], music=None)
    if os.path.exists(o.out) and not o.force: die(f'{o.out} exists. Use --force to start it over.')
    json.dump(plan, open(o.out, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print(f'{o.out}: {len(seg)} pieces, {sum(b - a for a, b in seg):.1f} s (the recording is {W[-1]["b"]:.1f} s)'); cmd_script(argparse.Namespace(plan=o.out))

class Plan:
    def __init__(s, path, check=True):
        s.p = load(path); s.dir = os.path.dirname(os.path.abspath(path)); s.st = style_of(s.p['style'])
        for k, v in (s.p.get('override') or {}).items():
            if isinstance(v, dict) and isinstance(s.st.get(k), dict): s.st[k].update(v)
            else: s.st[k] = v
        s.W, s.H = s.p.get('size', [1080, 1920]); s.fps = s.p.get('fps', s.st['fps']); s.u = s.W / 1080
        s.seg = s.p.get('segments') or [[0, s.p['length'] if 'length' in s.p else die('a video without a voice needs "length" in seconds')]]; s.off = []; t = 0
        for a, b in s.seg:
            if b <= a: die(f'segment [{a}, {b}] is empty')
            s.off.append(t); t += b - a
        s.voice_len = t; s.dur = t + s.p.get('tail', 0)
        s.words = []
        for w in load(s.f(s.p['words'])) if s.p.get('words') else []:
            for (a, b), o in zip(s.seg, s.off):
                m = (w['a'] + w['b']) / 2
                if a <= m < b: s.words.append(dict(a=max(0, w['a'] - a) + o, b=min(w['b'], b) - a + o, w=w['w'])); break
        s.words.sort(key=lambda w: w['a']); s.words0 = list(s.words)
        s.shots = sorted(s.p['shots'], key=lambda x: x['at'])
        if not s.shots or s.shots[0]['at'] > .001: die('the first shot must start at 0')
        for i, x in enumerate(s.shots):
            x['end'] = s.shots[i + 1]['at'] if i + 1 < len(s.shots) else s.dur
            for m in s.p.get('marks', []):
                if x['at'] - .01 <= m['at'] < x['end']: m.setdefault('to', x['end'])
            for y in [x] + x.get('layers', []):
                if check and y.get('src') == 'voice' and not s.p.get('voice'): die(f"shot at {x['at']}: this video has no voice recording, so src cannot be 'voice'")
                if check and 'src' in y and y['src'] != 'voice' and not os.path.exists(s.f(y['src'])): die(f"shot at {x['at']}: cannot find {y['src']}")
        s.em = {re.sub(r"[^\w$£€%]+", '', k).lower() for k in s.p.get('emphasis', [])}; s.keeps = set(s.p.get('keep_case', [])) | {'I', "I'm", "I've", "I'll", "I'd"}
        s.moments, used = LOOKS.build(s); s.words = [w for w in s.words if id(w) not in used] if used else s.words; s.caps = [] if s.st.get('moment', {}).get('every') else s.captions()
    def spell(s, w):
        """a word as a moment shows it: brand fixes, capitals, punctuation"""
        c = s.st['moment']; bare = re.sub(r'^[^\w$£€%]+|[^\w%]+$', '', w['w']); t = {k.lower(): v for k, v in s.p.get('fix', {}).items()}.get(bare.lower(), bare)
        if not t: return ''
        keep = {k.lower(): k for k in s.keeps}; t = keep.get(t.lower(), t.lower() if c.get('case') == 'lower' and t == bare else t); return t + (w['w'][-1] if c.get('punctuation') and w['w'][-1] in '.,?!' else '')
    def f(s, p): return p if os.path.isabs(p) else os.path.join(s.dir, p)
    def src_time(s, t):
        i = max(k for k, o in enumerate(s.off) if o <= t + 1e-6); return min(s.seg[i][0] + t - s.off[i], s.seg[i][1] + 5)
    def shot(s, t): return [x for x in s.shots if x['at'] <= t + 1e-6][-1]
    def captions(s):
        if not s.p.get('captions', True): return []
        c = s.st['caption']; fix = {k.lower(): v for k, v in s.p.get('fix', {}).items()}
        keep = {k.lower(): k for k in s.p.get('keep_case', []) + ['I', "I'm", "I've", "I'll", "I'd"]}
        keep.update({v.lower(): v for v in fix.values()})
        case = c.get('case') or ('lower' if c.get('lowercase') else 'keep'); em = {k.lower() for k in s.p.get('emphasis', [])}
        cuts = [x['at'] for x in s.shots]; out = []; cur = []
        def flush():
            if cur: out.append(dict(a=cur[0]['a'], b=cur[-1]['b'], text=' '.join(x['t'] for x in cur), ws=[(x['a'], x['t'], x['em']) for x in cur])); cur.clear()
        for w in s.words:
            bare = re.sub(r'^[^\w$£€%]+|[^\w%]+$', '', w['w']); end = bool(re.search(r'[.,?!;:]$', w['w'])); low = bare.lower()
            t = fix.get(low, bare)
            if t == '' : continue
            t = t.upper() if case == 'upper' else keep.get(t.lower(), t.lower() if case == 'lower' else t)
            if c.get('punctuation') and end: t += w['w'][-1]
            if cur and (len(cur) >= c['max_words'] or len(' '.join(x['t'] for x in cur)) + 1 + len(t) > c['max_chars'] or w['a'] - cur[-1]['b'] > .4
                        or any(cur[0]['a'] + .12 < k <= w['a'] + .05 for k in cuts)): flush()
            cur.append(dict(w, t=t, em=low in em))
            if end: flush()
        flush()
        for a, b in zip(out, out[1:]) if c['max_words'] >= 6 else []:   # a subtitle never leaves one word on its own
            if len(b['ws']) == 1 and len(a['ws']) > 3 and b['a'] - a['b'] < .4 and not re.search(r'[.?!]$', a['text']) and not any(a['a'] < k <= b['a'] + .05 for k in cuts):
                w = a['ws'].pop(); b['ws'].insert(0, w); a['text'] = ' '.join(x[1] for x in a['ws']); b['text'] = ' '.join(x[1] for x in b['ws']); a['b'] = b['a'] = w[0]
        for i, x in enumerate(out):                       # hold each one until the next, so the screen never blinks
            n = out[i + 1]['a'] if i + 1 < len(out) else s.dur; end = n if n - x['b'] < c['hold'] else x['b'] + .15
            x['b'] = min([end] + [k for k in cuts if x['b'] - .1 <= k and k > x['a'] + .2])   # never hangs over into the next shot
        return out

def cmd_script(o):
    p = Plan(o.plan, check=False); print(f'Edited length {p.dur:.1f} s. Times below are on the FINAL timeline (use them for shots, titles, sfx).'); line = []
    for w in p.words:
        line.append(w)
        if w['w'][-1] in '.?!' or w is p.words[-1]: print(f"{line[0]['a']:6.2f}  " + ' '.join(f"{x['w']}" + (f"@{x['a']:.2f}" if i % 3 == 0 else '') for i, x in enumerate(line))); line = []

# ---------- drawing
_fonts = {}
def font(w, size):
    k = (w, round(size))
    if k not in _fonts:
        for f in [w] + [os.path.join(d, w + e) for d in FONTS for e in ('.ttf', '.otf')]:
            if os.path.isfile(f): _fonts[k] = ImageFont.truetype(f, k[1]); break
        else: die(f'no font {w}. Get it with: reel.py font "Family Name" --weight 700 --style <style>')
    return _fonts[k]
def text_width(t, f, tr, space=0): return sum(f.getlength(c) for c in t) + tr * f.size * (len(t) - 1) + space * f.size * t.count(' ')
def draw_text(d, x, y, t, f, tr, fill, space=0, alpha=None):
    """letter by letter with tracking, keeping the font's own kerning; x is the left edge, y the baseline"""
    for i, c in enumerate(t):
        a = 1 if alpha is None else alpha[i]
        if a > 0: d.text((x, y), c, font=f, fill=fill[:3] + (int(fill[3] * a),), anchor='ls')
        x += (f.getlength(t[i:i + 2]) - f.getlength(t[i + 1]) if i + 1 < len(t) else 0) + tr * f.size + (space * f.size if c == ' ' else 0)
def rich_text(rows, W, H, cx, cy, u, c):
    """caption looks beyond plain words. rows: [[(word, colour, box colour or None)]]; c: font size tracking leading stroke shadow box"""
    tr = c.get('tracking', 0); pad = c.get('box', {}).get('pad', .22) if c.get('box') else c.get('word_pad', .16); mk = lambda: Image.new('RGBA', (W, H), (0, 0, 0, 0))
    def wide(r, f): return sum(text_width(w, f, tr) for w, _, _ in r) + (len(r) - 1) * f.size * c.get('space', .26)
    f = font(c['font'], c['size'] * u); f = font(c['font'], f.size * min(1, .9 * W / max(wide(r, f) for r in rows))); z = f.size; lead = z * c.get('leading', 1.1)
    cap = -f.getbbox('H', anchor='ls')[1]; y = cy * H + cap / 2 - lead * (len(rows) - 1) / 2; back, ink, edge = mk(), mk(), mk(); db_, di, de = map(ImageDraw.Draw, (back, ink, edge)); st = c.get('stroke')
    for r in rows:
        w = wide(r, f); x = cx * W - w / 2; b = c.get('box'); p = pad * z
        if b: db_.rounded_rectangle([x - p, y - cap - p, x + w + p, y + p], b.get('radius', .2) * z, fill=rgb(b['color']) + (int(255 * b.get('opacity', 1)),))
        for t, col, bx in r:
            tw = text_width(t, f, tr)
            if bx: q = c.get('word_pad', .16) * z; db_.rounded_rectangle([x - q, y - cap - q, x + tw + q, y + q], .18 * z, fill=rgb(bx) + (255,))
            xx = x
            for i, ch in enumerate(t):
                if st: de.text((xx, y), ch, font=f, fill=rgb(st['color']) + (255,), anchor='ls', stroke_width=max(1, round(st['w'] * z)), stroke_fill=rgb(st['color']) + (255,))
                di.text((xx, y), ch, font=f, fill=rgb(col) + (255,), anchor='ls')
                xx += (f.getlength(t[i:i + 2]) - f.getlength(t[i + 1]) if i + 1 < len(t) else 0) + tr * z
            x += tw + z * c.get('space', .26)
        y += lead
    words = Image.alpha_composite(edge, ink); sh = c.get('shadow')
    if sh:
        g = Image.new('RGBA', (W, H), rgb(sh.get('color', '#000000')) + (0,)); al = Image.new('L', (W, H), 0); al.paste(words.getchannel('A'), (0, round(sh.get('y', .04) * z)))
        g.putalpha(al.filter(ImageFilter.GaussianBlur(max(.1, sh.get('blur', .12) * z))).point(lambda v: int(min(255, v * sh.get('opacity', .6) * 1.4)))); words = Image.alpha_composite(g, words)
    return np.asarray(Image.alpha_composite(back, words))
def arrive(im, how, q, W, H, cx, cy, where):
    """entrances shared by captions, titles and layers -> (picture, opacity)"""
    if how == 'cut': return im, 1
    if how == 'fade': return im, min(1, q / .2 + .2)
    if how == 'blur':
        k = ease(q / .28); b = int(24 * (1 - k)) | 1; return (im if b < 3 else cv2.cvtColor(cv2.blur(cv2.cvtColor(im, cv2.COLOR_RGBA2mRGBA), (b, b)), cv2.COLOR_mRGBA2RGBA)), min(1, .15 + k)
    if how == 'pop': k = min(1, q / .2); z = .7 + .38 * ease(k / .6) if k < .6 else 1.08 - .08 * (k - .6) / .4; op = min(1, .5 + q / .08); dy = 0
    elif how == 'up': z = 1; k = ease(q / .25); op = min(1, .2 + q / .15); dy = (1 - k) * .03 * H
    else: die(f'{where}: it can arrive with cut, fade, pop, up, or blur')
    if z == 1 and not dy: return im, op
    M = np.float32([[z, 0, cx * W * (1 - z)], [0, z, cy * H * (1 - z) + dy]]); pm = im.astype(np.float32); pm[..., :3] *= pm[..., 3:] / 255; pm = cv2.warpAffine(pm, M, (W, H))
    a = np.maximum(pm[..., 3:], 1e-3); pm[..., :3] = np.clip(pm[..., :3] * 255 / a, 0, 255); return pm.astype(np.uint8), op
def text_block(lines, W, H, cx, cy, u, align='center', glow=0, max_w=.86, alpha=None, cursor=None):
    """lines: [{text, font, size, color, tracking, leading, gap}] -> RGBA picture the size of the frame"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rows = []; y = 0
    scale = min(1, *(max_w * W / max(1, text_width(l['text'], font(l['font'], l['size'] * u), l['tracking'], l.get('space', 0))) for l in lines))
    for i, l in enumerate(lines):
        f = font(l['font'], l['size'] * u * scale); y += f.size * l.get('leading', 1) + (l.get('gap', 0) * u if i else 0); rows.append((l, f, y))
    top = rows[0][1].size * .28; off = cy * H - (y + top) / 2
    for l, f, by in rows:                                 # a coloured strip behind a line
        if l.get('box'):
            b = l['box']; w = text_width(l['text'], f, l['tracking'], l.get('space', 0)); x = l.get('x', cx) * W - (w / 2 if align == 'center' else 0); q = b.get('pad', .2) * f.size
            d.rectangle([x - q, by + off - f.size * b.get('up', .86), x + w + q, by + off + f.size * b.get('down', .32)], fill=rgb(b['color']) + (255,))
    for n, (l, f, by) in enumerate(rows):
        al = alpha[n] if alpha else None
        w = text_width(l['text'], f, l['tracking'], l.get('space', 0)); x = l.get('x', cx) * W - (w / 2 if align == 'center' else 0)
        if l.get('stroke') and (al is None or min(al) >= 1):
            xx = x; k = l['stroke']
            for i, ch in enumerate(l['text']): d.text((xx, by + off), ch, font=f, fill=k['color'], anchor='ls', stroke_width=max(1, round(k['w'] * f.size)), stroke_fill=k['color']); xx += (f.getlength(l['text'][i:i + 2]) - f.getlength(l['text'][i + 1]) if i + 1 < len(l['text']) else 0) + l['tracking'] * f.size
        draw_text(d, x, by + off, l['text'], f, l['tracking'], rgb(l['color']) + (255,), l.get('space', 0), al)
        if cursor and cursor[0] == n:
            xx = x + text_width(l['text'][:cursor[1]], f, l['tracking'], l.get('space', 0)) + .06 * f.size; d.rectangle([xx, by + off - f.size * .8, xx + max(2, .035 * f.size), by + off + f.size * .2], fill=rgb(l['color']) + (255,))
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(glow * u)); g.putalpha(g.getchannel('A').point(lambda v: int(v * .7))); im = Image.alpha_composite(g, im)
    return np.asarray(im)
def over(fr, im, op=1.0, mask=None):
    ys, xs = np.nonzero(im[..., 3].any(1))[0], np.nonzero(im[..., 3].any(0))[0]
    if not len(ys): return fr
    s = (slice(ys[0], ys[-1] + 1), slice(xs[0], xs[-1] + 1)); a = im[s][..., 3:].astype(np.float32) / 255 * op
    if mask is not None: a = a * (1 - mask[s][..., None])
    fr[s] = (fr[s] * (1 - a) + im[s][..., :3] * a + .5).astype(np.uint8); return fr

_net = None
def subject(fr):
    """0..1 mask of the main person or object"""
    global _net
    if _net is None:
        f = os.path.join(ROOT, 'assets', 'models', 'u2netp.onnx')
        try:
            import onnxruntime as ort; ort.set_default_logger_severity(3); so = ort.SessionOptions(); so.intra_op_num_threads = int(os.environ.get('REEL_THREADS', 0)); n = ort.InferenceSession(f, so, providers=['CPUExecutionProvider']); _net = lambda x: n.run(None, {n.get_inputs()[0].name: x})[0][0, 0]
        except ImportError:                                    # OpenCV can run it too, same result
            n = cv2.dnn.readNetFromONNX(f); _net = lambda x: (n.setInput(x), n.forward())[1][0, 0]
    x = cv2.resize(fr, (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32); x /= max(x.max(), 1)
    x = ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    m = _net(x); m = (m - m.min()) / (m.max() - m.min() + 1e-6)
    m = cv2.resize(m, (fr.shape[1], fr.shape[0]), interpolation=cv2.INTER_CUBIC); return np.clip((m - .35) / .3, 0, 1).astype(np.float32)

_face = None
def face(fr):
    """the biggest face as (left, top, right, bottom), 0 to 1, or None"""
    global _face
    h, w = fr.shape[:2]; z = (180, max(32, round(180 * h / w)))
    if not hasattr(cv2, 'FaceDetectorYN'): return None
    if _face is None: _face = cv2.FaceDetectorYN.create(os.path.join(ROOT, 'assets', 'models', 'yunet.onnx'), '', z, .7)
    _face.setInputSize(z); r = _face.detect(cv2.cvtColor(cv2.resize(fr, z, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR))[1]
    if r is None: return None
    x, y, w, h = max(r, key=lambda q: q[2] * q[3])[:4]; return x / z[0], y / z[1], (x + w) / z[0], (y + h) / z[1]
def clear_of_face(f, y, half, tuck=False):
    """where words of this height can go without covering a face. tuck: they stand behind the head, just over the hairline"""
    if f is None: return y
    if tuck: return max(half + .04, f[1] - .035 - half)
    if y + half < f[1] - .05 or y - half > f[3] + .005: return y
    up, down = f[1] - .07 - half, f[3] + .03 + half
    if y < (f[1] + f[3]) / 2 and up - half > .05: return up
    return down if down + half < .9 else up if up - half > .04 else y
def grade_lut(g, k):
    if not g or not k: return None
    x = np.linspace(0, 1, 256); lut = np.zeros((256, 1, 3), np.uint8)
    for i, c in enumerate('rgb'):
        lo, hi, gm = g[c]; y = lo + (hi - lo) * x ** gm; lut[:, 0, i] = np.clip((x * (1 - k) + y * k) * 255 + .5, 0, 255)
    return lut
def apply_grade(fr, lut, sat):
    fr = cv2.LUT(fr, lut)
    if sat != 1:
        g = cv2.cvtColor(cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); fr = cv2.addWeighted(fr, sat, g, 1 - sat, 0)
    return fr

def colour_lut(c):
    """correction first: exposure (stops), warmth, tint, blacks, shadows, contrast. All 0 = untouched. Returns a table and a saturation"""
    bad = set(c) - {'exposure', 'warmth', 'tint', 'blacks', 'whites', 'shadows', 'contrast', 'sat', 'haze', 'face'}
    if bad: die(f"colour: no setting {', '.join(bad)} (exposure, warmth, tint, blacks, whites, shadows, contrast, sat, haze, face)")
    for k in ('haze', 'face'):
        if not 0 <= c.get(k, 0) <= 1: die(f'colour: {k} goes from 0 to 1')
    x = np.linspace(0, 1, 256); w, t = c.get('warmth', 0), c.get('tint', 0); g = np.array([1 + .25 * w + .06 * t, 1 - .12 * t, 1 - .25 * w + .06 * t]); g /= g @ [.2126, .7152, .0722]; lut = np.zeros((256, 1, 3), np.uint8); sm = lambda v: v * v * (3 - 2 * v)
    for i in range(3):
        y = np.clip((x - c.get('blacks', 0)) / max(.05, 1 - c.get('blacks', 0) - c.get('whites', 0)), 0, 1); l = y ** 2.2 * g[i] * 2 ** c.get('exposure', 0)
        l = np.where(l <= .7, l, .7 + .3 * (1 - np.exp(-(l - .7) / .3))) if l.max() > 1 else l; y = l ** (1 / 2.2)   # bright parts roll off, they don't clip
        y = y + c.get('shadows', 0) * 4 * y * np.clip(1 - y, 0, 1) ** 3; k = c.get('contrast', 0); y = y * (1 - k) + sm(np.clip(y, 0, 1)) * k; lut[:, 0, i] = np.clip(y * 255 + .5, 0, 255)
    return lut, 1 + c.get('sat', 0)
def suggest_colour(frames):
    """careful starting values from the picture's own black, white and neutral areas. Never aimed at skin brightness: skin is meant to stay the person's own"""
    P = np.concatenate([cv2.resize(f, (90, 160), interpolation=cv2.INTER_AREA).reshape(-1, 3) for f in frames]).astype(np.float32) / 255; Y = P @ np.float32([.2126, .7152, .0722]); lo, hi, mid = np.percentile(Y, [.5, 99.5, 50]); c = {}
    if lo > .05: c['blacks'] = round(float(min(.12, (lo - .03) * .8)), 3)
    if hi < .88: c['whites'] = round(float(min(.12, (.95 - hi) * .6)), 3)
    if mid < .3: c['exposure'] = round(float(min(.5, math.log2(.36 / max(mid, .1)) * .6)), 2)
    if mid > .68: c['exposure'] = round(float(max(-.4, math.log2(.58 / mid) * 1.1)), 2)
    n = P[(P.max(1) - P.min(1) < .12) & (Y > .3) & (Y < .92)]
    if len(n) > .03 * len(P):
        r_, _, b_ = n.mean(0); d = float(r_ - b_)
        if abs(d) > .02: c['warmth'] = round(-max(-.25, min(.25, d * 1.6)), 2)
    s_ = np.percentile(Y, [10, 90]); c['contrast'] = .12 if s_[1] - s_[0] < .45 else .05
    return c

class Reader:
    """reads one clip forward at the frames we ask for"""
    def __init__(s, path, box):
        s.c = cv2.VideoCapture(sdr(path))
        if not s.c.isOpened(): die(f'cannot open {path}')
        s.fps = s.c.get(cv2.CAP_PROP_FPS) or 30; s.length = max(0, s.c.get(cv2.CAP_PROP_FRAME_COUNT) / s.fps - .08) or 1e9; s.i = -1; s.fr = None; s.img = None; s.box = box; s.path = path
    def at(s, t):
        n = max(0, int(round(t * s.fps)))
        if s.i > n or n - s.i > 90: s.c.set(cv2.CAP_PROP_POS_FRAMES, n); s.i = n - 1
        while s.i < n:
            if not s.c.grab(): break
            s.i += 1; s.fr = None
        if s.fr is None:
            ok, f = s.c.retrieve()
            if ok: s.fr = cv2.cvtColor(f, cv2.COLOR_BGR2RGB); s.last = s.fr
            else: s.fr = getattr(s, 'last', None)
        if s.fr is None: die(f'{s.path} has no picture at {t:.2f} s')
        return s.fr
class Still:
    def __init__(s, path): im = ImageOps.exif_transpose(Image.open(path)).convert('RGBA'); a = np.asarray(im); s.fr = a[..., :3].copy(); s.alpha = a[..., 3].copy() if a[..., 3].min() < 255 else None
    def at(s, t): return s.fr
def frame_to(fr, W, H, zoom, cx, cy, fit):
    h, w = fr.shape[:2]
    if fit == 'contain':
        k = min(W / w, H / h) * zoom; r = cv2.resize(fr, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA); out = np.zeros((H, W, 3), np.uint8); out[:] = fr[2, 2]
        rh, rw = min(H, r.shape[0]), min(W, r.shape[1]); y, x = (H - rh) // 2, (W - rw) // 2; out[y:y + rh, x:x + rw] = r[(r.shape[0] - rh) // 2:][:rh, (r.shape[1] - rw) // 2:][:, :rw]; return out
    b = max(W / w, H / h) * 1.3
    if b < .95: fr = cv2.resize(fr, (round(w * b), round(h * b)), interpolation=cv2.INTER_AREA); h, w = fr.shape[:2]   # 4K and wide clips: shrink cleanly first
    k = max(W / w, H / h) * zoom; vw, vh = W / k, H / k; x = min(max(cx * w - vw / 2, 0), w - vw); y = min(max(cy * h - vh / 2, 0), h - vh)
    M = np.float32([[k, 0, -x * k], [0, k, -y * k]])
    if k < 1: return cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    o = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    if k > 1.05: a = min(.45, (k - 1) * .7); o = cv2.addWeighted(o, 1 + a, cv2.GaussianBlur(o, (0, 0), .9 * k), -a, 0)   # an enlarged picture gets its edges back
    return o

class Renderer:
    def __init__(s, plan):
        s.p = plan; s.st = plan.st; s.src = {}; s.cache = {}; s.trk = {}; s.safe = {}; s.scout = None; s.cut = None; s.hidden = {}; s.where = {}; s.lamp = None
        s.W, s.H, s.u = plan.W, plan.H, plan.u
        for t in plan.p.get('titles', []) + plan.p.get('popups', []): t.setdefault('to', plan.shot(t['at'])['end'])
    def settings(s, x): c = x.get('colour'); return s.p.p.get('colour', {}).get(x['src'], {}) if c is None else c
    def trace(s, src):
        """where the face goes in one recording"""
        if src not in s.where:
            f = os.path.abspath(s.p.f(s.p.p['voice'] if src == 'voice' else src)); st = os.stat(f); d = os.path.join(os.path.expanduser('~'), '.reel-editor', 'cache'); os.makedirs(d, exist_ok=True)
            s.where[src] = SKIN.Track(f, os.path.join(d, hashlib.sha1(f'{f}{st.st_size}{st.st_mtime_ns}face1'.encode()).hexdigest()[:16] + '.face.json'), os.path.join(ROOT, 'assets', 'models', 'yunet.onnx'), lambda: Reader(f, None))
        return s.where[src]
    def tone(s, src, hz):
        """this person's own skin, from up to 12 moments of the recording"""
        T = s.trace(src); k = f'tone {hz:g}'
        if k not in T.saved:
            V = []
            for fr in stills(s.p, src, [t + d for t in sources(s.p)[src] for d in (0, .4)], 12):
                fr = SKIN.haze(fr, hz) if hz else fr; q = T.look(fr); v = SKIN.tone_of(fr, SKIN.scale(q, fr.shape[1], fr.shape[0])) if q else None
                if v: V.append(v)
            T.saved[k] = [round(float(v), 2) for v in np.median(V, 0)] if V else None; tmp = f'{T.store}.{os.getpid()}'; json.dump(T.saved, open(tmp, 'w')); os.replace(tmp, T.store)
        return T.saved[k]
    def clean(s, x, fr, t=None, zoom=1):
        """haze off, face evened, on the recording itself. t: the moment in the recording (none: look at this one picture)"""
        c = s.settings(x); hz, fc = c.get('haze', 0), c.get('face', 0)
        if not (hz or fc): return fr
        h, w = fr.shape[:2]; b = max(s.W / w, s.H / h) * 1.3 * max(1, zoom)
        if b < .95: fr = cv2.resize(fr, (round(w * b), round(h * b)), interpolation=cv2.INTER_AREA)
        if hz: fr = SKIN.haze(fr, hz)
        if fc and hasattr(cv2, 'FaceDetectorYN'):
            T = s.trace(x["src"]); q = T.look(fr) if t is None else T.at(t); q = (q + [1]) if t is None and q else q; tn = s.tone(x['src'], hz) if q is not None else None
            if tn: fr = SKIN.retouch(fr, SKIN.scale(q, fr.shape[1], fr.shape[0]), tn, fc)
        return fr
    def lit(s, x, fr, t, T, z, cx, cy):
        """light on this shot"""
        g = x.get('light', s.p.p.get('light')) or {}; bad = set(g) - {'back', 'key', 'rim', 'color', 'at'}
        if bad: die(f"shot at {x['at']}: light has back, key, rim, color and at, not {', '.join(bad)}")
        k = 1 if g.get('at') is None else ease((t - x['at'] - g['at']) / .35)
        if not any(g.get(v) for v in ('back', 'key', 'rim')) or k <= 0: return fr
        if any(not 0 <= g.get(v, 0) <= 1 for v in ('back', 'key', 'rim')): die(f"shot at {x['at']}: light goes from 0 to 1")
        q = None; R = s.reader(x)
        if isinstance(R, Reader) and x.get('fit', 'cover') == 'cover' and hasattr(cv2, 'FaceDetectorYN'):
            q = s.trace(x["src"]).at(T)
            if q is not None:                                  # the same crop frame_to makes
                h, w = R.at(T).shape[:2]; H, W = fr.shape[:2]; m = max(W / w, H / h) * z; vw, vh = W / m, H / m; q = SKIN.scale(q, w, h); q[0:2] -= [min(max(cx * w - vw / 2, 0), w - vw), min(max(cy * h - vh / 2, 0), h - vh)]; q[:4] *= m
        i = (id(x), round(t * s.p.fps) // 2)
        if s.lamp is None or s.lamp[0] != i: s.lamp = (i, subject(fr))
        return SKIN.light(fr, s.lamp[1], q, {v: g.get(v, 0) * k for v in ('back', 'key', 'rim')}, rgb(g.get('color', '#FFC46E')))
    def correct(s, x, fr):
        c = s.settings(x)
        if not c: return fr
        k = ('col', json.dumps(c, sort_keys=True))
        if k not in s.cache: s.cache[k] = colour_lut(c)
        return apply_grade(fr, *s.cache[k])
    def look(s, x, fr):
        """the style's measured look, fitted to this recording. Older plans keep the simple curves"""
        g = x.get('grade', s.p.p.get('grade')); M = s.p.p.get('measured', {}).get(x['src']); L = s.p.p.get('look') or s.st.get('look'); old = s.st['grade']['strength'] if g is None else g
        if s.p.p.get('lut'):
            if 'cube' not in s.cache:
                try: s.cache['cube'] = COLOUR.cube(s.p.f(s.p.p['lut']))
                except (OSError, ValueError) as e: die(f"lut: {e}")
            g = 1 if g is None else g; return (COLOUR.use(fr, s.cache['cube'], g) if g else fr), 0
        if M and M.get('screen'): return fr, 0
        if L and M:
            g = L.get('k', .6) if g is None else g; k = ('fit', x['src'], g)
            if k not in s.cache: s.cache[k] = COLOUR.fit(M, L, g, 1 if x['src'] == 'voice' else .5) if g else None
            return (COLOUR.use(fr, s.cache[k]) if g else fr), old
        lut = s.cache.setdefault(('lut', old), grade_lut(s.st['grade'], old)); return (apply_grade(fr, lut, 1 - (1 - s.st['grade']['sat']) * old) if lut is not None else fr), old
    def clip(s, x): return s.reader(x)
    def person(s, fr, t):
        """the cut-out of the person, worked out on every second frame"""
        k = (round(t * s.p.fps) // 2, s.p.shots.index(s.p.shot(t)))
        if s.cut is None or s.cut[0] != k: s.cut = (k, subject(fr))
        return s.cut[1]
    def faces(s, x, a, b):
        """everywhere a face goes between a and b"""
        if 'card' in x: return None
        if s.scout is None: s.scout = Renderer(s.p)
        F = [f for f in (face(s.scout.picture(x, a + (b - a) * k)) for k in (.1, .5, .9)) if f]
        return (min(f[0] for f in F), min(f[1] for f in F), max(f[2] for f in F), max(f[3] for f in F)) if F else None
    def reader(s, x):
        k = id(x)
        if k not in s.src:
            path = s.p.f(s.p.p['voice'] if x['src'] == 'voice' else x['src'])
            s.src[k] = Still(path) if path.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) else Reader(path, None)
        return s.src[k]
    def picture(s, x, t):
        q = t - x['at']; L = max(.01, x['end'] - x['at'])
        if 'card' in x: return s.card(x, q)
        cx, cy, kz = x.get('cx', .5), x.get('cy', .5), 1
        for k in x.get('keys', []):                          # the camera travels to each place in turn
            e = smooth((q - k['at']) / k.get('s', .35)) if k['at'] > 0 else 1; cx += (k.get('cx', cx) - cx) * e; cy += (k.get('cy', cy) - cy) * e; kz += (k.get('zoom', kz) - kz) * e
        T = s.p.src_time(t) if x['src'] == 'voice' else x.get('in', 0) + q * x.get('speed', 1)
        mv = x.get('move', 'none'); z = x.get('zoom', 1.0) * kz; M = s.st['move']; blur = x.get('blur', 0)
        if mv == 'push': z *= 1 + M['push'] * q / L
        elif mv == 'pull': z *= 1 + M['push'] * (1 - q / L)
        elif mv in ('punch', 'punch_out'):
            e = ease((q - x.get('move_at', 0)) / M['punch_s']); z *= 1 + M['punch'] * (e if mv == 'punch' else 1 - e)
        elif mv != 'none': die(f"shot at {x['at']}: no move '{mv}' (none, push, pull, punch, punch_out)")
        wd = x.get('frame', s.p.p.get('frame', s.st.get('frame'))); W, H = (round(wd['box'][2] * s.W), round(wd['box'][3] * s.H)) if wd else (s.W, s.H)
        fr = s.reader(x).at(T); fr = s.clean(x, fr, T, z) if isinstance(s.reader(x), Reader) else fr; fr = frame_to(fr, W, H, z, cx, cy, x.get('fit', 'cover')); fr = s.correct(x, fr)
        fr, g = s.look(x, fr)
        if x.get('look'): fr = LOOKS.tint(fr, x['look'])
        fr = LOOKS.film(s, fr, s.st['grade'], g); fr = s.lit(x, fr, t, T, z, cx, cy)
        if blur: fr = cv2.GaussianBlur(fr, (0, 0), blur * s.u)
        if wd:                                               # the video sits in a window on a plain background
            k = ('win', id(x))
            if k not in s.cache:
                m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, W - 1, H - 1], wd.get('radius', 0) * s.u, fill=255); s.cache[k] = np.asarray(m)[..., None] / 255.
            full = np.empty((s.H, s.W, 3), np.uint8); full[:] = rgb(wd.get('color', '#000000')); y0, x0 = round(wd['box'][1] * s.H), round(wd['box'][0] * s.W); hh, ww = min(H, s.H - y0), min(W, s.W - x0); a = s.cache[k][:hh, :ww]
            full[y0:y0 + hh, x0:x0 + ww] = fr[:hh, :ww] * a + full[y0:y0 + hh, x0:x0 + ww] * (1 - a); return full
        return fr.copy() if not fr.flags.writeable else fr
    def layers(s, fr, x, t):
        mask = s.person(fr, t) if any(l.get('behind') for l in x.get('layers', [])) else None
        for l in x.get('layers', []):
            a = x['at'] + l.get('at', 0); e = x['at'] + l['to'] if 'to' in l else x['end']
            if not a <= t + 1e-6 < e: continue
            bx, by, bw, bh = l['box']; w, h = max(2, round(bw * s.W)), max(2, round(bh * s.H)); src = s.reader(l); still = isinstance(src, Still)
            raw = src.at(s.p.src_time(t) if l['src'] == 'voice' else l.get('in', 0) + (t - a) * l.get('speed', 1)); al = src.alpha if still else None; fit = l.get('fit', 'cover')
            if fit == 'contain':                             # the whole picture, no bars: the box shrinks to it
                k = min(w / raw.shape[1], h / raw.shape[0]); nw, nh = max(1, round(raw.shape[1] * k)), max(1, round(raw.shape[0] * k)); ox, oy = (w - nw) // 2, (h - nh) // 2; w, h = nw, nh
            else: ox = oy = 0
            cut = lambda z: frame_to(z, w, h, l.get('zoom', 1), l.get('cx', .5), l.get('cy', .5), 'cover'); pic = s.correct(l, cut(raw))
            if not still or 'grade' in l: pic = s.look(l, pic)[0]
            m = Image.new('L', (w, h), 0 if l.get('radius') else 255)
            if l.get('radius'): ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], l['radius'] * s.u, fill=255)
            m = np.asarray(m)
            if al is not None: m = (m * (cut(np.dstack([al] * 3))[..., 0] / 255.)).astype(np.uint8)
            if l.get('look'): pic = LOOKS.tint(pic, l['look'])
            card = Image.fromarray(np.dstack([pic, m])); px, py = round(bx * s.W) + ox, round(by * s.H) + oy
            if l.get('float'): f_ = l['float'] if l['float'] is not True else 1; py += round(9 * f_ * s.u * math.sin((t - a) * 2.1 + bx * 9)); px += round(4 * f_ * s.u * math.sin((t - a) * 1.4 + by * 7))
            if l.get('border'):                              # a photo print: white edge
                b = round((l['border'] if l['border'] is not True else 12) * s.u); c2 = Image.new('RGBA', (w + 2 * b, h + 2 * b), (0, 0, 0, 0)); ImageDraw.Draw(c2).rounded_rectangle([0, 0, w + 2 * b - 1, h + 2 * b - 1], (l.get('radius', 0) * s.u + b) if l.get('radius') else 0, fill=rgb(l.get('border_color', '#FFFFFF')) + (255,)); c2.alpha_composite(card, (b, b)); card = c2; px -= b; py -= b
            if l.get('rot'): c2 = card.rotate(l['rot'], expand=True, resample=Image.BICUBIC); px -= (c2.width - card.width) // 2; py -= (c2.height - card.height) // 2; card = c2
            if l.get('shadow'):
                z = round((l['shadow'] if l['shadow'] is not True else 26) * s.u); c2 = Image.new('RGBA', (card.width + 4 * z, card.height + 4 * z), (0, 0, 0, 0)); k_ = Image.new('L', c2.size, 0); k_.paste(card.getchannel('A'), (2 * z + z // 3, 2 * z + z // 2)); k_ = k_.filter(ImageFilter.GaussianBlur(z * .6)).point(lambda v: int(v * .5)); c2.putalpha(k_); c2.alpha_composite(card, (2 * z, 2 * z)); card = c2; px -= 2 * z; py -= 2 * z
            full = Image.new('RGBA', (s.W, s.H), (0, 0, 0, 0)); full.paste(card, (px, py))
            im, op = arrive(np.asarray(full), l.get('enter', 'cut'), t - a, s.W, s.H, bx + bw / 2, by + bh / 2, 'layer'); fr = over(fr, im, op * (min(1, max(0, (e - t) / .15)) if l.get('exit') == 'fade' else 1), mask if l.get('behind') else None)
        return fr
    def scene(s, x, t):
        fr = s.layers(s.picture(x, t), x, t); how = x.get('enter', 'cut'); q = t - x['at']; i = s.p.shots.index(x)
        L = x.get('enter_s', {'cut': 0, 'fade': .35, 'whip': .3, 'zoom': .3, 'white': .25, 'slide': 1.2, 'leak': 0, 'invert': 0, 'soft': 0}.get(how))
        if L is None: die(f"shot at {x['at']}: enter is cut, fade, whip, slide, zoom, white, leak, invert or soft")
        if how == 'cut' or q >= L or not i: return fr
        k = (q + 1 / s.p.fps) / (L + 1 / s.p.fps)
        if how == 'white': return cv2.addWeighted(fr, k, np.full_like(fr, 255), 1 - k, 0)
        if how == 'zoom':
            fr = frame_to(fr, s.W, s.H, 1 + .35 * (1 - ease(k)), .5, .5, 'cover'); b = int(22 * s.u * (1 - k)); return cv2.GaussianBlur(fr, (0, 0), b) if b > 1 else fr
        y = s.p.shots[i - 1]; old = s.layers(s.picture(y, t), y, t)
        if how == 'fade': return cv2.addWeighted(fr, k, old, 1 - k, 0)
        if how == 'slide':                                  # two pictures side by side, a thin light line between them
            d = int(round(smooth(k) * s.W)); two = np.concatenate([old, fr], 1); g = max(1, round(3 * s.u)); two[:, s.W - g:s.W + g] = (253, 253, 247); return two[:, d:d + s.W].copy()
        d = int(round(ease(k) * s.W)); fr = np.concatenate([old, fr], 1)[:, d:d + s.W]; b = int(160 * s.u * (1 - k)); return cv2.blur(fr, (b, 1)) if b > 1 else fr.copy()
    def lines(s, ls, role):
        out = []
        for i, l in enumerate(ls):
            d = dict(s.st[role]['big' if l.get('w', 'bold') == 'bold' else 'small']); d.update({k: v for k, v in l.items() if k != 'w'}); out.append(d)
        return out
    def block(s, key, *a, **k):
        if key not in s.cache: s.cache[key] = text_block(*a, **k)
        return s.cache[key]
    def card(s, x, q):
        if x['card'] == 'wall': return LOOKS.wall(s, x, x['at'] + q)
        if x['card'] == 'blank' and x.get('pattern'): return LOOKS.page(s, x)
        if x['card'] == 'blank': fr = np.empty((s.H, s.W, 3), np.uint8); fr[:] = rgb(x.get('color', s.st['card']['cta']['color'])); return fr
        c = s.st['card'][x['card']] if x['card'] in s.st['card'] else die(f"no card '{x['card']}' in this style"); fr = np.empty((s.H, s.W, 3), np.uint8); fr[:] = rgb(x.get('color', c['color']))
        if x['card'] == 'number':
            n = dict(c['number'], text=str(x['number'])); over(fr, s.block(('n', id(x)), [n], s.W, s.H, .5, c['number']['y'], s.u))
            if q >= x.get('text_at', c['text_delay']):
                ls = [dict(c['text'], text=t) for t in x['text'].split('\n')]; over(fr, s.block(('nt', id(x)), ls, s.W, s.H, .5, c['text']['y'] + .035 * (len(ls) - 1), s.u))
        else:
            for i, b in reversed(list(enumerate(x['beats']))):
                if q >= b.get('at', 0):
                    ls = ([dict(c['small'], text=b['small'])] if b.get('small') else []) + ([dict(c['big'], text=b['big'])] if b.get('big') and q >= b.get('big_at', b.get('at', 0)) else [])
                    # the small line keeps its place when the big word lands under it
                    if ls: over(fr, s.block(('cta', id(x), i, len(ls)), ls, s.W, s.H, .5, c['y'] + (.021 if len(ls) > 1 else 0), s.u))
                    break
        return fr
    def track(s, ti, x, t):
        """how the scene around a title has moved since it appeared (pins the words to the wall)"""
        T = s.trk.setdefault(id(ti), dict(M=np.eye(3), t=None, prev=None)); k = .5
        g = cv2.resize(cv2.cvtColor(s.raw, cv2.COLOR_RGB2GRAY), None, fx=k, fy=k)
        if T['prev'] is not None and t > T['t']:
            m = np.zeros_like(g); cy, cx = ti.get('y', .36) * g.shape[0], ti.get('x', .5) * g.shape[1]; H, W = g.shape
            c = (T['M'] @ [cx / k, cy / k, 1])[:2] * k; m[int(max(0, c[1] - H * .2)):int(max(1, c[1] + H * .2)), int(max(0, c[0] - W * .45)):int(max(1, c[0] + W * .45))] = 255
            a = cv2.goodFeaturesToTrack(T['prev'], 250, .01, 6, mask=m)
            if a is not None and len(a) > 7:
                b, ok, _ = cv2.calcOpticalFlowPyrLK(T['prev'], g, a, None, winSize=(25, 25)); ok = ok.ravel() == 1
                if ok.sum() > 7:
                    A, _ = cv2.estimateAffinePartial2D(a[ok], b[ok], ransacReprojThreshold=1.5)
                    if A is not None: A[:, 2] /= k; T['M'] = np.vstack([A, [0, 0, 1]]) @ T['M']
        T['prev'], T['t'] = g, t; return T['M']
    def title(s, fr, ti, t, mask):
        if any('count' in l for l in ti['lines']):           # a number that counts up
            e = ease((t - ti['at']) / ti.get('count_s', 1.2)); ti = dict(ti, lines=[dict({k: v for k, v in l.items() if k != 'count'}, text=l.get('before', '') + f"{round(l['count'][0] + (l['count'][1] - l['count'][0]) * e):,}" + l.get('after', '')) if 'count' in l else l for l in ti['lines']])
            return over(fr, text_block(s.lines(ti['lines'], 'title'), s.W, s.H, ti.get('x', .5), ti.get('y', s.st['title']['y']), s.u, align=ti.get('align', 'center'), glow=ti.get('glow', 0)), min(1, (t - ti['at'] + 1 / s.p.fps) / .15), mask if ti.get('behind') else None)
        c = s.st['title']; q = t - ti['at']; how = ti.get('in', c['in']); f = round(q * s.p.fps)
        op = ti.get('opacity', c['opacity'])
        if how == 'fade' and not any('at' in l for l in ti['lines']): op *= min(1, (q + 1 / s.p.fps) / c['fade_s'])
        elif how == 'flicker': op *= c['flicker'][min(f, len(c['flicker']) - 1)]
        ls = s.lines(ti['lines'], 'title'); cx, cy = ti.get('x', .5), ti.get('y', c['y']); kw = dict(align=ti.get('align', 'center'), glow=ti.get('glow', 0)); left = ti['to'] - t; gone = ti.get('out', 'cut'); al = None
        if how in ('type', 'random') or any('at' in l for l in ls) or (gone == 'random' and left < .35):
            al = []; end = 0
            for n, l in enumerate(ls):
                m = len(l['text']); st = l.get('at', end if how == 'type' else 0); rnd = np.random.default_rng(n * 97 + m).permutation(m) / max(1, m)
                if how == 'type': v = [1. if q >= st + i / ti.get('cps', 32) - 1e-6 else 0. for i in range(m)]; end = st + m / ti.get('cps', 32)
                elif how == 'random': v = [min(1, max(0, (q - st - z * .3 + .04) / .15)) for z in rnd]
                else: v = [(min(1, max(0, (q - st + 1 / s.p.fps) / .2)) if how == 'fade' or l.get('at') else 1.) if q >= st - 1e-6 else 0.] * m
                if gone == 'random' and left < .35: v = [x * min(1, max(0, (left - z * .2) / .15)) for x, z in zip(v, rnd)]
                al.append(v)
            if how == 'type' and ti.get('cursor') and min(min(v) for v in al) < 1:
                n = max([i for i, v in enumerate(al) if max(v) > 0], default=0); kw['cursor'] = (n, int(sum(v > 0 for v in al[n])))
            if min(min(v) for v in al) >= 1: al = None
        if gone not in ('cut', 'fade', 'blur', 'random'): die(f"title at {ti['at']}: out is cut, fade, blur or random")
        im = s.block(('t', id(ti)), ls, s.W, s.H, cx, cy, s.u, **kw) if al is None else text_block(ls, s.W, s.H, cx, cy, s.u, alpha=al, **kw)
        if ti.get('stars'):
            k = ('stars', id(ti))
            if k not in s.cache:
                a = Image.new('L', (s.W * 2, s.H * 2), 0); d = ImageDraw.Draw(a)
                for sx, sy, sz in ti['stars']: d.polygon([(2 * (sx * s.W + sz * s.u / 2 * (1 if i % 2 == 0 else .4) * math.sin(i * math.pi / 5)), 2 * (sy * s.H - sz * s.u / 2 * (1 if i % 2 == 0 else .4) * math.cos(i * math.pi / 5))) for i in range(10)], fill=255)
                z = Image.new('RGBA', (s.W, s.H), rgb(ti.get('star_color', '#FBDDE6')) + (0,)); z.putalpha(a.resize((s.W, s.H), Image.LANCZOS)); s.cache[k] = z
            im = np.asarray(Image.alpha_composite(s.cache[k], Image.fromarray(im)))
        k = min(1, (q + 1 / s.p.fps) / .25) if how == 'blur' else 1
        if gone in ('fade', 'blur'): k = min(k, max(0, left / .25)) if gone == 'blur' or how == 'blur' else k; op *= min(1, max(0, left / .25)) if gone == 'fade' else 1
        if k < 1:
            pm = im.astype(np.float32); pm[..., :3] *= pm[..., 3:] / 255; pm = cv2.GaussianBlur(pm, (0, 0), max(.1, 26 * s.u * (1 - k))); z = np.maximum(pm[..., 3:], 1e-3); pm[..., :3] = np.clip(pm[..., :3] * 255 / z, 0, 255); im = pm.astype(np.uint8); op *= .2 + .8 * k
        if how in ('pop', 'up'): im, k = arrive(im, how, q, s.W, s.H, ti.get('x', .5), ti.get('y', c['y']), ''); op *= k
        elif how not in ('cut', 'fade', 'flicker', 'type', 'random', 'blur'): die(f"title at {ti['at']}: in is cut, fade, flicker, type, random, blur, pop or up")
        M = np.eye(3)
        if ti.get('slant'):                                  # lean the baseline along the wall, letters stay upright
            sl = math.tan(math.radians(ti['slant'])); M = np.array([[1, 0, 0], [sl, 1, -sl * ti.get('x', .5) * s.W], [0, 0, 1]], float)
        if ti.get('track'): M = s.track(ti, None, t) @ M
        if not np.allclose(M, np.eye(3)):
            pm = im.astype(np.float32); pm[..., :3] *= pm[..., 3:] / 255; pm = cv2.warpAffine(pm, M[:2], (s.W, s.H), flags=cv2.INTER_LINEAR)
            a = np.maximum(pm[..., 3:], 1e-3); pm[..., :3] = np.clip(pm[..., :3] * 255 / a, 0, 255); im = pm.astype(np.uint8)
        return over(fr, im, op, mask if ti.get('behind') else None)
    def popup(s, fr, po, t):
        if po.get('kind') in ('badge', 'pill'): return LOOKS.badge(s, fr, po, t)
        if po.get('kind') == 'search':                       # a search bar opens and the words are typed into it
            q = t - po['at']; u = s.u; e = ease(q / .3); w, h = po.get('w', .52) * s.W * (.15 + .85 * e), 66 * u; cx, cy = po.get('x', .5) * s.W, po.get('y', .3) * s.H; im = Image.new('RGBA', (s.W, s.H), (255, 255, 255, 0)); d = ImageDraw.Draw(im)
            d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], h / 2, fill=(255, 255, 255, 255))
            if e < .95: im = im.filter(ImageFilter.GaussianBlur(14 * u * (1 - e)))
            else:
                n = int(max(0, q - .3) * po.get('cps', 18)); x0 = cx - w / 2 + 40 * u; r = 9 * u; d.ellipse([x0 - r, cy - r - 2 * u, x0 + r, cy + r - 2 * u], outline='#9a9a9a', width=max(1, round(3 * u))); d.line([x0 + r * .7, cy + r * .6, x0 + r * 1.6, cy + r * 1.5], fill='#9a9a9a', width=max(1, round(3 * u)))
                d.text((x0 + 34 * u, cy), po['text'][:n], font=font('Poppins-Medium', 34 * u), fill='#2B2B29', anchor='lm')
            return over(fr, np.asarray(im), min(1, .4 + q / .15))
        k = ('p', id(po))
        if k not in s.cache:
            u = s.u; w, h = int(620 * u), int(150 * u); pad = int(60 * u); im = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
            g = Image.new('RGBA', im.size, (255, 255, 255, 0)); ImageDraw.Draw(g).rounded_rectangle([pad, pad, pad + w, pad + h], 46 * u, fill=(255, 255, 255, 170)); im = g.filter(ImageFilter.GaussianBlur(18 * u))
            d = ImageDraw.Draw(im); d.rounded_rectangle([pad, pad, pad + w, pad + h], 46 * u, fill=(253, 253, 253, 255)); r = 48 * u; cx, cy = pad + 78 * u, pad + h / 2
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgb(po.get('color', '#7C8FC4')) + (255,)); d.text((cx, cy), po['title'][0].upper(), font=font('Poppins-Medium', 50 * u), fill='white', anchor='mm')
            tx = pad + 150 * u; d.text((tx, cy - 24 * u), po['title'], font=font('Poppins-SemiBold', 33 * u), fill='#161616', anchor='lm'); d.text((pad + w - 32 * u, cy - 24 * u), po.get('when', 'now'), font=font('Poppins-Regular', 24 * u), fill='#8a8a8a', anchor='rm')
            b = po['body']; f = font('Poppins-Regular', 29 * u)
            while f.getlength(b) > w - 185 * u: b = b.rstrip('…')[:-1] + '…'
            d.text((tx, cy + 22 * u), b, font=f, fill='#222222', anchor='lm'); im = im.rotate(po.get('rot', 0), expand=True, resample=Image.BICUBIC)
            full = Image.new('RGBA', (s.W, s.H), (0, 0, 0, 0)); full.paste(im, (int(po.get('x', .5) * s.W - im.width / 2), int(po.get('y', .3) * s.H - im.height / 2))); s.cache[k] = np.asarray(full)
        return over(fr, s.cache[k], min(1, (t - po['at'] + 1 / s.p.fps) / .17))
    def caption(s, fr, t, x):
        if x.get('captions', 'card' not in x or x['card'] == 'wall') is False: return fr
        c = dict(s.st['caption'], **x['caption']) if x.get('caption') else s.st['caption']; hit = [k for k in s.p.caps if k['a'] <= t + 1e-6 < k['b']]
        if not hit: return fr
        if x.get('card') == 'blank' and not c.get('box') and 'color' not in x.get('caption', {}) and 'caption_color' not in x and min(rgb(c['color'])) + max(rgb(c['color'])) > 200 and s.raw[int((x.get('caption_y') or s.p.p.get('caption_y') or c['y']) * s.H) - 20:][:40, s.W // 3:s.W * 2 // 3].mean() > 140: c = dict(c, color='#1B1B1B', shadow=None, emphasis_color=None)      # dark words on a light page
        k = hit[-1]; cx = x.get('caption_x', .5); y = x.get('caption_y', s.p.p.get('caption_y'))
        if y is None:                                        # stays put through the shot, and steps aside only if a face is there
            if id(x) not in s.safe: s.safe[id(x)] = clear_of_face(s.faces(x, x['at'], x['end']), c['y'], .6 * c['size'] * s.u / s.H * max(1, c.get('rows', 1)))
            y = s.safe[id(x)]
        half = x.get('enter') in ('slide', 'whip') and t - x['at'] < x.get('enter_s', 1.2 if x['enter'] == 'slide' else .3) * .6   # measure again once the new picture is there
        if ('ink', k['a'], y, half) not in s.cache:                # light words, unless what is behind them is light
            w = text_width(k['text'], font(c['font'], c['size'] * s.u), c['tracking']); a = s.raw[int((y - .015) * s.H):int((y + .015) * s.H), int(max(0, cx * s.W - w / 2)):int(cx * s.W + w / 2)]
            s.cache[('ink', k['a'], y, half)] = c.get('dark', c['color']) if a.size and (a.mean(2) > 165).mean() > .5 else c['color']
        ink = x.get('caption_color', s.cache[('ink', k['a'], y, half)])
        if any(c.get(n) for n in ('stroke', 'shadow', 'box', 'highlight', 'highlight_box', 'emphasis_color', 'build', 'rows')) or c.get('in', 'cut') != 'cut':
            if c.get('stroke') or c.get('box'): ink = x.get('caption_color', c['color'])
            on = max([i for i, w in enumerate(k['ws']) if w[0] <= t + 1e-6] or [0]); live = on if c.get('highlight') or c.get('highlight_box') or c.get('build') else 0; key = ('r', k['a'], live, y, cx, ink)
            if key not in s.cache:
                hb = c.get('highlight_box'); it = [(w, (c.get('highlight') or ink) if i == on and (c.get('highlight') or hb) else c.get('emphasis_color', ink) if em else ink, hb if i == on else None) for i, (_, w, em) in enumerate(k['ws'])]
                n = max(1, min(c.get('rows', 1), len(it))); tot = sum(len(w[0]) for w in it); rows = [[] for _ in range(n)]; run_ = 0
                for w in it: rows[min(n - 1, int((run_ + len(w[0]) / 2) / tot * n))].append(w); run_ += len(w[0])
                rows = [r for r in rows if r]
                if c.get('build'):                       # words appear as they are said
                    seen = 0; keep = []
                    for r in rows: keep.append([w for i, w in enumerate(r) if seen + i <= on]); seen += len(r)
                    rows = [r for r in keep if r]
                s.cache[key] = rich_text(rows, s.W, s.H, cx, y, s.u, c)
            im, op = arrive(s.cache[key], c.get('in', 'cut'), t - k['a'], s.W, s.H, cx, y, 'caption'); return over(fr, im, op)
        im = s.block(('c', k['text'], y, cx, ink), [dict(text=k['text'], font=c['font'], size=c['size'], color=ink, tracking=c['tracking'])], s.W, s.H, cx, y, s.u)
        return over(fr, im)
    def frame(s, t):
        x = s.p.shot(t); fr = s.scene(x, t)
        near = min((y for y in s.p.shots[1:] if y.get('enter') in ('leak', 'invert', 'soft')), key=lambda y: abs(t - y['at']), default=None)   # these start before the cut
        if near:
            d = t - near['at']; how = near['enter']
            if how == 'invert' and -1.5 / s.p.fps < d < 1.5 / s.p.fps: fr = 255 - fr
            if how == 'soft' and abs(d) < .2: b = 26 * s.u * (1 - abs(d) / .2); fr = cv2.GaussianBlur(cv2.resize(fr, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), max(.1, b / 4)); fr = cv2.resize(fr, (s.W, s.H), interpolation=cv2.INTER_CUBIC)
        for e in s.p.p.get('bursts', []):                    # a quick wash of light on a strong word
            if 0 <= t - e['at'] + 1e-6 < .6: fr = SKIN.burst(fr, min(.5, e.get('k', .15)) * math.exp(-8 * (t - e['at'])), rgb(e.get('color', '#FFECC8')))
        s.raw = fr
        now = lambda k: [e for e in s.p.p.get(k, []) if e['at'] <= t + 1e-6 < e.get('to', e['at'] + s.st['flash']['s'])]
        tis, fl = now('titles'), now('flashes'); mo = [m for m in s.p.moments if m['at'] <= t + 1e-6 < m['to']]; mk = [m for m in s.p.p.get('marks', []) if m['at'] <= t + 1e-6 < m.get('to', x['end'])]; mask = s.person(fr, t) if any(not e.get('box') and not e.get('whole') for e in fl) or any(i.get('behind') for i in tis + mo + mk) else None
        if tis or mo or mk: s.raw = fr.copy()
        for m in mk:
            if m.get('under', True): fr = LOOKS.draw_mark(s, fr, m, t, mask)
        for ti in tis: fr = s.title(fr, ti, t, mask)
        for m in mo: fr = LOOKS.draw_moment(s, fr, m, t, mask if m.get('behind') else None)
        for m in mk:
            if not m.get('under', True): fr = LOOKS.draw_mark(s, fr, m, t, mask)
        for e in now('spots'):                               # everything goes dark except one place
            q = min(t - e['at'], e['to'] - t); k = e.get('dim', .55) * min(1, (q + 1 / s.p.fps) / .2); m = np.ones(fr.shape[:2], np.float32); x0, y0, w, h = e['box']; m[int(y0 * s.H):int((y0 + h) * s.H), int(x0 * s.W):int((x0 + w) * s.W)] = 0
            m = cv2.GaussianBlur(m, (0, 0), 14 * s.u); fr = (fr * (1 - m[..., None] * k)).astype(np.uint8)
        for e in fl:                                        # the subject turns into a cream cut-out, darkest details survive
            col = np.array(rgb(s.st['flash']['color']), np.float32); m = np.ones(fr.shape[:2], np.float32) if e.get('whole') else mask
            if e.get('box'):                                # only the object inside this box
                x0, y0, w, h = e['box']; sl = (slice(int(max(0, y0) * s.H), int((y0 + h) * s.H)), slice(int(max(0, x0) * s.W), int((x0 + w) * s.W))); m = np.zeros(fr.shape[:2], np.float32); m[sl] = subject(s.raw[sl].copy())
            if e.get('glow'):                                # a coloured edge and halo around it
                halo = np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=max(1, round(5 * s.u))), (0, 0), 9 * s.u) * 1.25, 0, 1)[..., None] * .85 * (1 - m[..., None]); fr = (fr * (1 - halo) + np.array(rgb(e['glow']), np.float32) * halo).astype(np.uint8)
            if e.get('blink') and int((t - e['at']) * s.p.fps / 2) % 2 == 0: m = m * .55
            if e.get('detail'): lum = s.raw.mean(2); m = m * np.clip((lum - 40) / 50, .25, 1)
            fr = (fr * (1 - m[..., None]) + col * m[..., None]).astype(np.uint8)
        for po in now('popups'): fr = s.popup(fr, po, t)
        fr = s.caption(fr, t, x)
        if near and near['enter'] == 'leak' and abs(t - near['at']) < .42: fr = LOOKS.leak(s, fr, (t - near['at']) / .42, s.p.shots.index(near) % 2)
        return fr

LOOKS.bind(face=face, clear_of_face=clear_of_face, font=font, text_width=text_width, draw_text=draw_text, rgb=rgb, frame_to=frame_to, over=over, die=die)
def ready(path, p=None, quiet=False):
    """plans from now on: every recording has been measured, every clip has a reason to be there"""
    raw = load(path)
    if raw.get('v', 1) < 2: return
    settle(path, raw); bad = CHOOSE.match(Plan(path), Plan(path).words0, show=False)
    for hard, t in bad: print(('MATCH: ' if hard else 'CHECK: ') + t)
    return any(h for h, _ in bad)
def cmd_preview(o):
    ready(o.plan); p = Plan(o.plan); R = Renderer(p); out = o.out or os.path.join(p.dir, 'preview'); os.makedirs(out, exist_ok=True)
    ts = [float(v) for v in o.at.split(',')] if o.at else list(np.arange(0, p.dur - .02, o.every or max(.5, p.dur / 24)))
    ts = [min(t, p.dur - 1 / p.fps) for t in ts]; tiles = []; tw = 270; th = int(tw * p.H / p.W)
    said = set()
    for t in ts:
        warm = [max(0, i['at']) for i in p.p.get('titles', []) if i.get('track') and i['at'] < t < i['to']]
        for w in warm:                                       # a pinned title has to be followed from its first frame
            R.trk.clear()
            for k in np.arange(w, t, 1 / p.fps): R.frame(k)
        f = Image.fromarray(R.frame(round(t * p.fps) / p.fps)); f.save(os.path.join(out, f'{t:06.2f}.jpg'), quality=92)
        for m in p.moments:                                  # words placed by hand can still land on a face
            if m['at'] <= t < m['to'] and 'y' in m and not m.get('behind') and id(m) not in said and 'card' not in p.shot(t):
                b = R.cache.get(('span', id(m))); fc = face(R.raw)
                if fc and b and b[0] < fc[3] and b[1] > fc[1] + .02: said.add(id(m)); print(f"FACE: the words at {m['at']:.1f} s are over the face. Leave out y and they place themselves")
        s = f.resize((tw, th)); ImageDraw.Draw(s).text((8, 6), f'{t:.2f}', fill='#ff0', font=font('Poppins-SemiBold', 20), stroke_width=2, stroke_fill='black'); tiles.append(s)
    for h, at, w, when in R.hidden.values():
        if h > .38: print(f'HIDDEN: at {when:.1f} s the head covers {h:.0%} of "{w}". Shorter word, a stiller moment, or behind: false')
    c = min(8, len(tiles)); sh = Image.new('RGB', (c * (tw + 6), math.ceil(len(tiles) / c) * (th + 6)), 'white')
    for i, f in enumerate(tiles): sh.paste(f, (i % c * (tw + 6), i // c * (th + 6)))
    sh.save(os.path.join(out, 'sheet.jpg'), quality=88); print(f"{len(ts)} stills -> {os.path.join(out, 'sheet.jpg')}")

# ---------- sound
def db(x): return 10 ** (x / 20)
def mix(p, out):
    n = int(math.ceil(p.dur * SR)); v = audio(p.f(p.p.get('voice_sound') or p.p['voice'])) if p.p.get('voice') else np.zeros(n, np.float32); y = np.zeros(n, np.float32); fd = int(.006 * SR); m = p.st['mix']
    for (a, b), o in zip(p.seg, p.off):
        c = v[int(a * SR):int(b * SR)].copy(); k = min(fd, len(c) // 2)
        if k: c[:k] *= np.linspace(0, 1, k); c[-k:] *= np.linspace(1, 0, k)
        i = int(round(o * SR)); c = c[:n - i]; y[i:i + len(c)] += c
    act = np.abs(y) > .01; ref = np.sqrt((y[act] ** 2).mean()) if act.any() else .1; y *= .1 / max(ref, 1e-4)   # voice at a known level, the rest sits under it
    def lay(sig, at, gain):
        i = int(round(at * SR)); sig = sig[max(0, -i):]; i = max(0, i); sig = sig[:max(0, n - i)]; y[i:i + len(sig)] += sig * gain
    for x in p.shots:                                      # the clip's own sound: hands, boxes, clicks
        if x.get('sound') is None or x.get('sound') is False or x.get('src') in (None, 'voice'): continue
        L = x['end'] - x['at']; a = subprocess.run([FF, '-v', 'error', '-nostdin', '-ss', str(x.get('in', 0)), '-t', str(L), '-i', p.f(x['src']), '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout; c = np.frombuffer(a[:len(a) // 4 * 4], np.float32).copy()
        if not len(c): print(f"note: {x['src']} has no sound"); continue
        k = min(fd, len(c) // 2); c[:k] *= np.linspace(0, 1, k); c[-k:] *= np.linspace(1, 0, k); lay(c, x['at'], db(0 if x['sound'] is True else x['sound']))
    for e in p.p.get('sfx', []):
        nm = e['name']; own = [f for f in glob.glob(os.path.join(p.dir, 'sfx', nm + '.*'))] or ([p.f(nm)] if os.path.exists(p.f(nm)) and os.path.isfile(p.f(nm)) else [])
        if own: s = audio(own[0])
        elif nm in SFX.NAMES: s = SFX.NAMES[nm](e['len']) if 'len' in e else SFX.NAMES[nm]()
        else: die(f"no sound '{nm}'. Built in: {', '.join(SFX.NAMES)}, or a file in sfx/")
        if 'len' in e: s = s[:int(e['len'] * SR)]
        s = s / (np.abs(s).max() + 1e-9); at = e['at'] - (len(s) / SR if nm == 'riser' else len(s) / SR * .55 if nm == 'whoosh' and not own else 0)   # a riser ends on the moment, a whoosh peaks on it
        lay(s.astype(np.float32), at, .1 * 3 * db(m['sfx_db'] + e.get('gain', 0)))
    mu = p.p.get('music')
    if mu:
        mu = {'src': mu} if isinstance(mu, str) else mu; s = audio(p.f(mu['src']))[int(mu.get('in', 0) * SR):]; s = np.tile(s, math.ceil(n / max(1, len(s))))[:n]; s = s / (np.sqrt((s ** 2).mean()) + 1e-6)
        env = np.minimum(1, np.minimum(np.arange(n) / (.3 * SR), (n - np.arange(n)) / (1.2 * SR))); lay((s * env).astype(np.float32), 0, .1 * db(m['music_db'] + mu.get('gain', 0)))
    y = np.tanh(y * .9) if np.abs(y).max() > 1 else y
    with wave.open(out, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
def find_faces(p, limit=None):
    """before drawing in pieces: follow the face through every recording that needs it. Saved as it goes"""
    if not hasattr(cv2, 'FaceDetectorYN'): return True
    R = Renderer(p); t0 = time.time(); told = False
    for x in p.shots:
        if x.get('src') is None or is_pic(x['src']): continue
        c = R.settings(x); need = c.get('face') or x.get('light', p.p.get('light'))
        if not need: continue
        ts = [p.src_time(t) for t in np.arange(x['at'], x['end'], .5)] + [p.src_time(x['end'] - .01)] if x['src'] == 'voice' else [x.get('in', 0), x.get('in', 0) + (x['end'] - x['at']) * x.get('speed', 1)]; T = R.trace(x["src"])
        for b in range(max(0, int(min(ts) / T.S)), int(max(ts) / T.S) + 1) if x['src'] != 'voice' else sorted({int(t / T.S) for t in ts}):
            if str(b) in T.saved: continue
            if not told: print('following the face through the recording (once)', flush=True); told = True
            T.block(b)
            if limit and time.time() - t0 > limit: return False
        if c.get('face'): R.tone(x['src'], c.get('haze', 0))
    return True
def pieces(p):
    """places where the video can be split without anyone seeing it: no words, title or effect is halfway through"""
    n = int(round(p.dur * p.fps)); busy = [(c['a'], c['b']) for c in p.caps] + [(m['at'], m['to']) for m in p.moments]
    for k in ('titles', 'popups', 'flashes', 'marks', 'spots'): busy += [(e['at'], e.get('to') or p.shot(e['at'])['end']) for e in p.p.get(k, [])]
    for x in p.shots[1:]:
        if x.get('enter', 'cut') != 'cut': busy.append((x['at'] - .45, x['at'] + max(.45, x.get('enter_s', 1.2 if x['enter'] == 'slide' else .4))))
    out = [0]
    for f in range(1, n):
        t = f / p.fps
        if f - out[-1] >= 1.5 * p.fps and n - f >= p.fps and not any(a + .5 / p.fps < t < b - .5 / p.fps for a, b in busy): out.append(f)
    return list(zip(out, out[1:] + [n]))
def room():
    """how many pieces to draw at once on this computer"""
    m = []
    for f in ('/sys/fs/cgroup/memory.max', '/sys/fs/cgroup/memory/memory.limit_in_bytes'):
        try: m.append(int(open(f).read()))
        except (OSError, ValueError): pass
    try: m.append(os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES'))
    except (AttributeError, ValueError, OSError): pass
    try: c = len(os.sched_getaffinity(0))
    except AttributeError: c = os.cpu_count() or 1
    return max(1, min(6, c, int((min(m) if m else 8e9) / 1.1e9)))
def cmd_render(o):
    if not o.piece and ready(o.plan) and not o.draft: die('some clips have no proven place in this video (the MATCH lines above). Fix them or take the clips out, then render.')
    p = Plan(o.plan)
    if o.draft: p.W, p.H, p.u = p.W // 4 * 2, p.H // 4 * 2, p.u * (p.W // 4 * 2) / p.W
    if o.piece:                                            # one worker, one piece
        cv2.setNumThreads(1); a, b = map(int, o.piece.split('-')); R = Renderer(p); tmp = o.out + '.part.mp4'
        e = subprocess.Popen([FF, *map(str, ['-hide_banner', '-y', '-v', 'error', '-threads', 2, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{p.W}x{p.H}', '-r', p.fps, '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-threads', 2, '-preset', 'veryfast' if o.draft or p.W < 1000 else 'medium', '-crf', 26 if o.draft else 15, '-video_track_timescale', 90000, tmp])], stdin=subprocess.PIPE)
        try:
            for i in range(a, b): e.stdin.write(R.frame(i / p.fps).tobytes())
            e.stdin.close()
        except BrokenPipeError: pass
        if e.wait(): die('a piece of the video could not be written')
        os.replace(tmp, o.out); return
    t0 = time.time(); os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True); d = os.path.splitext(o.out)[0] + '.pieces'; n = int(round(p.dur * p.fps)); P = pieces(p)
    key = hashlib.sha1(json.dumps([p.p, p.st, p.W, [os.path.getmtime(f) for f in sorted(glob.glob(os.path.join(HERE, '*.py')))], [os.path.getmtime(p.f(v)) for v in [p.p.get('voice'), p.p.get('words')] + [y['src'] for x in p.shots for y in [x] + x.get('layers', []) if y.get('src') not in (None, 'voice')] if v]], sort_keys=True, default=str).encode()).hexdigest()
    if not (os.path.exists(os.path.join(d, 'key')) and open(os.path.join(d, 'key')).read() == key):   # the plan changed: start over
        for f in glob.glob(os.path.join(d, '*.mp4')): os.remove(f)
        os.makedirs(d, exist_ok=True); open(os.path.join(d, 'key'), 'w').write(key)
    if not find_faces(p, o.seconds): print('NOT FINISHED (0%). Run the same command again to carry on.'); return
    todo = [(k, a, b) for k, (a, b) in enumerate(P) if not os.path.exists(os.path.join(d, f'{k:04d}.mp4'))]; todo.sort(key=lambda v: v[1] - v[2]); live = []; jobs = o.jobs or room(); env = dict(os.environ, OMP_NUM_THREADS='1', REEL_THREADS='1')
    print(f'{p.dur:.0f} s of video in {len(P)} pieces, {jobs} at a time' + (f', {len(P) - len(todo)} already done' if len(todo) < len(P) else ''), flush=True)
    try:
        while todo or live:
            while todo and len(live) < jobs and not (o.seconds and time.time() - t0 > o.seconds):
                k, a, b = todo.pop(0); live.append((subprocess.Popen([sys.executable, os.path.abspath(__file__), 'render', o.plan, '--out', os.path.join(d, f'{k:04d}.mp4'), '--piece', f'{a}-{b}'] + (['--draft'] if o.draft else []), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE), k))
            for w in live[:]:
                if w[0].poll() is None: continue
                live.remove(w)
                if w[0].returncode: die(w[0].stderr.read().decode(errors='replace').strip()[-600:] or 'a piece of the video failed')
                done = sum(b - a for k, (a, b) in enumerate(P) if os.path.exists(os.path.join(d, f'{k:04d}.mp4'))); print(f'  {done / n:.0%}', flush=True)
            if not live and todo and o.seconds and time.time() - t0 > o.seconds: print(f'NOT FINISHED ({done / n:.0%}). Run the same command again to carry on.'); return
            time.sleep(.1)
    finally:
        for w in live: w[0].kill()
    wav = os.path.join(d, 'mix.wav'); mix(p, wav); lst = os.path.join(d, 'list.txt'); open(lst, 'w').write(''.join(f"file '{k:04d}.mp4'\n" for k in range(len(P))))
    run(['-v', 'error', '-f', 'concat', '-safe', 0, '-i', lst, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', f"loudnorm=I={p.st['mix']['lufs']}:TP=-1.5:LRA=11", '-ar', SR, '-ac', 2, '-c:a', 'aac', '-b:a', '256k', '-t', f'{n / p.fps:.4f}', '-movflags', '+faststart', o.out])
    for f in glob.glob(os.path.join(d, '*.mp4')) + [wav, lst, os.path.join(d, 'key')]: os.remove(f)
    try: os.rmdir(d)
    except OSError: pass
    print(f'{o.out}: {n / p.fps:.1f} s, {p.W}x{p.H}, {p.fps} fps, made in {time.time() - t0:.0f} s')

# ---------- study a reference
def cmd_study(o):
    os.makedirs(o.out, exist_ok=True); src = o.file
    if src.startswith('http'):
        src = os.path.join(o.out, 'reference.mp4'); a = [sys.executable, '-m', 'yt_dlp', '--no-playlist', '-f', 'bv*[height<=1920]+ba/b', '--merge-output-format', 'mp4', '-o', src]
        if shutil.which('node'): a += ['--js-runtimes', 'node']
        if subprocess.run(a + [o.file]).returncode or not os.path.exists(src): die('that link would not download. Save the video and give me the file.')
    m = meta(src); a, b = o.start, min(o.end or m['dur'], m['dur']); c = cv2.VideoCapture(sdr(src)); c.set(cv2.CAP_PROP_POS_MSEC, a * 1000); prev = None; cuts = []; px = []; i = 0
    small = (96, 170) if m['h'] > m['w'] else (170, 96); tw = 216 if m['h'] > m['w'] else 384; th = int(tw * m['h'] / m['w']); tiles = []; nxt = a
    while True:
        ok, f = c.read(); t = a + i / m['fps']; i += 1
        if not ok or t >= b: break
        g = cv2.resize(f, small, interpolation=cv2.INTER_AREA); h = cv2.cvtColor(g, cv2.COLOR_BGR2HSV).astype(int)
        if prev is not None and np.abs(h - prev).mean() > o.threshold and (not cuts or t - cuts[-1] > .1): cuts.append(round(t, 2))
        prev = h
        if t >= nxt - 1e-6:
            nxt += 1 / o.fps; px.append(g[::3, ::3].reshape(-1, 3)); s = cv2.resize(f, (tw, th), interpolation=cv2.INTER_AREA); cv2.putText(s, f'{t:.2f}', (6, 22), 0, .6, (0, 0, 0), 4); cv2.putText(s, f'{t:.2f}', (6, 22), 0, .6, (0, 255, 255), 1); tiles.append(s)
    cols = 8 if m['h'] > m['w'] else 5; per = cols * 4; tag = f'{a:g}-{b:g}s_{o.fps:g}fps'
    for k in range(0, len(tiles), per):
        pg = tiles[k:k + per]; sh = np.full((math.ceil(len(pg) / cols) * (th + 6), cols * (tw + 6), 3), 255, np.uint8)
        for j, s in enumerate(pg): y, x = j // cols * (th + 6), j % cols * (tw + 6); sh[y:y + th, x:x + tw] = s
        cv2.imwrite(os.path.join(o.out, f'sheet_{tag}_{k // per + 1:02d}.jpg'), sh)
    P = np.concatenate(px).astype(np.float32); P = P[np.random.default_rng(0).choice(len(P), min(40000, len(P)), replace=False)]
    _, lab, cen = cv2.kmeans(P, 10, None, (3, 30, 1), 2, cv2.KMEANS_PP_CENTERS); share = np.bincount(lab.ravel(), minlength=10) / len(P)
    col = [('#%02X%02X%02X' % tuple(int(v) for v in cen[k][::-1]), round(float(share[k]) * 100, 1)) for k in np.argsort(-share)]; d = b - a
    r = dict(file=src, size=[m['w'], m['h']], fps=round(m['fps'], 2), studied=[a, round(b, 2)], cuts=cuts, cuts_per_minute=round(len(cuts) / d * 60, 1), average_shot=round(d / (len(cuts) + 1), 2), colours=col)
    json.dump(r, open(os.path.join(o.out, f'study_{tag}.json'), 'w'), indent=1); print(json.dumps(r)); print(f'{math.ceil(len(tiles) / per)} sheets in {o.out}')

def cmd_learn(o):
    """does the measuring; the eye work (type, colours, moves) is for whoever reads the sheets"""
    n = clean_name(o.name); d = os.path.join(MINE, n); work = o.out or os.path.join(os.path.expanduser('~'), '.reel-editor', 'study', n)
    if n in style_dirs() and not o.force: die(f"there is already a style '{n}'. Pick another name, or --force to start it over.")
    R = []
    for i, f in enumerate(o.files, 1):
        w = os.path.join(work, f'ref{i}'); print(f'\n== video {i} of {len(o.files)}', flush=True)
        cmd_study(argparse.Namespace(file=f, out=w, start=0, end=o.max, fps=2, threshold=22)); src = os.path.join(w, 'reference.mp4') if f.startswith('http') else f
        r = load(max(glob.glob(os.path.join(w, 'study_*.json')), key=os.path.getmtime)); W, _ = hear(src, lang=o.lang); W = [x for x in W if x['a'] < r['studied'][1]]; json.dump(W, open(os.path.join(w, 'words.json'), 'w', encoding='utf8'), ensure_ascii=False)
        gaps = sorted(b['a'] - a['b'] for a, b in zip(W, W[1:])); talk = sum(x['b'] - x['a'] for x in W) + sum(g for g in gaps if g < 1)
        r.update(words=len(W), words_per_minute=round(len(W) / talk * 60) if talk > 1 else 0, longest_usual_pause=round(gaps[int(len(gaps) * .95)], 2) if len(gaps) > 5 else None); R.append(r)
        c = cv2.VideoCapture(src); T = [x['a'] + .15 for x in W[::max(1, len(W) // 7)]][:8] or list(np.linspace(.5, r['studied'][1] - .5, 8)); os.makedirs(os.path.join(w, 'full'), exist_ok=True)
        for t in T:
            c.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = c.read()
            if ok: cv2.imwrite(os.path.join(w, 'full', f'{t:06.2f}.jpg'), fr)
        c.release(); print('said: ' + ' '.join(x['w'] for x in W))
    st = load(os.path.join(BUILTIN, 'quiet-tech', 'style.json')); fps = min((24, 25, 30), key=lambda v: abs(v - (np.median([r['fps'] for r in R]) if np.median([r['fps'] for r in R]) < 45 else 30)))
    ps = [r['longest_usual_pause'] for r in R if r['longest_usual_pause'] is not None]
    [st.pop(k, None) for k in ('number', 'also')]; st.update(name=o.name, fps=fps, unfinished='pace and pauses are measured, but type, colours and moves are still copied from Quiet Tech. Read the sheets, set them, then delete this line.'); st['for'] = 'fill in: what kind of video this suits'
    st['cut']['max_pause'] = round(min(.6, max(.12, float(np.median(ps)))), 2) if ps else .32; st['grade']['strength'] = 0; [st['grade'].pop(k, None) for k in ('vignette', 'bloom')]; st.pop('look', None); lk = [m for m in (footage_look(r['file'], r['studied'][1]) for r in R) if m]
    if lk: st['look'] = dict(k=.55, **COLOUR.blend(lk)); st['look'].pop('skin')
    st['measured'] = [{k: r[k] for k in ('cuts_per_minute', 'average_shot', 'words_per_minute', 'longest_usual_pause', 'fps', 'colours')} for r in R]
    os.makedirs(os.path.join(d, 'fonts'), exist_ok=True); json.dump(st, open(os.path.join(d, 'style.json'), 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    print(f'\nStarted style {n}: {d}\nSheets, full-size stills and words: {work}\nNext: references/copy-a-style.md, step 2')
def cmd_font(o):
    D = style_dirs(); o.style = find_style(o.style)
    if o.style not in D: die(f"no style '{o.style}'")
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'curl/8'}), timeout=40).read()
    try: css = get('https://fonts.googleapis.com/css2?family=' + urllib.parse.quote_plus(o.family) + (f':ital,wght@1,{o.weight}' if o.italic else f':wght@{o.weight}')).decode(); u = re.search(r'url\((https://fonts\.gstatic\.com/[^)]+\.ttf)\)', css); data = get(u.group(1))
    except Exception as e: die(f'Google Fonts did not give "{o.family}" in weight {o.weight} ({e}). Check the spelling, or try 400 or 700.')
    n = re.sub(r'\W', '', o.family) + f'-{o.weight}' + ('i' if o.italic else ''); d = os.path.join(D[o.style], 'fonts'); os.makedirs(d, exist_ok=True); p = os.path.join(d, n + '.ttf'); open(p, 'wb').write(data)
    ImageFont.truetype(p, 20); print(f'"font": "{n}"  ({o.family}, from Google Fonts, free to use)')
KIND = ('.json', '.md', '.ttf', '.otf', '.txt')
def cmd_share(o):
    D = style_dirs(); o.style = find_style(o.style)
    if o.style not in D: die(f"no style '{o.style}'. There is: " + ', '.join(D))
    out = o.out or o.style + '.zip'; d = D[o.style]
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(glob.glob(os.path.join(d, '**', '*'), recursive=True)):
            if os.path.isfile(f) and f.lower().endswith(KIND): z.write(f, o.style + '/' + os.path.relpath(f, d).replace('\\', '/'))
    print(f'{out}: send it to anyone who has this skill. They say "add this style".')
def cmd_add(o):
    try: z = zipfile.ZipFile(o.zip)
    except (OSError, zipfile.BadZipFile): die(f'{o.zip} is not a style zip')
    F = [i for i in z.infolist() if not i.is_dir() and '__MACOSX' not in i.filename]; top = {i.filename.split('/')[0] for i in F}
    if len(top) != 1 or not any(i.filename.count('/') == 1 and i.filename.endswith('/style.json') for i in F): die('this zip is not a style made with "share"')
    n = clean_name(top.pop()); d = os.path.join(MINE, n)
    if n in style_dirs() and not o.force: die(f"you already have a style '{n}'. --force replaces it if it is one of yours.")
    if sum(i.file_size for i in F) > 60e6: die('this zip is far too big for a style')
    try: json.loads(z.read(next(i for i in F if i.filename.count('/') == 1 and i.filename.endswith('/style.json'))))
    except ValueError: die('the style.json in this zip is broken')
    for i in F:                                            # only numbers, notes and fonts, and only inside the style's folder
        rel = i.filename.split('/')[1:]
        if not i.filename.lower().endswith(KIND) or any(x in ('', '.', '..') or '\\' in x or ':' in x for x in rel): print('left out ' + i.filename); continue
        p = os.path.join(d, *rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(z.read(i))
    print(f'Added. Use it with: style {n}')

def is_pic(f): return f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))
def sources(p):
    """each recording in the plan and the moments of it that are used"""
    T = {}
    for x in p.shots:
        for y in [x] + x.get('layers', []):
            if 'src' in y: m = [x['at'] + (x['end'] - x['at']) * k for k in (.2, .7)]; T.setdefault(y['src'], []).extend([p.src_time(q) for q in m] if y['src'] == 'voice' else [y.get('in', 0) + (q - x['at']) * y.get('speed', 1) for q in m])
    return T
def stills(p, src, ts, n):
    f = p.f(p.p['voice'] if src == 'voice' else src)
    if is_pic(f): return [Still(f).fr]
    R = Reader(f, None); ts = sorted(ts); F = [R.at(t).copy() for t in ts[::max(1, math.ceil(len(ts) / n))][:n]]; R.c.release(); return F
def gauge(F, c):
    """what the corrected picture is like, in numbers"""
    lut = colour_lut(c); hz = c.get('haze', 0); air = (lambda f: SKIN.haze(f, hz)) if hz else (lambda f: f); return dict(COLOUR.measure([apply_grade(air(cv2.resize(f, None, fx=min(1, 640 / max(f.shape[:2])), fy=min(1, 640 / max(f.shape[:2])), interpolation=cv2.INTER_AREA)), *lut) for f in F], face) or dict(screen=True), colour=c)
def settle(path, raw):
    """measures recordings that are new, or whose correction changed"""
    p = Plan(path); D = raw.get('colour', {}); M = raw.setdefault('measured', {}); new = 0
    for src, ts in sources(p).items():
        if M.get(src, {}).get('colour') != D.get(src, {}): M[src] = gauge(stills(p, src, ts, 8), D.get(src, {})); new = 1
    if new: json.dump(raw, open(path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
def footage_look(f, end):
    """the look of a reference video, from its talking shots when there are enough of them"""
    R = Reader(f, None); F = [R.at(t).copy() for t in np.linspace(.5, max(.6, end - .5), 32)]; R.c.release(); F = [f for f in F if not COLOUR.flat(f)]; T = [f for f in F if (lambda q: q and q[2] - q[0] > .12)(face(f))]; return COLOUR.measure(T if len(T) > 5 else F, face)
def look_of(f):
    """the look of a picture or video somebody likes, as numbers"""
    if not os.path.exists(f): die(f'cannot find {f}')
    if is_pic(f): F = [Still(f).fr]
    else: d = meta(f)['dur']; R = Reader(f, None); F = [R.at(t).copy() for t in np.linspace(d * .05, d * .95, 24)]
    return COLOUR.measure(F, face) or die(f'{f}: nothing filmed in colour in there to learn from')
def cmd_colour(o):
    """three rows for every recording: as filmed, corrected, with the look. Judge by eye"""
    raw = load(o.plan); p = Plan(o.plan); out = os.path.join(p.dir, 'colour'); os.makedirs(out, exist_ok=True); D = raw.setdefault('colour', {}); M = raw.setdefault('measured', {}); T = sources(p); F = {k: stills(p, k, ts, 8) for k, ts in T.items()}
    if o.like: raw['look'] = dict(COLOUR.blend([look_of(f) for f in o.like]), k=.6); print('look taken from ' + ', '.join(map(os.path.basename, o.like)) + ' (numbers only)')
    for src in T:
        if o.auto and src not in D and not is_pic(p.f(src)): D[src] = {} if np.mean([COLOUR.flat(f) for f in F[src]]) > .5 else suggest_colour(F[src])
        M[src] = gauge(F[src], D.get(src, {}))
    json.dump(raw, open(o.plan, 'w', encoding='utf8'), ensure_ascii=False, indent=1); R = Renderer(Plan(o.plan))
    for n, src in enumerate(T):
        x = dict(src=src); tidy = (lambda f: f) if is_pic(p.f(src)) else (lambda f: R.clean(x, f)); f3 = F[src][::max(1, len(F[src]) // 4)][:4]; rows = []
        for fn in (lambda f: f, lambda f: R.correct(x, tidy(f)), lambda f: R.look(x, R.correct(x, tidy(f)))[0]): rows.append(np.hstack([cv2.resize(np.ascontiguousarray(fn(f)), (int(480 * f.shape[1] / f.shape[0]), 480), interpolation=cv2.INTER_AREA) for f in f3]))
        f = os.path.join(out, f'{n + 1:02d}_' + re.sub(r'\W+', '_', os.path.splitext(os.path.basename(src))[0]) + '.jpg'); cv2.imwrite(f, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 93])
        print(f'{src}: {json.dumps(D.get(src, {}))}' + ('  (a screen or graphic: left alone)' if M[src].get('screen') else '') + f'\n  as filmed / corrected / with the look: {f}')
    print('written into the plan')
PARTS = ('raw', 'broll', 'photos', 'brand', 'finished')
def cmd_person(o):
    d = os.path.join(o.folder, re.sub(r'[\\/:*?"<>|]+', '', o.name).strip() or die('give the person a name'))
    for k in PARTS: os.makedirs(os.path.join(d, k), exist_ok=True)
    n = os.path.join(d, 'notes.md')
    if not os.path.exists(n): open(n, 'w', encoding='utf8').write(f'# {o.name}\n\n- Style:\n- Talks about:\n- Names and words to spell right:\n- Colours, fonts, logo (files in brand/):\n- Usual ending / call to action:\n- Never:\n\n## Rules they approved\n\n## Ideas waiting for a yes\n')
    print(d)
def cmd_library(o): CHOOSE.look_through(o.folder)
def cmd_match(o):
    p = Plan(o.plan); bad = CHOOSE.match(p, p.words0)
    for hard, t in bad: print(('MATCH: ' if hard else 'CHECK: ') + t)
    if not bad: print('every clip has its place')
def cmd_try(o): CHOOSE.try_styles(o)
YOU = os.path.join(os.path.dirname(MINE), 'you.json')
def usual():
    try: return json.load(open(YOU, encoding='utf8')).get('style')
    except (OSError, ValueError): return None
def cmd_usual(o):
    if o.style: n = find_style(o.style); style_of(n); os.makedirs(os.path.dirname(YOU), exist_ok=True); json.dump(dict(style=n), open(YOU, 'w', encoding='utf8'))
    print(f'usual style: {style_of(usual())["name"]}' if usual() in style_dirs() else 'no usual style yet: let them try the styles on their first video')
def cmd_get(o):
    """a file from a shared link (Google Drive, Dropbox, a direct link), byte for byte"""
    u = o.link; os.makedirs(o.out, exist_ok=True); m = re.search(r'(?:/d/|[?&]id=)([\w-]{20,})', u)
    if 'drive.google.com/drive' in u: die('that is a folder link. Share the link of each video, or connect Google Drive to Claude.')
    if m and 'google.com' in u: u = f'https://drive.usercontent.google.com/download?id={m.group(1)}&export=download&confirm=t'
    elif 'dropbox.com' in u: u = re.sub(r'([?&])dl=0', r'\1dl=1', u)
    try: q = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60)
    except Exception as e: die(f'the link did not open ({e}). Is it set to "Anyone with the link"?')
    if 'text/html' in q.headers.get('Content-Type', ''): die('the link gave a web page, not the file. In Drive: Share, General access, "Anyone with the link". A very popular file can also be over its daily limit.')
    n = q.headers.get_filename() or os.path.basename(urllib.parse.urlparse(u).path) or 'video.mp4'; n = re.sub(r'[\\/:*?"<>|]+', '_', os.path.basename(n)).lstrip('.') or 'video.mp4'; f = os.path.join(o.out, n); i = 1
    while os.path.exists(f): f = os.path.join(o.out, f'{i}_{n}'); i += 1
    want = int(q.headers.get('Content-Length') or 0)
    with open(f, 'wb') as w: shutil.copyfileobj(q, w, 1 << 20)
    if want and os.path.getsize(f) != want: os.remove(f); die('the download was cut short. Try again.')
    print(f'{f}  ({os.path.getsize(f) / 1e6:.1f} MB)')
    if f.lower().endswith(('.mp4', '.mov', '.m4v', '.webm')): warn_quality(f)

def cmd_check(o):
    import importlib.util as U; font('Poppins-Medium', 20); subject(np.zeros((64, 64, 3), np.uint8)); print('ok  pictures, fonts, cut-out, ffmpeg' + ('' if hasattr(cv2, 'FaceDetectorYN') else ' (old OpenCV: captions will not step off faces by themselves, so set y by hand)'))
    if b'libx264' not in subprocess.run([FF, '-hide_banner', '-encoders'], capture_output=True).stdout: die('this ffmpeg cannot write MP4 (no libx264). Run: pip install imageio-ffmpeg')
    print('ok  speech to text' if U.find_spec('faster_whisper') else 'ok  speech to text, built in, no internet needed (English)' if EARS.ready() and EARS.unpack() else 'no  speech to text. Works without it: "words captions.srt", or "words <video> --script <text>" ' + ('(exact)' if U.find_spec('pocketsphinx') else '(rough: pip install pocketsphinx makes it exact)'))
    print('ok  video links' if U.find_spec('yt_dlp') else 'no  video links. Ask for the file'); print(f'ok  {room()} pieces at a time')

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf8')
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); S = P.add_subparsers(dest='cmd', required=True)
    S.add_parser('check'); S.add_parser('styles')
    q = S.add_parser('colour'); q.add_argument('plan'); q.add_argument('--auto', action='store_true'); q.add_argument('--like', nargs='+', help='a picture or video whose colours to match')
    q = S.add_parser('match'); q.add_argument('plan')
    q = S.add_parser('try'); q.add_argument('plan'); q.add_argument('--out'); q.add_argument('--from', dest='start', type=float, default=0); q.add_argument('--to', dest='end', type=float); q.add_argument('--long', type=float, default=7); q.add_argument('--key', help='the words that matter in it, e.g. money,lost'); q.add_argument('--styles', help='e.g. 1,5,8. Default: all'); q.add_argument('--seconds', type=float, help='stop after about this long; the same command carries on')
    q = S.add_parser('usual'); q.add_argument('style', nargs='?')
    q = S.add_parser('person'); q.add_argument('name'); q.add_argument('--folder', default='people')
    q = S.add_parser('library'); q.add_argument('folder')
    q = S.add_parser('get'); q.add_argument('link'); q.add_argument('--out', default='.')
    q = S.add_parser('words'); q.add_argument('file'); q.add_argument('--out', default='words.json'); q.add_argument('--model', default='small'); q.add_argument('--script', help='what is said, as text or a text file, when the speech model cannot be downloaded'); q.add_argument('--lang', default='en', help='en, yo, fr... or auto')
    q = S.add_parser('draft'); q.add_argument('words'); q.add_argument('--voice', required=True); q.add_argument('--style', required=True); q.add_argument('--out', default='plan.json'); q.add_argument('--drop', help='word numbers to leave out, e.g. 0-6,20-31'); q.add_argument('--force', action='store_true')
    q = S.add_parser('script'); q.add_argument('plan')
    q = S.add_parser('preview'); q.add_argument('plan'); q.add_argument('--at'); q.add_argument('--every', type=float); q.add_argument('--out')
    q = S.add_parser('render'); q.add_argument('plan'); q.add_argument('--out', required=True); q.add_argument('--draft', action='store_true'); q.add_argument('--jobs', type=int, help='pieces at once'); q.add_argument('--seconds', type=float, help='stop after this long; the same command carries on'); q.add_argument('--piece', help=argparse.SUPPRESS)
    q = S.add_parser('study'); q.add_argument('file'); q.add_argument('--out', required=True); q.add_argument('--from', dest='start', type=float, default=0); q.add_argument('--to', dest='end', type=float); q.add_argument('--fps', type=float, default=2); q.add_argument('--threshold', type=float, default=22)
    q = S.add_parser('learn'); q.add_argument('files', nargs='+'); q.add_argument('--name', required=True); q.add_argument('--out'); q.add_argument('--lang', default='en'); q.add_argument('--max', type=float, default=90, help='seconds of each video to study'); q.add_argument('--force', action='store_true')
    q = S.add_parser('font'); q.add_argument('family'); q.add_argument('--weight', type=int, default=700); q.add_argument('--italic', action='store_true'); q.add_argument('--style', required=True)
    q = S.add_parser('share'); q.add_argument('style'); q.add_argument('--out')
    q = S.add_parser('add'); q.add_argument('zip'); q.add_argument('--force', action='store_true')
    CHOOSE.H.update(globals()); o = P.parse_args(); PATIENCE = getattr(o, 'seconds', None); globals()['cmd_' + o.cmd](o)
