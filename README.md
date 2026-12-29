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

## All stories

Every story has a zip with its Blender files, scripts, voice, music, sounds, subtitles, and covers. The finished films are there to watch.

| Story | What it is | Film | Files |
|---|---|---|---|
| Ang Tsinelas ni Nanay | The example above: a slipper that everybody was afraid of | [watch](https://github.com/Justeneeee2004/ClaudeMove/releases/download/v1/2026-12-29-ang-tsinelas-ni-nanay_9x16_v1.mp4) | [1](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-29-ang-tsinelas-ni-nanay_1of5.zip) [2](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-29-ang-tsinelas-ni-nanay_2of5.zip) [3](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-29-ang-tsinelas-ni-nanay_3of5.zip) [4](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-29-ang-tsinelas-ni-nanay_4of5.zip) [5](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-29-ang-tsinelas-ni-nanay_5of5.zip), 3,624 MB |
| Ilista Mo Muna | A barber lets a boy pay later, and the boy becomes an actor | [watch](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-ilista-mo-muna_2026-12-23_10-08-10.mp4) | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-ilista-mo-muna.zip), 348 MB |
| Apat na Upuan | A father sets four chairs on Christmas Eve | [watch](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-apat-na-upuan_2026-12-23_19-39-33.mp4) | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-apat-na-upuan.zip), 259 MB |
| Ang Huling Bus | The quiet girl on the last bus to Pampanga | [watch](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-ang-huling-bus_2026-12-23_21-32-45.mp4) | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-ang-huling-bus.zip), 177 MB |
| Runway Ito Noon | Then and now: the airport that stood in Makati | [watch](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-runway-ito-noon_2026-12-23_05-39-03.mp4) | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-runway-ito-noon.zip), 176 MB |
| Paano Nagiging Ulan ang Ulap? | A 3D explainer: how a cloud makes rain | [watch](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-how-a-cloud-makes-rain_2026-12-24_09-20-42.mp4) | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-23-how-a-cloud-makes-rain.zip), 134 MB |
| Ang Babae sa Pisong Pilak | 1942: the silver pesos in Manila Bay. Based on a true event | [watch](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-22-babae-sa-pisong-pilak_2026-12-22_23-51-59.mp4) | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-22-babae-sa-pisong-pilak.zip), 207 MB |
| Basura ni Pilo | The bottles that everybody called trash carry a village through a flood. A draft with half-size pictures | [watch](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-21-basura-ni-pilo_2026-12-22_05-13-45_partial.mp4) | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-21-basura-ni-pilo.zip), 187 MB |
| Ang Ferris Wheel ni Lolo | A sample without a voice |  | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-19-ang-ferris-wheel-ni-lolo.zip), 8 MB |
| Blocky Town | A 3D world to use again: a town, a city, and a province |  | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-19-blocky-town.zip), 158 MB |
| Explainer worlds | Three 3D worlds: a well with a hidden room, a raft, and a dam |  | [zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/2026-12-22-explainer-worlds.zip), 124 MB |

[extras.zip](https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/extras.zip) (41 MB) holds the characters, the prompts, the script pages, our notes about Blender, and small tools.

- **All of them at once:** `C:\ClaudeMove\INSTALL.cmd stories` downloads 5.4 GB and puts every file in its place. It needs 10 GB of free space.
- **Only one:** download its zip and unpack it into `C:\ClaudeMove`, so that its `projects` and `renders` folders join the ones that are there.

The narrators are AI voices from ElevenLabs. Please do not use the recordings to copy a voice. The photos in `footage` belong to Runway Ito Noon and come from Wikimedia Commons; the names and licences are in `projects/2026-12-23-runway-ito-noon/research/README.md`.

Basura ni Pilo and Ang Ferris Wheel ni Lolo are built from Blocky Town, so their scripts need that zip too.

Not inside: the single frames of the films (a file that ends in `_edit.blend` needs them, and the scripts in its `blend` folder render them again), stories that are not out yet, work for companies, and sounds, voice samples, and pictures that belong to other people.

## The storyboard

![Storyboard, page 1](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-1.jpg)
![Storyboard, page 2](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-2.jpg)
![Storyboard, page 3](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-3.jpg)
![Storyboard, page 4](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-4.jpg)
![Storyboard, page 5](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-5.jpg)
![Storyboard, page 6](projects/2026-12-29-ang-tsinelas-ni-nanay/pages/storyboard-6.jpg)
