# Adding a style

Goal: a new folder `styles/style-N/` that makes someone say "that's how *they* edit".

1. **Get 2 to 4 videos by the same creator.** One video shows a video; several show a style. Links or files. If a link is blocked, ask for the file: don't try to get around a login.
2. **Take each apart:** `reel.py study <link or file> --out <work>/ref1`. Read every sheet. It also gives cuts a minute, average shot and colours. If a soft change is missed, lower `--threshold`.
3. **Read the words:** `reel.py words <video> --out ...`. Note the hook, how sections start, the CTA, and which word each graphic lands on.
4. **Go close on every entrance, exit and transition:** `study ... --from 5.2 --to 6.4 --fps 12`. Count the stills to get the timing.
5. **Look at full-size frames** for type: weight, size as a share of the frame, letter spacing, case, colour, position. Name the closest free font (Google Fonts, open licence); put the file in `assets/fonts/` with its licence.
6. **Separate the habit from the accident.** What repeats across videos is the style. What happens once is just that video. Leave out mistakes.
7. **Write it down.** Copy `styles/style-1/` to the next number. `style.json`: only measured numbers, same keys. `style.md`: same headings as style 1 (formats beat by beat, numbers, three signature moves, caption position, sound, never, what the footage needs). Credit the creator and say how many videos you studied and what you guessed.
8. **A move the engine can't do yet:** if it defines the style, add it to `scripts/reel.py` as an option any style can use, and to `plan.md`. Otherwise write in `style.md` that it's missing. Never pretend.
9. **Prove it:** make a 10 to 15 s test with other footage and other words, and put its stills beside the reference sheets. Same feel? Then also re-render a style 1 plan to be sure nothing broke.
10. **Add a row** to the table in `SKILL.md`. Tell them the style in one sentence and its three signature moves.

Never copy in the creator's footage, frames, script, logo or face.
