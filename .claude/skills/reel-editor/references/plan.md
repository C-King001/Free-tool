# plan.json

Paths are relative to the plan. **Every `at` and `to` is in seconds on the final timeline** (`reel.py script plan.json` prints them). Positions `x`, `y`, `cx`, `cy` go from 0 to 1.

```json
{
 "style": "big-idea", "voice": "voice.mp4", "words": "words.json",
 "segments": [[0.4, 6.2], [9.1, 14.0]],
 "fix": {"sunoff": "Sonoff"}, "keep_case": ["WhatsApp", "3D"],
 "tail": 0.5, "music": {"src": "music.mp3", "in": 12, "gain": 0},
 "shots": [
  {"at": 0, "src": "voice", "move": "push", "caption_y": 0.3},
  {"at": 4.1, "card": "number", "number": 1, "text": "Smart\nLock", "text_at": 0.4},
  {"at": 5.6, "src": "lock.mp4", "in": 3.2, "cx": 0.4, "caption_y": 0.4},
  {"at": 30, "card": "cta", "beats": [{"at": 0, "small": "comment", "big": "\"Tech\"", "big_at": 0.4}, {"at": 1.3, "small": "and i will"}, {"at": 1.8, "small": "send it"}]}
 ],
 "titles": [{"at": 6.0, "to": 9.0, "y": 0.3, "lines": [{"text": "Smart"}, {"text": "Lock"}]}],
 "flashes": [{"at": 5.6, "to": 5.75}],
 "popups": [{"at": 12, "to": 14, "title": "Sister", "body": "Is it you at the door?", "y": 0.2, "rot": -4}],
 "sfx": [{"name": "whoosh", "at": 4.1}, {"name": "notify", "at": 12, "gain": -3}]
}
```

- **segments:** pieces of the *recording* to keep, in its own seconds. `draft` writes them. Changing them moves everything after, so settle the cut before placing things.
- **fix:** wrong word to right word, one word each (`""` hides it from captions). **keep_case:** words that keep their capitals. **emphasis:** words that get the style's `emphasis_color`.
- **fits, why:** on every shot or layer that is a clip or photo: how it belongs (`exact`, `idea`, `mood`) and the reason. See [broll.md](broll.md). `"people": "ok"` once you have checked who is in it. `v`: 2 and `measured` are the program's own; leave them.
- **shots:** each lasts until the next one starts. Start a shot 1 or 2 frames (0.05 s) before its word.
  - `src`: a clip, a picture, or `"voice"` (the talking recording, always in sync). `in`: where to start in the clip.
  - `move`: `none`, `push` (slow in), `pull` (slow out), `punch` (fast zoom in; `move_at` seconds into the shot), `punch_out`.
  - `zoom`, `cx`, `cy` frame it; a wide clip is cropped to vertical, so set `cx` to keep the subject in. `fit: "contain"` shows a whole screen recording. `speed`, `blur` (about 16), `grade` (0 to 1).
  - `caption_y`, `caption_x`, `caption_color`, `captions: false`.
  - `enter`: how the shot arrives: `cut`, `fade`, `whip`, `slide` (old and new side by side, 1.2 s), `zoom`, `white` (`enter_s` sets the seconds). Not to be confused with `in`.
  - `keys`: the camera travels over the picture, best for screen recordings: `[{"at": 0, "cx": 0.2}, {"at": 2.4, "cx": 0.7, "cy": 0.4, "zoom": 1.5}]`. Seconds from the start of the shot; each move takes `s` seconds (0.35).
  - `"card": "blank"`: a plain page (`color`, cream by default) to put `layers` and titles on. Add `"captions": true` to keep captions.
  - `layers`: videos or pictures on top of the shot, for split screens, picture in picture, logos and screenshots: `[{"src": "screen.mp4", "in": 2, "box": [0, 0, 1, 0.5], "radius": 30, "at": 0.5, "to": 3, "enter": "pop"}]`. `box` is x, y, width, height from 0 to 1; `at` and `to` count from the start of the shot; `src` can be `"voice"`; `fit: "contain"` shows all of it; `enter` is `cut`, `fade`, `pop`, `up`. Split screen: one layer in the top half, `"voice"` in the bottom half. See-through PNGs work.
  - `frame`: the video in a window on a plain colour (see copy-a-style.md). For one shot, or for the whole plan.
  - In a card, `text_at`, `beats[].at` and `big_at` count from the start of the card.
  - `sound`: keep the clip's own sound, in dB (`0`, `-10`), for unboxings and hands-on shots. Normal speed only.
