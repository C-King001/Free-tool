---
name: reel-editor
description: Edits raw footage into finished vertical reels (Reels, TikTok, Shorts) in a built-in house style, or in the style of any video the person drops in: it studies the reference (link or file), copies its captions, layout, pace and transitions onto their own footage, and saves it as a reusable style. Cuts pauses and bad takes, places b-roll, adds captions, titles, cards, zooms, colour, sound effects and music, and renders the MP4. Use when someone gives a video, voiceover or clips and says edit this, make a reel, use style 1, add captions, cut my pauses; or gives a video or link they like and says edit mine like this, copy this style, study this edit, save this style; or wants to share or install a style.
---

# Reel editor

One engine, many styles. Each folder in `styles/` is one creator's way of editing: `style.json` has the measured numbers the engine uses, `style.md` has the taste (when to use each move, what never to do).

Talk like a friend who edits: short, plain words, no code or file talk unless asked. `S` is this skill's folder. `PY` is the Python that setup prints.

## Styles

| Style | Look | Use it for |
|---|---|---|
| **style-1** Clean Aesthetic Tech | warm calm footage, tiny lowercase captions, big tight titles, coloured number cards, screen recordings on a clean white page | product round-ups and reviews, numbered tips, app and software tutorials, unboxings without a voice |
| **virtue** One word at a time | natural phone colour, one lowercase word at a time, a hook that types itself, photos that land on the word | storytimes and advice to camera; day-in-the-life vlogs and explainers with a voiceover over fast clips |

`reel.py styles` lists these plus the person's own saved styles (marked `[yours]`).

## Which way in

- **They name a style:** use it.
- **They give a video or link they like** ("edit mine like this", "copy this"): learn it first with [references/copy-a-style.md](references/copy-a-style.md), then edit their footage with it. It stays saved for next time.
- **They give a video and no footage of their own:** learn and save the style, then ask for their footage.
- **Only their own footage, no style named:** pick the best fit, say which and why in one line, mention once that they can also drop in any video they like, and carry on.
- **Two videos and it isn't clear which is which:** ask which one is theirs.
- **They edit for several people, or ask where to keep b-roll:** [references/people.md](references/people.md).
- **They want to pass a style on, or give you a style zip:** `reel.py share <style> --out <name>.zip`, `reel.py add <zip>`.

## First time on a computer

`python3 S/scripts/setup.py` (Windows: `py`). It makes a private folder, `~/.reel-editor`, and runs once, 5 to 15 minutes depending on their internet. Tell them before you start, and run it in the background if you can. Its last line is `PYTHON=<path>`: that is `PY`. Later, if `~/.reel-editor/venv` exists, go straight to `PY S/scripts/reel.py check`.

## Editing a video

1. **Get the material.** Needed: a recording with the voice (talking to camera, or a voiceover), unless it is an unboxing or montage without one. For most styles also b-roll clips. Ask in one message for what is missing: which style, the clips, product names spelled right, the call to action, brand colour, music. Don't ask for what you can see.
   A link (Google Drive, Dropbox): `reel.py get "<link>" --out <project>/raw`. If a `QUALITY:` line prints, tell them and ask once for the original: [references/colour.md](references/colour.md).
   If they have a folder per person, read that person's `notes.md` and `library.json` first: [references/people.md](references/people.md).
   Make a project folder beside their files. **Never change or delete their originals.**
2. **Look at every clip.** `PY S/scripts/reel.py study <clip> --out <project>/look/<name> --fps 1` and read the sheets. Write down what happens and at which second. You can't place b-roll you haven't seen.
3. **Transcribe.** `reel.py words <voice file> --out words.json`. Every word gets a number. It assumes English, because automatic detection mistakes Nigerian-accented English for Yoruba. For another language add `--lang fr` and so on. If any phrase reads oddly, run it again with `--model medium` and compare before captioning it; ask them if it is still unclear.
4. **Cut.** Read the whole transcript. When something is said twice, keep the last complete take. Also drop false starts, "um", and talk to the camera person:
   `reel.py draft words.json --voice <file> --style style-1 --drop 9-12,40 --out plan.json`
   Pauses are cut for you. The printout gives the script with times **on the final timeline**.
5. **Read the style's `style.md`**, then fill in `plan.json` following [references/plan.md](references/plan.md): shots, titles, cards, flashes, sounds, spelling fixes.
   Show them the plan first as a short table (time, what's said, what's on screen, sound) and get their OK. Changing a table is quick.
   **Colour:** `reel.py colour plan.json --auto`, open the before/after pictures, adjust. The picture must never look hazier than the original.
6. **Look before rendering.** `reel.py preview plan.json --every 1`, then `--at` on every title, card, flash and popup. Open `preview/sheet.jpg` and the full-size stills and check:
   - does the picture show the thing being named, as it is named?
   - is any face, product or word covered or cut off? Is every caption readable?
   - are names spelled right (transcription gets brands wrong: `fix`)?
   - the "never" list in `style.md`
   Fix and preview again.
7. **Render.** `reel.py render plan.json --out <name>.mp4` (`--draft` for a quick rough one).
8. **Hand it over** with the length, the style, and anything they should check. You can't hear, so ask them to listen to the sound. Turn their notes into plan changes. If a note is about the style itself ("captions always bigger"), offer to save it into the style.

## Honest limits

- It works with footage they have. It doesn't generate clips or faces. If b-roll is missing, list the exact shots to film.
- Styles copy technique, never content: none of the creator's footage, words, logo or face goes in a video.
- Only use music and clips they have the right to use.
- For an effect the engine doesn't have, see [references/toolbox.md](references/toolbox.md).
