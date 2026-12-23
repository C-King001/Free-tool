# B-roll: what belongs and what doesn't

A clip is there to show what is being said. Someone may send forty files from five different days. Using all of them is how videos get messy. **You decide; they only sent the folder.**

## 1. Know the video

After the cut, before opening the clips, write one line: *this video says ___ to ___.* Then go through the script and mark the words that ask for a picture: things, places, actions, numbers, names. Most sentences ask for none.

## 2. Know the clips

`reel.py library <folder>` makes pages of stills (six from each clip) and `library.json`. **Open every page.** For anything unclear, or longer than 10 seconds: `study <clip> --out look --fps 1`. Then fill in for each:

| | |
|---|---|
| `shows` | who, doing what, where, in plain words. What is *in the picture*, not what it could stand for. "a hand scrolling a chat on a phone", not "success" |
| `people` | others who can be recognised (not the speaker). Empty if none |
| `text` | words, logos, prices or names that can be read |
| `best` | [from, to]: the seconds that are steady and clear |
| `skip` | why it can't be used in this video |

`machine` is what the program noticed: wide, dark, blurry, small, a screen, a copy of another clip. Trust your eyes over the file name.

**Skip:** another topic, another business or client, a finished video with its own captions or watermark, children, anything private on a screen (numbers, chats, addresses), blurry or shaky clips when a better one exists, copies. If a whole folder looks wrong for this video, stop and ask: "These look like they belong to another video. Did you mean to send them?"

## 3. Put them together

For every marked word, look for a clip. In the plan, each clip and photo carries its reason:

```json
{"at": 12.4, "src": "broll/phone.mp4", "in": 3, "fits": "exact", "why": "says 'message your contacts': a hand scrolls the contact list"}
```

- **`exact`**: it shows the very thing, as it is named. Always the first choice.
- **`idea`**: it shows proof of it or a clear example. The viewer gets it without thinking.
- **`mood`**: it only feels right. One or two in a video, never on an important line.
- **None of these: stay on the face.** A face saying something true beats a clip about something else. A big word, a page or a zoom also fills the gap.

**The test:** turn the sound on in your head and look at the clip. Would a stranger ask "why am I seeing this?" Then it goes.

Watch for:
- **The wrong meaning.** Friends on screen while the voice says "people who started after me" tells the viewer it is *them*. The same goes for a client's face over a mistake, or a building over a price. The program asks about every clip with `people`; only set `"people": "ok"` when it is really about them, or they plainly don't come into it.
- **Good and bad.** A laughing clip over sad news, a rich car over "I was broke".
- **Order.** Before and after, step 1 and step 2: check which is which.
- **The same day.** Clips from different places side by side need a reason or matching colour.
- **Time.** On the word or two frames before it, 1 to 3 seconds, out before the next thought.

Then `reel.py match plan.json`: it prints each clip beside the words spoken over it, what is wrong, and what was left out. Read it as a viewer would.

## 4. Say it

Tell them what you left out and why, in a line or two. Then ask for what is missing: "At 0:14 you talk about the shop. A 3-second clip of the front would go there." Two or three exact shots, no more.
