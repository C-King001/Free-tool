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

A shot can have its own `colour`. Judge in this order: is the black of the hair and clothes really black; does something white look white; does the skin look like that person. **Don't lighten anyone's skin**: light the face with `shadows` only until the eyes are clear. All clips should look like the same day.

## 3. The look

Each built-in style carries a `look`: numbers measured from the videos it was learned from (49 in all). How deep the darks are, how bright the brights, which tint sits in the darks, the middle and the brights, how strong the colours are. The program measures the person's own footage the same way and moves it towards that. So the same style is adjusted differently for a dark room and for a sunny car.

- **Strength:** `grade` in the plan or on one shot, 0 to 1. Leave it out for the style's own (0.45 to 0.75). 0 is off.
- **Built in:** blacks never go up (that is what looks foggy), skin is not lightened and keeps its colour, white stays white. Skin is found by colour, so wood, sand and beige walls move less too.
- **B-roll** gets the same look, more gently in the light, so everything feels like one day. Screens and graphics are left alone.
- **A look they love:** `colour plan.json --auto --like still1.jpg still2.jpg` (or a video). A film still, a photo, another creator's reel. Several stills beat one; use ones with the same kind of scene as theirs. Only numbers are kept. To keep it for good, copy `look` from the plan into their own style.
- **A `.cube` file** from another app or a colour skill: `"lut": "warm.cube"` in the plan; `grade` sets how much. It replaces the style's look. Skin follows it only a little, on purpose.
- It changes colour, not light. A bright day can become a darker, cooler day, not a night.

Judge it like this: cover the captions, compare the last two rows. Is the face still that person? Is the black still black? Does it feel like the style? If someone says it looks blurry, foggy or filtered: `grade` 0.3 or 0, check `blacks`, and compare a still with the original side by side.
