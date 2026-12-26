# Picture quality and colour

Order: good file, then correction, then (maybe) a look. A look on an uncorrected picture is what makes videos seem cheap.

## 1. The file

- `reel.py get "<link>" --out raw/` fetches a Google Drive, Dropbox or direct link untouched. The link must be open to anyone with it. If Google Drive is connected to this Claude, private files work too.
- The person sends **the original from the phone**. WhatsApp, Telegram photos/videos and chat uploads can shrink it. On iPhone: Drive app, +, Upload. "HD" in WhatsApp is still compressed.
- Filming: 1080p at 30 fps, or 4K if there is space (4K allows zooming in without going soft). Clean lens, light on the face.
- `draft` and `get` print size, fps and Mbps. If they print `QUALITY:`, tell the person before editing and ask for the original once. Lost detail can't be put back. Say so plainly, then do the best with what there is.
- Never make an in-between copy of the video. Point the plan at the original. Cleaned sound goes in its own file: `"voice_sound": "clean.wav"` (same length and timing as the recording).
- HDR phone video is converted by itself, once. Compare the first still with how it looks on their phone.
- Small footage (720p): keep `zoom` at 1.1 or less. A framed layout hides softness.

## 2. Correction

`reel.py colour plan.json --auto` measures each clip, writes gentle starting values into the plan, and saves a picture for each with three rows: **as filmed, corrected, with the look. Open them.** Then adjust and run it again without `--auto`:

```json
"colour": {"voice": {"exposure": 0.2, "warmth": -0.1, "shadows": 0.06, "contrast": 0.1}, "clips/desk.mp4": {"warmth": 0.08}}
```

| Setting | Does | Usual range |
|---|---|---|
| `exposure` | brighter or darker, in stops | -0.4 to 0.5 |
| `whites` / `blacks` | cuts off the unused top or bottom, removes grey haze | 0 to 0.12 |
| `shadows` | opens a dark face, blacks stay black | 0 to 0.15 |
| `contrast` | depth | 0.05 to 0.2 |
| `warmth` / `tint` | minus is cooler / minus is greener | -0.2 to 0.2 |
| `sat` | colour strength | -0.1 to 0.15 |
| `haze` | clears the milky glow of a smudged lens or low sun, and sharpens soft footage a little | 0.4 to 0.8 when there is haze, otherwise leave it out |
| `face` | evens the light and colour on the face, softens blemishes and shine | 0.4 to 0.6 light, 0.7 to 0.85 clear |

A shot can have its own `colour`. Judge in this order: is the black of the hair and clothes really black; does something white look white; does the skin look like that person. **Don't lighten anyone's skin**: light the face with `shadows` only until the eyes are clear. All clips should look like the same day.

### Haze

Signs: a glow around white things, grey instead of black, everything a bit milky, often outdoors against the light. `"haze": 0.7`, then `colour plan.json` (without `--auto`) and compare the rows. A clean picture doesn't need it: it only gets harder. Lower `blacks` when you use it, both do some of the same job. Tell them to wipe the lens next time.

### Faces

- **When:** they ask ("make the face nicer", "grade the face", "retouch"), or hard sun leaves half the face dark, orange or shiny. Otherwise offer it in one line and leave it off. Always tell them when it is on.
- **How far:** start at 0.5. A friend should say "good light", not "filter".
- **What it does:** evens patchy light and colour towards **that person's own** middle tone (measured from their recording), calms spots, shine and bright eyelids, clears the eyes a little. **What it never does:** lighten or recolour skin, change the shape of a face, or take away pores, beards, moles or glasses. Don't promise those.
- It follows the biggest face and fades out when somebody turns to the side or is far away. It works in b-roll too (`"clips/me.mp4": {"face": 0.5}`).
- **Check** close up (`preview --at` on 3 or 4 moments, one with a turned head): eyes sharp, beard dark, no patch at the hairline, no colour on the wall beside the face.
- The first time, it follows the face through the recording once. Rendering takes longer than without.

## 3. The look

Each built-in style carries a `look`: numbers measured from the videos it was learned from (49 in all). How deep the darks are, how bright the brights, which tint sits in the darks, the middle and the brights, how strong the colours are. The program measures the person's own footage the same way and moves it towards that. So the same style is adjusted differently for a dark room and for a sunny car.

- **Strength:** `grade` in the plan or on one shot, 0 to 1. Leave it out for the style's own (0.45 to 0.75). 0 is off.
- **Built in:** blacks never go up (that is what looks foggy), skin is not lightened and keeps its colour, white stays white. Skin is found by colour, so wood, sand and beige walls move less too.
- **B-roll** gets the same look, more gently in the light, so everything feels like one day. Screens and graphics are left alone.
- **A look they love:** `colour plan.json --auto --like still1.jpg still2.jpg` (or a video). A film still, a photo, another creator's reel. Several stills beat one; use ones with the same kind of scene as theirs. Only numbers are kept. To keep it for good, copy `look` from the plan into their own style.
- **A `.cube` file** from another app or a colour skill: `"lut": "warm.cube"` in the plan; `grade` sets how much. It replaces the style's look. Skin follows it only a little, on purpose.
- It changes colour, not light. A bright day can become a darker, cooler day, not a night.

## 4. Light on a scene

When big words, pages and effects come in, the person should still lead, and look as if they belong there. On a shot, or for the whole plan:

```json
{"at": 4.2, "src": "voice", "light": {"back": 0.4, "key": 0.4, "rim": 0.4, "color": "#FFC46E"}}
```

- `back`: the background gets deeper and richer, so the person and the words stand out. `key`: a soft warm light on the face. `rim`: coloured light on the shoulders, in `color`; take the colour of the page, sign or graphic next to them. All 0 to 1; 0.3 to 0.5 is plenty. `at`: seconds into the shot when it fades in (leave it out: from the first frame).
- `"bursts": [{"at": 2.4, "color": "#FFECC8", "k": 0.15}]` in the plan: a quick wash of light on one strong word or drop. One or two in a video.
- Start it on the shot where the extras start, not from the first second: the change is what people feel.
- It needs one clear person in the picture. If the edge of the background flickers around moving hands, lower `back`.
- `key` makes the face a little brighter, as a lamp would. 0.3 or less on someone who is already well lit.

## 5. Judging the look

Cover the captions, compare the last two rows. Is the face still that person? Is the black still black? Does it feel like the style? If someone says it looks blurry, foggy or filtered: `grade` 0.3 or 0, check `blacks`, and compare a still with the original side by side.
