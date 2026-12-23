# Working inside a chat app

For claude.ai, ChatGPT and other chats that run Python in a sandbox. Everything in `SKILL.md` still applies. What differs:

1. **Setup:** `python3 S/scripts/setup.py --here`. It uses what is installed and adds what it can. Speech to text, fonts, face finding and cut-out are inside the skill; numpy, OpenCV, Pillow and ffmpeg must be in the sandbox (ChatGPT and claude.ai normally have them). Read what it prints: each `no` line names something to work around.
2. **Files:** work in the folder where uploads land; put the finished MP4 where the person can download it (`/mnt/user-data/outputs` in claude.ai, `/mnt/data` in ChatGPT) and give them the link.
3. **Links are often blocked.** Try `reel.py get "<Drive link>"` once. If it fails and this chat has Google Drive connected, use that. Otherwise ask them to upload the file. If the file is over the app's limit: trim it on the phone or export at 1080p, and say that a computer keeps full quality.
4. **Words.** `words <video>` works with **no internet and nothing to install**: a speech model travels in the skill (`assets/ears`, English) and is used by itself when the bigger one can't be had. Run it before saying anything about speech to text. **Never ask for a transcript or caption file first.** About 10 seconds per 2 minutes on four cores, more on a slow one. If it is stopped, run the same line again; long videos carry on.
   It is a smaller model, so read the words as an editor: fix what makes no sense (`fix`), look at `CHECK:`, and ask about the two or three you can't settle, with the second they are said.
   Only if `words` prints `STOP`, or the video isn't in English: a caption file from CapCut, TikTok Studio or YouTube (`words captions.srt`), or what was said (`words voice.mp4 --script "..."`; with `ROUGH TIMES`, use styles 6 or 8).
5. **Time limits.** Never start one long command. `reel.py render plan.json --out reel.mp4 --seconds 40`, and run the same line again until it says the file is made. Send a `--draft` first. An iPhone HDR video has its colours converted once at the start, which can take minutes: it runs by itself, so just repeat the command. If the sandbox is slow, do it in the background if it allows that.
   `try` needs about 3 minutes on four cores: use `--seconds 40` and repeat, or `--styles 2,3,5` with the three that suit the video.
6. **It forgets.** Tell them the name of the style they picked, so they can say it next time. After a rest the sandbox may be empty. Give them `plan.json` with the video: with that, the skill and the same footage, any chat can carry on. A style they saved: `share` it and give them the zip.
7. If something can't be done here, say which part and offer the computer route. Never hand over a half-working edit as finished.
