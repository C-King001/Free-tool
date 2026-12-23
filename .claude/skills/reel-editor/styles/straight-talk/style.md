# Style 2: Straight Talk

Learned from seven TikToks by @itsvirtuee, a member of the team that made this skill. Calm, honest, a bit funny. The words do the work; the edit stays out of the way.

## Two formats

**A. Talking to camera** (story, advice, opinion). One long take, almost no cuts (0 to 3 a minute). Leave the breaths that carry feeling; cut only dead air and mistakes.
1. **0 s:** they are already talking. The hook title types itself above the head, and the captions run at the same time.
2. **5 to 8 s:** the title goes. (In the biggest one, 1.8M views, a small plain two-line hook stays the whole video.)
3. **On a word that names a thing or a person:** a photo pops over the shot for about a second, then goes. One or two in the whole video.
4. **End:** the last line, no card.

**B. Voiceover over fast clips** (day in the life, travel, "everyday engineering" explainer). A new clip about every second (0.8 to 1.0 s, 57 to 70 a minute), cut on the word.
1. **0 s:** a question or a claim in the voiceover, the title typing over the first 2 or 3 clips.
2. **Series name:** two lowercase lines typed over a clip, second line pale yellow ("everyday / engineering").
3. **Naming the thing:** a search bar types its name under a photo of it. Then photos stack up one by one, a third of a second apart, until they fill the screen.
4. **A turn:** a plain coloured page with a typed question, 1.5 to 2 s.
5. **End:** a face-to-camera or mirror clip on the goodbye.

**Trend clip (10 s, music, no voice):** a comment typed in quotes over a held look, then on the beat a run of fast proof clips.

## Numbers

- **Captions, always:** one word at a time, lowercase, no punctuation, white, heavy and very tight, a faint shadow. Names and "I" keep their capital (`keep_case`). No colour, no box, no bounce. 68 px on a talking shot; 56 to 107 in vlogs, set with `override`.
- **Where:** on the chest, y 0.79 to 0.82. In vlogs 0.79 to 0.83. If the title is above the head and the chest is busy, just under the title at 0.44.
- **Title looks, pick one per video:**
  | Look | Settings | For |
  |---|---|---|
  | Cream serif | the default big line, y 0.37 or above the head | advice, encouragement |
  | Yellow strip | same font, `size` 62, `color` "#0A0A0A", `leading` 1.36, `box: {"color": "#FBF7A0"}`, `in: "cut"` | storytime |
  | Thin and tall | `SofiaSansSemiCondensed-400`, 100, tracking -0.02, "#FFFBC0", y 0.7, plus a small `[in brackets]` line | daily vlog |
  | Big and heavy | `InterTight-800`, 187, tracking -0.05, white, leading 0.92, y 0.6, two pink `stars` | travel, events |
  | Series name | `InterTight-800`, 120 white then 140 "#FBF3A2", y 0.53 | repeating series |
- **Typing:** `in: "type"`, `cursor: true`, `cps` 12 to 16. Two lines at most.
- **Photo cards:** `layers`, 92% wide, square corners, `enter: "cut"`.
- **Picture:** 30 fps. Natural phone colour: real blacks, warm skin, nothing faded. Measured from seven videos: nearly neutral, a little warm in the middle. `colour --auto` does it; don't filter it more.

## Three signature moves

1. The hook that types itself while they are already talking.
2. One small word at a time.
3. The photo that lands exactly on the word it shows.

## Never

- two or three words in one caption, capitals for shouting, coloured words, emojis, outlines
- a caption or title over the face
- zoom punches, whooshes, or cutting up a talking take to look busy
- faded or orange filters
- stock clips in a day-in-the-life vlog

## What the footage needs

- **A:** window light or a lamp in front, a tidy corner behind, the head in the lower half with free wall above for the title. A small hand mic helps.
- **B:** 35 to 60 clips for a one-minute video, 2 to 3 s each: the wide (0.5x) selfie, looking down at the feet walking, hands doing something, a mirror or lift, the place, the food, the screen. Move in every clip.

## Guessed

Sounds and music (they can't be heard from the study), and the exact fonts: these are the closest free ones.