- **No voice at all** (unboxing, montage): leave out `voice`, `words` and `segments`, and set `"length"` in seconds.
- **titles:** lines are bold, or `"w": "light"`; each may set `size`, `color`, `font`, `stroke`. Also `in` (`cut`, `fade`, `flicker`, `type` (typed letter by letter, `cps` 32), `random` (letters fade in in random order), `blur`, `pop`, `up`), `out` (`cut`, `fade`, `blur`, `random`), `align: "left"` (then `x` is the left edge), `slant` (degrees), `track` (sticks to the scene), `behind` (the subject passes in front), `glow`, `opacity`. A line may also have its own `at` (seconds after the title starts, so each line lands on its word), `x` (words stepping down like stairs) and `space` (wide gaps between words, about 1). Without `to`, it stays until the shot ends.
- **flashes:** `detail` keeps dark print visible, `whole` flashes the full frame, `box: [x, y, w, h]` flashes only the object inside it, `glow: "#colour"` adds a coloured edge, `blink: true` makes it blink.
- **spots:** `[{"at": 3, "to": 5, "box": [0.1, 0.6, 0.8, 0.1], "dim": 0.55}]` darkens everything except the box, to point at a button.
- **popups:** a phone notification, or `{"kind": "search", "text": "random fade-in", "at": 4, "to": 6, "y": 0.3, "w": 0.52}` for a search bar that types.
- **sfx:** `whoosh click pop notify typing riser flash flicker`, or a file. A whoosh peaks and a riser ends at `at`. `len` in seconds, `gain` in dB.
- **music:** sits well under the voice; `gain` moves it.
- **light, bursts:** `"light": {"back": 0.4, "key": 0.4, "rim": 0.4, "color": "#FFC46E"}` on a shot or the plan, `"bursts": [{"at": 2.4}]`: see colour.md, part 4. `haze` and `face` (clear the glow, even the face) go in `colour`.
- **colour:** correction per recording, **look** and **lut:** see [colour.md](colour.md). **voice_sound:** a cleaned sound file used in place of the recording's own sound (same timing). **fps:** set by `draft` from the recording.
- **titles, extra:** `cursor: true` shows a typing cursor with `in: "type"`; a line's `box: {"color": "#FBF7A0", "pad": 0.2}` puts a strip behind it; `stars: [[x, y, size], ...]` and `star_color` add stars.
- **override:** change style numbers for this video only: `"override": {"caption": {"size": 52}}`. Card colour per card: `"color": "#..."`.
- **size:** `[1080, 1920]`; `[1080, 1350]` and `[1080, 1080]` also work.

## Moments: big words with small words

Styles 3 to 8 are built on these. Each style already knows its fonts, sizes, colours and moves; you choose the words.

```json
"moments": [
  {"at": 0.0, "to": 2.4, "text": "I became a\n*MANAGER*\nat 24", "y": 0.17},
  {"at": 9.1, "to": 11, "text": "that is\n*discipline*", "look": "strip"},
  {"at": 20, "to": 25, "look": "paragraph", "text": "You don't need more time. You need less noise.", "key": ["less", "noise"]}
]
```

- `*stars*` mark the big word; a new line is a new row. **Write what is really said:** each word appears when it is spoken. Leave `text` out and rows and key word are chosen for you (or name it in `key`, or in the plan's `emphasis`).
- `look`: one of the style's own looks (listed in its `style.md`). `behind: true`: the person stands in front. Without `y`, a behind word tucks itself just over the hair and other words keep off the face.
- Also: `x`, `y`, `align`, `color`, `font`, `size`, `small_size`, `small_color`, `width`, `box`, `glow`, `fill` (a list of colours that move through the letters), `in` (`cut`, `fade`, `rise`, `drop`, `pop`, `wipe`, `flicker`), `out` (`cut`, `fade`, `whip`).
- Captions pause during a moment. `takes: false` keeps them running.
- In Big Idea every line is a moment by itself; you only write the special ones.

## Pages, walls and drawings

- `"card": "blank"` with `pattern`: `plain`, `grid` (squared paper), `paper`, `spot` (soft light); `color`, `line`, `cells`. Put `layers`, `marks`, moments on it. `captions: true` keeps captions, with `caption_y`.
- `{"card": "wall", "clips": ["a.mp4", ...], "cols": 4, "pull_s": 1.2}` starts on one clip and pulls back to all of them. `from`: which clip.
- **marks:** drawn lines. `{"kind": "underline", "at": 3, "box": [0.3, 0.62, 0.4, 0.03], "color": "#FFE01B"}`. Kinds: `underline arc squiggle circle check cross line arrow` (`line` and `arrow` take `points: [[x, y], ...]`). `draw_s`, `w`, `glow`, `behind`. Stays until its shot ends, unless `to` is set.
- **popups**, two more: `{"kind": "badge", "number": 1, "text": "AUTO LIGHTING"}` and `{"kind": "pill", "text": "no code"}`.
- **layers**, more: `rot`, `border` with `border_color` (photo print), `shadow`, `float` (drifts), `behind` (the person passes in front), `enter: "blur"`, `exit: "fade"`.
- **shots**, more: `enter`: `leak` (warm light), `invert` (negative flash), `soft` (melts out of focus and back). `look`: `"bw"` or a colour to tint it. `caption: {...}` changes the captions for that shot.
- **Counting numbers:** a title line `{"count": [0, 300], "before": "$", "after": "k", "count_s": 1}`.
- `grade` in the plan or on a shot (0 to 1) turns the style's whole look up or down, dark corners and glow included.
