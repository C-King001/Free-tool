# Style 1: Clean Aesthetic Tech

**Studied from:** nine reels by Olamide (@themediaanswer), 36 to 107 s: two home-tech round-ups, a single-product review, an unboxing, a sound-effects list, a text-animation lesson, an editing tutorial and two AI-tool tutorials.
**In one sentence:** let beautiful, calm footage do the work, whisper the captions, and make only one thing big at a time.

## Pick the format first

**A. Product round-up or review** (13 to 22 cuts a minute)
1. **Hook, 0 to 5 s:** the person in the room, holding or facing the thing. The title sits on the wall or by the head: bold line in deep brand red or cream, light line with it.
   The round-up drops in 2 or 3 product shots of under half a second each while the person is still talking.
2. **Each product, 15 to 20 s:** the product alone, held still. "first is a" in a caption, then the name lands **on the word**, huge, above the product, about 3 s. Then 2 to 4 shots of someone using it, each proving the sentence being said. A review does this for one product, one feature per shot.
3. **A question in the middle** resets attention: the clip blurs (`blur` 16) and "What Actually / Makes a good / Fast Charger" is typed over it, left-aligned.
4. **CTA, last 5 s:** the voice asks for a comment, then "bye".

**B. Numbered tips** (about 28 cuts a minute)
1. **Hook, 0 to 5 s:** talking to camera, the key phrase in bold brand red.
2. **Each tip, 5 to 8 s:** a full-screen coloured card (number first, name a quarter second later, or on its word), about 1.5 s. Then 2 or 3 example shots.
3. **CTA:** the last clip blurs, "Want the links?" on top, then a cream card: small "comment", big **"Word"**.

**C. App or software tutorial** (only 4 to 7 cuts a minute: the screen moves, not the edit)
1. **Hook, 0 to 6 s:** the person talking, title above the head, tool logos as `layers` when they are named.
2. **The screen, most of the video:** the recording across a white page: `"frame": {"box": [0, 0.17, 1, 0.6], "color": "#FDFDFD"}`, `grade` 0. It is far wider than the frame on purpose; the camera travels (`keys`, 0.35 s) to whatever is being named. Captions are near-black on the white, just under or above the recording, or white inside it if the app is dark.
   Phone apps: film the phone in the hand over a blurred room, or put the recording on a cream page as a rounded layer in the middle.
   Point at a small button with a spotlight (`spots`). Show what to search for with the search bar.
3. **Come back to the face** for one line between steps if there is a break in the logic.
4. **The result:** cream page, one or two clips side by side, the word **Result** under them (`"card": "blank"` plus `layers`). Let it play without talking.
5. **CTA:** back to the person.

**D. Unboxing, no voice** (about 53 cuts a minute, 1.1 s a shot)
1. **Hook, 0 to 5 s:** one locked shot at the desk, boxes stacked one by one, sped up. Brand logo as a layer, the title typed under it. One spoken line ("let's unbox") at most.
2. **Each item:** knife on the seal, lid off, item out, then turned in the hands: front, side, ports, cable. Cut on the movement of the hands. Shots of 0.2 to 0.6 s while opening, 1 to 3 s to admire.
3. **End, 3 s:** grid of four of the best shots, a short tagline in the middle, a spoken thank you.
No captions. The clips keep their own sound (`sound`) under quiet music. In `plan.json` leave out `voice` and set `length`.

## The numbers (already in style.json)

