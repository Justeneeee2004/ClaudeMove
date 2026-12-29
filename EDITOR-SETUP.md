# The video editor: the overall setup

One file installs it: `INSTALL.cmd`. The steps to start it are in [README.md](README.md).

## What the PC needs

- Windows 10 or 11, 64-bit, with an Intel or AMD processor.
- 5 GB of free space for the setup. One film needs about 10 GB while it is made.
- A graphics card with an up-to-date driver. Blender renders on it, so it decides how fast your videos are made.
- 8 GB of memory or more. One Blender run took 3 GB on our Mac; with 16 GB the PC can render two or three shots at the same time.
- The internet. The setup downloads about 1 GB.

## What INSTALL.cmd does

It can be started again at any time. It goes on where it stopped.

| Step | What happens |
|---|---|
| `tools` | Installs the programs in the next table |
| `key` | Opens Notepad for your own ElevenLabs key. The script never reads that file |
| `test` | Renders four frames of "Ang Tsinelas ni Nanay" with Blender and compares them with ours |
| `stories` | Only when you ask for it: downloads the files of our stories (5.4 GB) and unpacks them. It needs 10 GB of free space |

One step alone: `C:\ClaudeMove\INSTALL.cmd test`. The result of every step is in `setup\install-report.txt`.

## The programs

| Program | Version | What it is for |
|---|---|---|
| [Claude Code](https://claude.com/claude-code) | newest | Writes the story, builds the scenes, runs all the other programs, and checks the film. It needs a Claude account |
| [Blender](https://download.blender.org/release/Blender5.3/) | 5.3.1, exactly this one | Every picture: people, places, light, camera, motion blur. It also joins the pictures, subtitles and sound into the MP4 |
| Python | 3.13, with numpy and Pillow | The scripts for music and sounds, subtitles, covers, storyboards and checks |
| [FFmpeg](https://github.com/GyanD/codexffmpeg/releases/tag/9.1) | 9.1, full build | Cuts and converts video and sound, and measures the loudness |
| [ElevenLabs](https://elevenlabs.io) | your own account | The narrator's voice. It costs credits: this film's voice cost 626 |
| Git | newest | Gets this repository. Claude Code uses it too |

Blender and FFmpeg come from their makers' own pages, and `setup/install.py` checks them with the makers' checksums.

## Where everything is

| Folder | What it holds |
|---|---|
| `projects\` | One folder for each video: story, voice, scenes and checks |
| `renders\` | Your films. The folder appears with your first render |
| `notes\`, `script-pages\`, `My Fb Content\` and others | They come with the `stories` step, from `extras.zip` |
| `tools\guard\` | Stops a Blender run before it fills the memory |
| `setup\` | The setup and its test pictures |

Keep this layout: the scripts find `renders\`, `tools\` and your `.env` file from the project's place in it.

## How a story video goes through the editor

1. **Story.** Claude writes the script page: every line with its picture, the hook, the closing question, and the price of the voice. You correct it and say OK.
2. **Voice.** ElevenLabs speaks the script. A script measures the pauses and the stress of the words.
3. **Scenes.** Python scripts build the people and the places in Blender. No downloaded models, no AI pictures.
4. **Render.** Blender draws every frame at 1080 x 1920, 30 a second.
5. **Sound and subtitles.** Python makes the music, the sounds and the subtitles.
6. **Film.** Blender joins it all into one MP4. The check scripts look for jumps, flicker, wrong frames and loudness.
7. **Your OK.** You watch the draft, and you post the film yourself. Facebook wants its AI label on films with an AI voice.

## When something does not work

- **PowerShell does not know `winget`.** Install "App Installer" from the Microsoft Store, then open PowerShell again.
- **PowerShell does not know `git`.** Close PowerShell and open it again.
- **A line says NOT DONE.** Start `C:\ClaudeMove\INSTALL.cmd` again. It only does what is missing.
- **The Blender test fails, or its pictures are black.** Update the driver of the graphics card (NVIDIA, AMD or Intel), restart the PC, then `C:\ClaudeMove\INSTALL.cmd test`.
- **Anything else.** Start `claude` in `C:\ClaudeMove` and type `Read setup/install-report.txt and help me finish the setup`.

We made these films on a Mac. This Windows setup was tried in parts on the Mac, and not yet on a Windows PC.
