# Style 1: Clean Aesthetic Tech

**Studied from:** two reels by Olamide (@themediaanswer): a home-tech round-up (66 s) and a sound-effects list (49 s).
**In one sentence:** let beautiful, calm footage do the work, whisper the captions, and make only one thing big at a time.

## Two formats

**A. Product round-up** (voiceover over b-roll, about 13 cuts a minute)
1. **Hook, 0 to 4 s:** one wide shot, the person in the room. The title sits on the wall like it was painted there: bold line in a deep brand red, light line in cream under it. No captions while the hook title is up.
2. **Each product, 15 to 20 s:** shot 1 is the product alone, held still. "first up is this" in a caption, then the product name lands **on the word**, huge, above the product, for about 3 s. Then 2 to 4 shots of someone using it, each one proving the sentence being said.
3. **CTA, last 5 s:** voice asks for a comment.

**B. Numbered tips** (talking head plus examples, about 28 cuts a minute)
1. **Hook, 0 to 5 s:** talking to camera, captions above the head, the key phrase in bold brand red.
2. **Each tip, 5 to 8 s:** a full-screen coloured card (number first, name a quarter second later, or on its word), about 1.5 s. Then 2 or 3 example shots.
3. **CTA:** the last clip blurs, "Want the links?" on top, then a cream card: small "comment", big **"Word"**.

## The numbers (already in style.json)

- **Pace:** A holds a shot 4.3 s on average, B 2.0 s. The voice is fast (about 205 words a minute) with almost no pauses.
- **Captions:** Poppins Medium, about 2.5 % of frame height, very tight, lowercase, no punctuation, 2 or 3 words, no animation, no box, no highlight. Cream-white; near-black on white screens.
- **Titles:** Poppins Bold with very tight letters and lines almost touching. Second line in Light, or smaller Bold.
- **Colours:** cream #FFFFF0, deep red #8E2F33 (accent, on pale walls or for one phrase), card blue #205796, CTA cream #FBF9E6. Swap red and blue for the client's brand.
- **Picture:** 24 fps, warm, slightly faded, whites turned to cream. `grade` 0.7 suits plain phone footage; use 0 to 0.3 if it is already graded.
- **Cuts:** hard cuts only. No fades, no wipes.

## Signature moves

1. **Name above the product.** `titles`, `in: "cut"`, on the word. Put it in the empty space above the product, and put the caption just under it.
2. **Title on the wall.** `track: true` with `slant` 2 to 5 to follow the wall, `in: "fade"`, `behind: true` if the person crosses it. Only on a nearly still camera with a detailed wall: if the camera pans, the title leaves the frame with it. Preview several moments, and turn `track` off if it drifts.
3. **Cream flash.** The person or product flashes to a cream cut-out on the first frames of a shot (`flashes`, 0.1 to 0.3 s, `detail: true` for a box with print on it). Once or twice a video, on a waist-up person or a clear object.
   Glowing number: `in: "flicker"`, `glow: 14`, with the `flicker` sound.

## Caption position

One height per shot, set with `caption_y`, always in empty space: just above the head or product (0.28 to 0.40), or low on the body (0.75 to 0.80) when the top is busy. Never across a face or on the product name.

## Sound

Quiet, realistic, always under the voice. One sound per event:

| Event | Sound |
|---|---|
| message or comment pops up | `notify`, `pop` |
| zoom, scene change, number card | `whoosh` |
| tap, confirm, switch | `click` |
| text being typed | `typing` |
| end of the hook, before the main point | `riser` |
| flash, flicker, glowing number | `flash`, `flicker` |

The built-in sounds are simple stand-ins. Put real ones in the project's `sfx/` folder under the same names and they are used instead.

## Never

- captions with a coloured highlight, outline, box, emoji or bounce
- two big things on screen at once
- a shot that doesn't show what the voice is saying
- slides, spins or wipes for text: it appears, or it flickers
- loud sound effects
- more than two flashes a video

## What the footage needs

This style is half filming. Tell them before they shoot: soft warm light, tidy background, blurred if possible; product centred with empty space above it; hold every shot 5 s; for each product get it alone, in the hand, in use, and the result.
