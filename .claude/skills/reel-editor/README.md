# Reel editor

A Claude skill that edits raw footage into finished reels, in house styles learned from real creators.

**Install (Claude Code or the Code tab of the Claude desktop app):** drop `reel-editor.zip` into the chat and say *"Install this skill for all my projects, then run its setup."* Or unzip it into `~/.claude/skills/`. Start a new session afterwards.

**Use:** give Claude your recording and clips and say *"Edit this in style 1."*
**Add a style:** give it 2 to 4 videos by one creator and say *"Study these and add them as a new style."*

Needs Python 3.9 or newer. Editing runs on your computer: no API keys, nothing is uploaded except what Claude itself needs to see (stills and the transcript). The first transcription downloads a speech model.

Included: Poppins font (SIL Open Font License, `assets/fonts/OFL-Poppins.txt`), U2-Net small cut-out model (Apache 2.0, github.com/xuebinqin/U-2-Net).