- **Voice:** 180 to 205 words a minute, pauses almost gone (95 % under 0.35 s).
- **Captions:** Poppins Medium, about 2.5 % of frame height, very tight, lowercase, no punctuation, 1 to 3 words, no animation, no box, no highlight. Cream-white; near-black on white screens. Product and brand names keep their capitals (`keep_case`).
- **Titles:** Poppins Bold with very tight letters and lines almost touching. Second line in Light, or smaller Bold. Capital On Each Main Word.
- **Colours:** cream #FFFFF0, deep red #8E2F33 to #A8242C (accent, on pale walls or for one phrase), card blue #205796, cream page #FBF9E6, white page #FDFDFD. Swap red and blue for the client's brand.
- **Picture:** warm, whites turned to cream, blacks stay black. The original reels are 24 fps and slightly faded; the fade is left out here because it makes phone footage look hazy. `grade` 0.6 suits plain phone footage, 0 to 0.3 if it is already graded, 0 for screen recordings. If they ask for the faded look: `"override": {"grade": {"r": [0.045, 0.97, 0.97], "g": [0.04, 0.955, 1.03], "b": [0.045, 0.85, 1.05], "sat": 0.88}}`. `fps` follows the recording, so movement stays smooth.
- **Cuts:** hard cuts almost always. One `slide` (1.2 s) when two things are being put side by side.

## Signature moves

1. **Name above the product.** On the word, in the empty space above it, caption just under. Each line has its own `at`, so "Door Contact" lands first and "Sensor" with its own word.
2. **Title on the wall.** `track: true` with `slant` 2 to 5, `in: "fade"`, `behind: true` if a person or product crosses in front. Only on a nearly still camera with a detailed wall: if the camera pans, the title leaves the frame. Preview several moments and turn `track` off if it drifts.
3. **Cut-out flash.** The person or product flashes to cream on the first frames of a shot. Two versions: a quick one (0.1 to 0.3 s), or a blinking one with a coloured edge (`glow`, `blink`, 0.4 s) on each object as it is named, using `box` to choose the object.

**Smaller moves, one or two a video**
- **Typed title** (`in: "type"`): questions and claims. About 32 letters a second, starting on the word.
- **Stepped words:** a short phrase going down like stairs, one word at a time ("Let's / Switch / up"): size about 70, `x` 0.24, 0.5, 0.76, `in: "fade"`, `out: "blur"`.
- **Spread line then a big word:** "how   to   merge" in small wide-spaced words (`space` 1), then **Two Videos** big under it.
- **Letters fading in at random** (`in: "random"`), for a key phrase.
- **Captions split around the person:** `caption_x` 0.2 or 0.8 at waist height, for the hook.
- **Grid of four clips** (`layers`) when saying "all of these" or listing options, caption in the middle.
- **Glowing number:** `in: "flicker"`, `glow: 14`, with the `flicker` sound.

## Caption position

One height per shot, set with `caption_y`, always the same through that shot: just above the head or product (0.25 to 0.40), on the chest (0.62 to 0.68) when a title is above the head, or low on the body (0.75 to 0.80). On a white page, 0.10 to 0.14 or 0.80 to 0.83. Never across a face or on the product name.

## Sound

Quiet, realistic, always under the voice. One sound per event:

| Event | Sound |
|---|---|
| message or comment pops up | `notify`, `pop` |
| zoom, slide, scene change, number card | `whoosh` |
| tap, confirm, switch | `click` |
| title or search bar being typed | `typing` |
| end of the hook, before the main point | `riser` |
| flash, flicker, glowing number | `flash`, `flicker` |

The table comes from her own reel about sound effects; how loud and how often is a guess, because nobody has listened. The built-in sounds are simple stand-ins: put real ones in the project's `sfx/` folder under the same names.

## Never

- captions with a coloured highlight, outline, box, emoji or bounce
- two big things on screen at once
- a shot that doesn't show what the voice is saying
- a different text effect every line: captions stay plain, only titles move
- a whole screen recording shrunk until nobody can read it: crop in and travel
- loud sound effects

## What the footage needs

This style is half filming. Tell them before they shoot: soft warm light, tidy background, blurred if possible; one strong clothing colour; product centred with empty space above it; hold every shot 5 s; for each product get it alone, in the hand, in use, and the result. For tutorials: record the screen at full size, light mode if the app has it, and film a hook and a goodbye to camera.

## Not possible here

Text curved around an object, handwriting that looks painted on the wall, and CapCut's own text effects (stroke fill, spatter, fold). Use the closest move above and say so.
