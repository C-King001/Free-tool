---
name: reel-editor
description: Edits raw footage into finished vertical reels (Reels, TikTok, Shorts) in one of eight built-in styles (Quiet Tech, Straight Talk, Big Idea, Main Character, Golden Hour, Highlighter, Night Shift, Street Poster) or in the style of any video the person drops in. Cuts pauses and bad takes, picks only the b-roll that fits the words, grades colour, clears haze, retouches faces naturally, balances light, adds captions, big words behind the head, titles, pages, zooms, sound effects and music, and renders the MP4. Use when someone gives a video, voiceover, clips or a Google Drive link and says edit this, make a reel, use style 3, add captions, cut my pauses, match these colours, grade or retouch the face, make a reaction (watch this, then my opinion); or gives a video they like and says edit mine like this, copy this style, save this style; or asks which styles there are, or wants to share or add a style.
---

# Reel editor

One engine, many styles. Each folder in `styles/` holds one way of editing: `style.json` has the numbers the engine uses, `style.md` has the taste (when to use each move, what never to do).

Talk like a friend who edits: short, plain words, no code or file talk unless asked. `S` is this skill's folder. `PY` is the Python that setup prints. `reel.py` below means `PY S/scripts/reel.py`.

## Styles

People can say the number or the name.

| | Style | Looks like | Best for |
|---|---|---|---|
| 1 | **Quiet Tech** | calm warm footage, tiny lowercase captions, big tight titles, colour cards | product reviews, tips, app tutorials, unboxings |
| 2 | **Straight Talk** | natural phone colour, one lowercase word at a time, a hook that types itself | storytimes, advice to camera, day-in-the-life |
| 3 | **Big Idea** | small words build up to one huge word; blue and white pages | teaching, podcasts, coaches, experts |
| 4 | **Main Character** | big words and photos floating behind the person | founders, personal brands, property, announcements |
| 5 | **Golden Hour** | warm film colour, glowing serif words, light leaks | honest talks, money and life stories, slow long takes |
| 6 | **Highlighter** | white captions, YELLOW key words, marker lines | explainers, career and how-to, friendly talk |
| 7 | **Night Shift** | dark cinema colour, one word dead centre, squared paper, number badges | tech, editing, AI tools, setups |
| 8 | **Street Poster** | giant yellow words behind people, film subtitles | street interviews, photo and fashion, events |

`reel.py styles` lists these plus the person's own saved ones (marked `[yours]`), and says if this person has a usual one.

## Which way in

- **They name a style:** use it.
- **They give a video or link they like** ("edit mine like this", "copy this"): learn it first with [references/copy-a-style.md](references/copy-a-style.md), then edit their footage with it. It stays saved for next time.
- **They give a video and no footage of their own:** learn and save the style, then ask for their footage.
- **First video, no style named** (`reel.py styles` prints `FIRST TIME`): let them see before they choose. Do steps 1 to 4 below (draft it with your best guess for `--style`), then `reel.py colour plan.json --auto` and `reel.py try plan.json --from 0 --to 6.5 --key money,lost` (pick 5 to 8 strong seconds that end with a finished thought, and the words that carry it): that piece of *their* video in all eight styles. Look at it, send `styles/pick-a-style.mp4`, say which **one** you would pick for this video and why, and ask for a number. It takes 3 or 4 minutes on a normal computer; tell them. They want full versions of two or three? Make them.
  When they choose: `reel.py usual <number>`, set `"style"` in the plan to it, and carry on from step 5.
