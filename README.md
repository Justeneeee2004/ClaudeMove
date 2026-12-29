# ClaudeMove: our story video editor

This is how we make our Filipino story videos. Claude Code writes the story and builds the scenes, Blender draws every picture, and one file sets it all up on a Windows PC. The example inside is our film "Ang Tsinelas ni Nanay", with its storyboard, its scripts, and the whole way it was made.

<img src="projects/2026-12-29-ang-tsinelas-ni-nanay/cover.jpg" width="260" alt="Cover of Ang Tsinelas ni Nanay">

[Watch the film](https://github.com/Justeneeee2004/ClaudeMove/releases/download/v1/2026-12-29-ang-tsinelas-ni-nanay_9x16_v1.mp4) (2 minutes 13, 147 MB). The story is invented. The people, the places, the music and the sounds are made by scripts, and the narrator's voice is made by AI (ElevenLabs).

**You may download this and change your own copy on your own device.** Only the owner can change this repository.

## Set it up on your Windows PC

You need Windows 10 or 11 (64-bit, Intel or AMD), a graphics card with an up-to-date driver, 5 GB of free space, and the internet.

**1.** Open PowerShell and paste this line. Type `Y` and click **Yes** when Windows asks.

```powershell
winget install -e --id Git.Git
```

**2.** Close PowerShell and open it again. Paste these two lines, one after the other.

```powershell
git clone https://github.com/Justeneeee2004/ClaudeMove C:\ClaudeMove
C:\ClaudeMove\INSTALL.cmd
```

**3.** While it works:

- Click **Yes** when Windows asks to install Blender.
- Notepad opens a file named `.env`. Paste your own ElevenLabs key after `ELEVENLABS_API_KEY=`, save, and close it. Without a key everything works except the voice. Never share this file.

At the end it renders four pictures of the film on your PC and compares them with ours. So you know that your PC draws the same picture, and how fast. [EDITOR-SETUP.md](EDITOR-SETUP.md) explains the whole setup, and what to do when something does not work.

## Make your own story

```powershell
cd C:\ClaudeMove
claude
```

Sign in with your own Claude account. Then type:

> Read HOW-IT-WAS-MADE.md and VIDEO-QUALITY.md in projects/2026-12-29-ang-tsinelas-ni-nanay. Then make me a new story in the same way, with my own idea: ...

Claude first shows you the script and what the voice will cost. It makes the film after your OK, and you post it yourself.

## What is inside

| | |
|---|---|
| [HOW-IT-WAS-MADE.md](projects/2026-12-29-ang-tsinelas-ni-nanay/HOW-IT-WAS-MADE.md) | How the story was found, written, voiced, built and checked, with all commands and a recipe for the next one |
| [VIDEO-QUALITY.md](projects/2026-12-29-ang-tsinelas-ni-nanay/VIDEO-QUALITY.md) | The exact settings of picture, light and sound, and a table of all 49 shots |
| [storyboard.pdf](projects/2026-12-29-ang-tsinelas-ni-nanay/storyboard.pdf) | All 36 lines with their pictures. The pages are below too |
| [STORY.md](projects/2026-12-29-ang-tsinelas-ni-nanay/STORY.md) | The script, the choices, the sources, and what is invented |
| [blend/](projects/2026-12-29-ang-tsinelas-ni-nanay/blend) | The Python scripts that build the people, the places, the shots, the music and the sounds, and check the film |
| [INSTALL.cmd](INSTALL.cmd), [setup/](setup), [tools/](tools) | The setup and its test |

Not inside: the recording of the voice, the 4,006 single frames, and our other films.

## The storyboard

![Storyboard, page 1](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-1.jpg)
![Storyboard, page 2](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-2.jpg)
![Storyboard, page 3](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-3.jpg)
![Storyboard, page 4](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-4.jpg)
![Storyboard, page 5](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-5.jpg)
![Storyboard, page 6](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-6.jpg)
