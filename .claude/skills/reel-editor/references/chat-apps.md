# Working inside a chat app

For claude.ai, ChatGPT and other chats that run Python in a sandbox. Everything in `SKILL.md` still applies. What differs:

1. **Setup:** `python3 S/scripts/setup.py --here`. It uses what is installed and adds what it can. Read what it prints: each `no` line names something to work around.
2. **Files:** work in the folder where uploads land; put the finished MP4 where the person can download it (`/mnt/user-data/outputs` in claude.ai, `/mnt/data` in ChatGPT) and give them the link.
3. **Links are often blocked.** Try `reel.py get "<Drive link>"` once. If it fails and this chat has Google Drive connected, use that. Otherwise ask them to upload the file. If the file is over the app's limit: trim it on the phone or export at 1080p, and say that a computer keeps full quality.
4. **Words.** Try `words` once. If the speech model can't be downloaded, in this order:
   - a caption file: CapCut, TikTok Studio and YouTube can export or show one. `words captions.srt`
   - what they said, typed or pasted: `words voice.mp4 --script "..."`. English. With `pocketsphinx` installed (setup tries) the times are exact, **if the text has everything that is said, false starts included**; cut those later with `--drop`. A `CHECK:` line means text and voice differ: fix the text. If it prints `ROUGH TIMES`, use styles with whole phrases (6, 8).
5. **Time limits.** Never start one long command. `reel.py render plan.json --out reel.mp4 --seconds 40`, and run the same line again until it says the file is made. Send a `--draft` first. If the sandbox is slow, do it in the background if it allows that.
   `try` needs about 3 minutes on four cores: use `--seconds 40` and repeat, or `--styles 2,3,5` with the three that suit the video.
6. **It forgets.** Tell them the name of the style they picked, so they can say it next time. After a rest the sandbox may be empty. Give them `plan.json` with the video: with that, the skill and the same footage, any chat can carry on. A style they saved: `share` it and give them the zip.
7. If something can't be done here, say which part and offer the computer route. Never hand over a half-working edit as finished.