- **Later videos, no style named:** use their usual one and say so in one line. If this video clearly wants another (see "Choosing"), say which and why, and let them decide.
- **"Which is best?"**: answer with one style and one reason, using "Choosing". Never a list.
- **Two videos and it isn't clear which is which:** look first ("watch this", "I have a question" at the start of one means a reaction). Still unclear: ask which one is theirs.
- **"Watch this, then my opinion"** (reactions, duets, commenting on somebody else's clip: one video of them, one of someone else): [references/react.md](references/react.md). It has its own short route, so skip the steps below.
- **They edit for several people, or ask where to keep b-roll:** [references/people.md](references/people.md).
- **They want to pass a style on, or give you a style zip:** `reel.py share <style> --out <name>.zip`, `reel.py add <zip>`.

## Choosing

Go by the video, in this order: what it is for, what footage there is, how it was filmed.

- **Hardly any b-roll:** 2, 3, 5 or 6. **Lots of good clips:** 1 or 7. **People, places, events:** 4 or 8.
- **Teaching one idea:** 3. **Steps or tips:** 6, or 1 with products. **A true story, a confession:** 5, or 2 if it is light. **Launch, brand, property:** 4. **Screens and tools:** 7, or 1 if bright and clean.
- 4 and 8 put words behind the head: they need space above it. 7 needs a dark or evenly lit room. 5 loves window light and evening sun.

## Getting ready

- **A computer** (Claude Code, Claude desktop, Codex, Cursor or similar): `python3 S/scripts/setup.py` (Windows: `py`). It makes a private folder, `~/.reel-editor`, once, 5 to 15 minutes depending on their internet. Tell them first, and run it in the background if you can. Later, if `~/.reel-editor/venv` exists, go straight to `reel.py check`.
- **A chat app with a code sandbox** (claude.ai, ChatGPT): unzip the skill if it came as a zip, then `python3 S/scripts/setup.py --here`. Follow [references/chat-apps.md](references/chat-apps.md): there are time limits, some downloads are blocked, and files vanish when the chat rests.
- **No way to run code at all:** say so. You can still write the plan (cut list, captions, b-roll moments) from `style.md` for them to follow in CapCut.

The last line setup prints is `PYTHON=<path>`: that is `PY`.

## Editing a video

1. **Get the material.** Needed: a recording with the voice (talking to camera, or a voiceover), unless it is an unboxing or montage without one. For most styles also b-roll clips. Ask in one message for what is missing: the clips, product names spelled right, the call to action, brand colour, music. Don't ask for what you can see.
   A link (Google Drive, Dropbox): `reel.py get "<link>" --out <project>/raw`. If a `QUALITY:` line prints, tell them and ask once for the original: [references/colour.md](references/colour.md).
   If they have a folder per person, read that person's `notes.md` and `library.json` first: [references/people.md](references/people.md).
   Make a project folder beside their files. **Never change or delete their originals.**
2. **Look at every clip before using any.** `reel.py library <b-roll folder>`, open every page it makes, and write down what each clip really shows. People send mixed folders: some clips won't belong in this video, and leaving them out is part of the job. Follow [references/broll.md](references/broll.md).
3. **Transcribe.** `reel.py words <voice file> --out words.json`. Every word gets a number. It assumes English, because automatic detection mistakes Nigerian-accented English for Yoruba. For another language add `--lang fr` and so on. No internet? A smaller English model inside the skill takes over by itself, so don't ask for a transcript; only if it prints `STOP`, use a caption file (`words captions.srt`) or the script (`words <video> --script "..."`, everything that is said, mistakes included). If any phrase reads oddly, run it again with `--model medium` (needs internet) and compare before captioning it; ask them if it is still unclear.
4. **Cut.** Read the whole transcript. When something is said twice, keep the last complete take. Also drop false starts, "um", and talk to the camera person:
   `reel.py draft words.json --voice <file> --style "<name or number>" --drop 9-12,40 --out plan.json`
   **The person must sound fluent.** Cut whole sentences, false starts and repeats; never trim every small breath. If the draft has more than about one cut every 3 seconds on a slow or hesitant speaker, it will sound like stammering: use fewer, longer pieces (raise `max_pause` with `override`, or join `segments` by hand). Every cut goes in real silence, or between two copies of the same repeated word. Hide a cut inside a sentence with a page, a clip or a zoom. Put the strongest line first.
   Pauses are cut for you. The printout gives the script with times **on the final timeline**.
5. **Match the b-roll to the words** ([references/broll.md](references/broll.md)): every clip gets a `fits` and a `why`; `reel.py match plan.json` shows each one beside what is being said. No honest reason: stay on the face. The render refuses clips without one.
   **Read the style's `style.md`**, then fill in `plan.json` following [references/plan.md](references/plan.md): shots, `moments` (big words), titles, cards, sounds, spelling fixes. Start from the style's signature moves; a style with none of its own moves in the edit is not that style.
   Show them the plan first as a short table (time, what's said, what's on screen, sound) and get their OK. Changing a table is quick.
   **Colour:** `reel.py colour plan.json --auto` corrects each recording, then gives it the look measured from the videos the style was learned from. Open the pictures (as filmed, corrected, with the look) and adjust: [references/colour.md](references/colour.md). They like the colours of a film or another video? `--like still.jpg`. Never hazier than the original, never lighter or stranger skin. A milky picture: `haze`. A patchy or shiny face, or they ask for a retouch: `face`. Big graphics around the person: `light` (same guide).
6. **Look before rendering.** `reel.py preview plan.json --every 1`, then `--at` on every title, card, flash and popup. Open `preview/sheet.jpg` and the full-size stills and check:
   - does the picture show the thing being named, as it is named? Fix every `MATCH:` line, think about every `CHECK:` line
   - is any face, product or word covered or cut off? Is every caption readable? Captions and moments step off a face by themselves; fix every `FACE:` and `HIDDEN:` line it prints.
   - are names spelled right (transcription gets brands wrong: `fix`)?
   - the "never" list in `style.md`
   Fix and preview again.
7. **Render.** `reel.py render plan.json --out <name>.mp4` (`--draft` for a quick rough one). It draws several pieces at once; if it is stopped, the same command carries on where it was.
8. **Hand it over** with the length, the style, which clips you left out and why, and anything they should check. You can't hear, so ask them to listen to the sound. Turn their notes into plan changes. If a note is about the style itself ("captions always bigger"), offer to save it into the style.

## Honest limits

- It works with footage they have. It doesn't generate clips or faces. If b-roll is missing, list the exact shots to film.
- Styles copy technique, never content: none of the creator's footage, words, logo or face goes in a video.
- Only use music and clips they have the right to use.
- For an effect the engine doesn't have, see [references/toolbox.md](references/toolbox.md).
