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

`reel.py colour plan.json --auto` measures each clip, writes gentle starting values into the plan, and saves before/after pictures. **Open them.** Then adjust and run it again without `--auto`:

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

`grade` (0 to 1) is the style's look, on top. 0 is off. If someone says it looks blurry, foggy or filtered: set `grade` to 0, check `blacks`, and compare a still with the original side by side.
