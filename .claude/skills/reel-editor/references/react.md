# "Watch this, then my opinion"

The person says "watch this", somebody else's clip plays with them beside it, and they come back to give their view or ask a question. `react.py` below means `PY S/scripts/react.py`.

## Steps

1. **Look at both videos** (`reel.py study <file> --out look/<name> --fps 1`). Note: where the clip really ends (cut before posters, end cards and "follow me"), whether it has its own captions, and where its name tag or logo sits.
2. **Words:** `reel.py words me.mp4 --out me.json`. Has the clip no captions on it? `reel.py words clip.mp4 --out clip.json` too, and set `"clip_words": "clip.json"`.
3. **Draft:** `react.py draft me.json --me me.mp4 --clip clip.mp4 --out react.json`. It cuts the pauses, takes the longest silence as the place where the clip goes, uses that silence to show them watching, and puts a short last sentence in big words.
   - It split in the wrong place, or they recorded without a pause: `--split 19` (number of the word where the opinion starts).
   - Mistakes and repeats: `--drop 3-5`. It sounds chopped: `--pause 0.8`.
   - They filmed themselves watching: `--listen reaction.mp4`. Best result, they stay beside it all the way.
4. **Fill in `react.json`** (below). Always set the clip's end, `crop`, `headline`, `key`.
5. **Look:** `react.py preview react.json`, then `--at` on anything doubtful. Check: is a name tag, logo or caption of the clip covered or cut off? Is a word spelled wrong (`fix`)? Is every face free?
6. **Render:** `react.py render react.json --out final.mp4`. In a chat app add `--seconds 40` and repeat the same line until it says the file is made.
7. **Hand over.** Ask them to listen where the voices change, and say what is under "Always tell them".

## react.json

```json
{"me": "me.mp4", "clip": "clip.mp4", "words": "me.json", "fps": 30,
 "headline": "Watch this, then\nanswer *one question*",
 "key": ["question", "standards"], "fix": {"too": "to?"},
 "crop": [0, 0, 0, 0.25],
 "colour": {"me": {"exposure": 0.06, "contrast": 0.1, "face": 0.5}, "clip": {}},
 "parts": [
  {"me": [[0.9, 2.5], [3.1, 5.9]]},
  {"clip": [0, 47.6], "beside": [{"in": 5.9, "at": 0, "for": 3.6}, {"in": 7.4, "at": -2.2}]},
  {"me": [[9.6, 10.8], [12.0, 14.2]]},
  {"me": [[21.1, 25.2]], "big": true}
 ]}
```

- **parts** play in order. `me`: pieces of their recording, in its own seconds. `clip`: from and to in the clip. Stop the clip to comment as often as they like: `clip`, `me`, `clip`, `me`.
- **big**: they move into a frame and the sentence builds above them, large. One short sentence or question, once, best as the very end.
- **beside**: when they are seen next to the clip. `in`: second in the recording; `at`: seconds after the clip starts, or before its end when negative; `for`: how long (left out: to the end of the clip or the recording). `src`: another recording. At the very start they shrink out of the full picture; at the very end they grow back into it. For the smoothest return, let it end where the next `me` begins (`in` = that second minus 2.2). Leave `beside` out and they are only seen before and after.
- **headline**: stays over the clip, for everybody who starts watching late. Two short lines; `*stars*` colour a word. Say what is coming, true to what they really say: "answer one question", "I disagree with *one thing*". A `clip` part can have its own.
- **crop**: how much of the clip to take off: left, top, right, bottom, 0 to 1. A tall clip fills the page better with about a quarter gone; take it where there is nothing (legs, floor), never a name, logo or caption.
- **key**: words that get the colour. **accent**, **page** (background), **font**: match them to the person's brand. **corner**: `left` when the clip's own text is bottom right. **caption_y**: 0 to 1. **whoosh**, **zooms**: `false` turns them off.
- **colour**: as in [colour.md](colour.md), `haze` and `face` included. Leave the clip's colours alone unless it is really bad.
- A wide clip goes on top with the person underneath. That layout looks empty without them, so ask for a recording of them watching.
- Loudness is matched by itself: a very quiet recording and a loud clip come out the same.

## Never

- Never loop, slow down or reuse talking footage to fake somebody watching. Too little silence: show them at the start and the end.
- Never cut the clip so the speaker seems to say something else. Whole thoughts only.
- Never crop out or cover whose clip it is.

## Always tell them

- It is somebody else's clip: tag the owner, ask when possible, and use only the part they talk about. A long clip with a few words around it can be taken down or muted; the more they add, the safer and the better.
- A clip saved from an app is small and looks softer than they do. Ask once for a better copy.
- If they only ask a question: one or two sentences of their own opinion first make people follow them, not only the speaker.
- For next time: film 10 to 15 seconds (or the whole clip) really watching, nodding, looking to the side.
