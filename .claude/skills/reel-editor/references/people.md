# A folder per person

For anyone who edits for more than one face. Best place: a shared Google Drive folder, so everybody adds to it from their phone and nothing is squeezed.

```
Reel Studio/
  shared/            music, sounds, logos everyone may use
  people/<Name>/
    raw/             today's recordings, originals
    broll/           reusable clips of them and their world
    photos/  brand/  finished/
    notes.md         style, words to spell right, colours, ending, never, rules they approved
```

- `reel.py person "<Name>" --folder people` makes it. Fill in `notes.md` with them once.
- `reel.py library people/<Name>` lists every clip and photo into `library.json`, with pages of stills. Describe them as in [broll.md](broll.md), once. Run it again when files are added; what you wrote stays. `skip` belongs to one video, so clear it when the next one starts, unless the clip is never usable.
- **Before an edit:** read `notes.md` and `library.json`. Match clips to the words. Skip clips used in the last few videos.
- **After an approved video:** add its name to `used` on the clips, save it in `finished/`. If they corrected something that would apply next time, write it under "Ideas waiting for a yes" and ask. Only a yes moves it to "Rules they approved".
- Missing b-roll: give them a short list of shots to film (2 to 3 s each) and add them to the library.
- One person's footage never goes into another person's video. People's folders never go inside this skill or a shared zip.
