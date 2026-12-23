# Reel editor

A Claude skill that edits raw footage into finished reels, in built-in house styles or in the style of any video you like.

**Install (Claude Code or the Code tab of the Claude desktop app):** drop `reel-editor.zip` into the chat and say *"Install this skill for all my projects, then run its setup."* Or unzip it into `~/.claude/skills/`. Start a new session afterwards.

**Two ways to use it**
1. **Built-in style:** give Claude your recording and clips and say *"Edit this in style 1."*
2. **Any video you like:** give it that video (link or file) plus your own footage and say *"Edit mine like this."* It studies the edit, copies it, and saves it under a name so you can use it again. More videos by the same creator make the copy better.

**Share a style you saved:** *"Share my bold-captions style."* You get a small zip. The other person gives it to their Claude and says *"Add this style."*

**Best quality:** send the original file with a Google Drive link ("Anyone with the link"), not through a chat app. Film in 1080p or 4K.

**Editing for several people:** say *"Set up a folder for Ada."* Each person gets a place for recordings, b-roll, photos and their own rules.

Your saved styles live outside the skill, in `~/.reel-editor/styles`, so updating the skill keeps them.
Some links are blocked by the app they come from. Then save the video and give Claude the file.

Needs Python 3.9 or newer. Editing runs on your computer: no API keys, nothing is uploaded except what Claude itself needs to see (stills and the transcript). The first transcription downloads a speech model.

Included: Poppins font (SIL Open Font License, `assets/fonts/OFL-Poppins.txt`), Montserrat, Inter Tight, Libre Caslon Condensed and Sofia Sans Semi Condensed (same licence), U2-Net small cut-out model (Apache 2.0, github.com/xuebinqin/U-2-Net).
