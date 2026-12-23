# Reel editor

A skill that edits raw footage into finished reels, in eight built-in styles or in the style of any video you like. **New here? Read [START-HERE.md](START-HERE.md).**

Made for Claude. It is plain instructions plus a Python program, so other AIs that can run Python can use it too.

**What it does by itself:** cuts the pauses, looks at every clip and uses only the ones that fit your words, corrects the picture and gives it the style's own colours, writes the captions. On your first video it shows you all eight styles to pick from.

**Share a style you saved:** *"Share my bold-captions style."* You get a small zip. The other person gives it to their Claude and says *"Add this style."*

**Best quality:** send the original file with a Google Drive link ("Anyone with the link"), not through a chat app. Film in 1080p or 4K.

**Editing for several people:** say *"Set up a folder for Ada."* Each person gets a place for recordings, b-roll, photos and their own rules.

Your saved styles live outside the skill, in `~/.reel-editor/styles`, so updating the skill keeps them.
Some links are blocked by the app they come from. Then save the video and give Claude the file.

Needs Python 3.9 or newer. Editing runs on your computer: no API keys, nothing is uploaded except what Claude itself needs to see (stills and the transcript). The first transcription downloads a speech model.

Included: fonts from Google Fonts (SIL Open Font License, and Apache 2.0 for Homemade Apple; see `assets/fonts/FONTS.txt`), U2-Net small cut-out model (Apache 2.0, github.com/xuebinqin/U-2-Net), YuNet face finder (MIT, Shiqi Yu, github.com/opencv/opencv_zoo).

The styles are our own, learned by studying public videos. No footage, words, music or faces from those videos are included, and the creators studied did not make or approve this skill (Straight Talk is the exception: it comes from a member of our team).
