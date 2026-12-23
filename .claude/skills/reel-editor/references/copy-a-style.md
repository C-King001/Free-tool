# Copying a style from any video

Someone drops in a video they like, theirs or a stranger's, and wants that edit. Goal: the finished reel makes people say "that's how *they* edit".

**One video is enough** to copy that edit. Two to four by the same creator teach the habit, not just the one video: say so once, then work with what they gave.

1. **Learn.** `reel.py learn <links or files> --name <short-name>` (`--lang` if not English). Setup must be done first. It measures cuts, pace, pauses and colours, writes down the words, saves sheets and full-size stills, and starts a personal style in `~/.reel-editor/styles/<name>/`. If a link is blocked, ask for the file: don't try to get around a login.
   No name given? Use something like `creator-name` or `bold-yellow-captions`.
2. **Read every sheet and every still in `full/`.** Then go close on each entrance, exit and transition: `study <file> --out <folder> --from 5.2 --to 6.4 --fps 12`, and count stills for the timing. Work out:
   - **Layout:** full screen, framed (`frame`), split screen or picture in picture (`layers`)?
   - **Captions:** words at a time, rows, case, punctuation, size as a share of the height, position, colour, outline, shadow, box; does the word being said change colour; do some words get a special colour, and which kind; do they pop?
   - **Big words:** does one word in a phrase get huge? Where do the small words sit (above, below, left, right), how far apart, do they build up as they are said, do any stand behind the head? That is `moment`.
   - **Titles and cards:** when, how long, on which word. **Cuts:** hard, or a transition (`enter`)? **Zooms:** how far, on what?
   - **Structure:** the hook, how sections start, the ending.
   - **Sound:** you can't hear it. Ask them what sounds they notice, or leave it quiet.
3. **Font.** Name the closest one on Google Fonts and fetch it into the style: `reel.py font "Montserrat" --weight 800 --style <name>`. It prints the name to use in `style.json`.
4. **Fill in `style.json`** (options below and in [plan.md](plan.md)). Until then it holds Quiet Tech's type and colours. Then set `for` and delete `unfinished`.
   **Colour** is measured for you into `look`. Check it on their footage with `colour plan.json --auto`.
5. **Write `style.md` beside it**, with the same headings as `styles/quiet-tech/style.md`: formats beat by beat, numbers, three signature moves, caption position, sound, never, what the footage needs. Credit the creator; say how many videos you studied and what you guessed.
   Separate habit from accident: what repeats is the style.
6. **Compare.** Preview it on the person's own footage (or any clip) and put the stills beside the reference stills. Check size, position, weight, colour, pace. Fix until they match, then edit their video as usual.
7. **Tell them** the style in one sentence, its three signature moves, and what you could not copy. Next time they just say the name.

## Style options

```json
"frame": {"box": [0, 0.18, 1, 0.64], "color": "#000000", "radius": 40},
"caption": {"font": "Montserrat-800", "size": 90, "color": "#FFFFFF", "tracking": 0, "y": 0.7, "hold": 0.45,
  "max_words": 3, "max_chars": 16, "rows": 2, "leading": 1.1, "case": "upper", "punctuation": true, "in": "pop",
  "stroke": {"w": 0.1, "color": "#000000"}, "shadow": {"y": 0.04, "blur": 0.12, "opacity": 0.6},
  "highlight": "#FFE600", "highlight_box": "#7A2CFF", "emphasis_color": "#FFE600",
  "box": {"color": "#000000", "opacity": 0.6, "pad": 0.22, "radius": 0.2}, "build": true}
```

Use only what the reference has. `case`: `lower`, `keep`, `upper`. `highlight` colours the word being said, `highlight_box` puts a box behind it. `emphasis_color` is for the words listed in the plan's `emphasis`. `build` makes words appear as they are said. `in`: `cut`, `fade`, `pop`, `up`. Stroke, shadow, pad and radius are shares of the letter size; `frame.box` is x, y, width, height as shares of the screen. Without stroke or box, set `dark` to a colour if words should turn dark on light pictures; otherwise set it to the same as `color`.

`moment` sets how big words look and move; copy the block from the closest built-in style and change it: `big-idea` (whole video in clusters, `every: true`), `main-character` (behind the head), `golden-hour` (stairs, fonts flickering), `highlighter` (one yellow word), `night-shift` (now and then), `street-poster` (posters).

**A move the engine can't do:** say so in `style.md` and to the person. Never pretend. Not possible now: 3D text, animated characters or charts, words bent along a curve, swapped backgrounds, cloned people. Simple drawn lines, circles and arrows are: `marks`.

## Making it a built-in style (for whoever maintains this skill)

Copy the finished folder into the skill's `styles/`, fonts included. Give it our own name in `style.json` (`number`, `name`, and other names people may say in `also`), never the creator's. Add a row to the tables in `SKILL.md` and `START-HERE.md`, and re-render an older style's plan to be sure nothing broke.

## Respect

Copy the technique, never the content: no footage, frames, script, music, logo, badge or face from the reference goes in the person's video or in the style. Don't name the result as if the creator made it.
