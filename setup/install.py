"""install.py: sets up the video editor on a Windows PC. INSTALL.cmd starts it. Start it again at any time: it goes on where it stopped.

  INSTALL.cmd              every step below, in this order
  INSTALL.cmd tools test   only these steps
  INSTALL.cmd stories      the files of our stories (not part of a normal run)

  tools     Git, Blender 5.3.1, FFmpeg 9.1, Python 3.13 with numpy and Pillow, Claude Code
  key       opens the .env file for your own ElevenLabs key; this script never reads that file
  test      renders four frames of the example film with Blender and compares them with ours
  stories   downloads 5.4 GB in 16 zips and unpacks them into projects, renders, notes and the other folders

What was done, and what was not, is in setup/install-report.txt. Standard library only.
"""
import concurrent.futures
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import zipfile

NT = os.name == "nt"
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT = os.path.join(KIT, "projects", "2026-12-29-ang-tsinelas-ni-nanay")
BIN = os.path.join(os.path.expanduser("~"), ".local", "bin")
PROGRAMS = os.environ.get("ProgramFiles", r"C:\Program Files")
BLENDER = os.path.join(PROGRAMS, "Blender Foundation", "Blender 5.3", "blender.exe") if NT else "/Applications/Blender.app/Contents/MacOS/Blender"
INSTALLERS = {      # from their makers' own pages, with the checksums the makers publish
    "blender-5.3.1-windows-x64.msi": ("https://download.blender.org/release/Blender5.3/", "7fee8f729b655c758097c70800d0e9c582f7308b6c619647d1cf0bfbe423e8b0"),
    "ffmpeg-9.1-full_build.zip": ("https://github.com/GyanD/codexffmpeg/releases/download/9.1/", "f9a83be8f97b8989a223a15e4af234accd0842bacf7c126af5a3aae759785e48")}
STORIES = "https://github.com/Justeneeee2004/ClaudeMove/releases/download/stories/"
REPORT = os.path.join(KIT, "setup", "install-report.txt")
rows = []


class Stop(Exception):
    """A step cannot go on; the text tells the user what to do."""


def say(state, text):
    rows.append((state, text))
    print(f"  {state:9} {text}", flush=True)
    with open(REPORT, "a", encoding="utf-8") as fh:
        fh.write(f"{state:9} {text}\n")


def out(*cmd):
    """What a program prints, or nothing when it is not there."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
    except (OSError, TypeError):
        return ""


def go(*cmd, **kw):
    """Runs a program in this window; its exit code."""
    try:
        return subprocess.run(cmd, **kw).returncode
    except (OSError, TypeError) as e:
        print("   ", e)
        return 1


def find(name, *places):
    return next((p for p in places if os.path.isfile(p)), None) or shutil.which(name)


def git():
    return find("git", os.path.join(PROGRAMS, "Git", "cmd", "git.exe"))


def uv():
    return find("uv", os.path.join(BIN, "uv.exe"))


def claude():
    return find("claude", os.path.join(BIN, "claude.exe"))


def powershell(command):
    return go("powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command)


def get(name, quiet=False):
    """The path of an installer, whole and checked. It is downloaded only when it is not here yet."""
    url, want = INSTALLERS[name]
    path = os.path.join(KIT, "installers", name)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def whole():
        if not os.path.isfile(path):
            return False
        with open(path, "rb") as fh:
            return hashlib.file_digest(fh, "sha256").hexdigest() == want
    for how in (["-C", "-"], []):                               # first goes on with a download that was cut off, then starts again from zero
        if not whole():
            if not quiet:
                print(f"  Downloading {name}")
            go("curl", "-fL", "--retry", "5", *(["-sS"] if quiet else []), *how, "-o", path, url + name)
    if not whole():
        raise Stop(f"{name} did not arrive whole. Check the internet, then start INSTALL.cmd again.")
    return path


def arrivals(jobs, folder):
    """The jobs of a pool in their order, each one as soon as it is done; until then a line with the gigabytes that are here."""
    size = 0
    for n, job in enumerate(jobs):
        while not job.done():
            time.sleep(1)
            here = sum(os.path.getsize(e.path) for e in os.scandir(folder) if e.name.endswith(".zip"))
            print(f"\r  {(size + here) / 1e9:.1f} GB downloaded, {n} of {len(jobs)} files unpacked ", end="", flush=True)
        if job.exception():
            print("\n  One file did not arrive. The other downloads finish first, so that they are not lost.", flush=True)
        size += os.path.getsize(job.result())
        yield job.result()
    print()


# ---- the steps

def tools():
    if not git():
        go("winget", "install", "-e", "--id", "Git.Git", "--accept-source-agreements", "--accept-package-agreements")
    v = out(git(), "--version")
    say("ok" if v else "NOT DONE", v or "Git: type  winget install -e --id Git.Git")

    def blender():
        return (out(BLENDER, "--version").splitlines() or ["no Blender"])[0]
    if blender() != "Blender 5.3.1":
        path = get("blender-5.3.1-windows-x64.msi")
        print("  Installing Blender. Click Yes when Windows asks.")
        powershell(f"Start-Process msiexec.exe -Verb RunAs -Wait -ArgumentList '/i \"{path}\" /passive /norestart'")
    say("ok" if blender() == "Blender 5.3.1" else "NOT DONE", f"{blender()} (needed: Blender 5.3.1) in {BLENDER}")

    ffmpeg = os.path.join(BIN, "ffmpeg.exe" if NT else "ffmpeg")
    if "version 9.1" not in out(ffmpeg, "-version")[:40]:
        with zipfile.ZipFile(get("ffmpeg-9.1-full_build.zip")) as z:
            os.makedirs(BIN, exist_ok=True)
            for n in ("ffmpeg.exe", "ffprobe.exe"):
                with z.open(f"ffmpeg-9.1-full_build/bin/{n}") as a, open(os.path.join(BIN, n), "wb") as b:
                    shutil.copyfileobj(a, b, 1 << 20)
    v = out(ffmpeg, "-version")[:18]
    say("ok" if v == "ffmpeg version 9.1" else "NOT DONE", f"{v or 'no FFmpeg'} (needed: 9.1) in {BIN}")

    if go(uv(), "python", "install", "3.13", "--default"):
        go(uv(), "python", "install", "3.13", "--default", "--preview")
    v = out(uv(), "run", "--no-project", "--python", "3.13", "--with", "numpy", "--with", "pillow", "python", "-c",
            "import sys, numpy, PIL; print('Python', sys.version.split()[0], 'with numpy', numpy.__version__, 'and Pillow', PIL.__version__)")
    say("ok" if v.startswith("Python 3.13") else "NOT DONE", v or "Python with numpy and Pillow")

    if not claude() and NT:
        powershell("irm https://claude.ai/install.ps1 | iex")
    v = out(claude(), "--version")
    say("ok" if v else "NOT DONE", f"Claude Code {v}" if v else "Claude Code: type  irm https://claude.ai/install.ps1 | iex   in PowerShell")


def key():
    path = os.path.join(KIT, ".env")
    if os.path.exists(path):
        return say("ok", f"{path} is there (not read)")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("ELEVENLABS_API_KEY=\n")
    if NT:
        subprocess.Popen(["notepad.exe", path])
    say("YOU", f"paste your own ElevenLabs key into {path} after ELEVENLABS_API_KEY= , save, close (only the voice needs it)")


def test():
    ref = os.path.join(KIT, "setup", "test")
    pc = os.path.join(ref, "pc")
    full = pc.replace("\\", "/")
    os.makedirs(os.path.join(pc, "base"), exist_ok=True)

    def blend(log, *args):
        log = os.path.join(pc, log)
        if go(sys.executable, os.path.join(KIT, "tools", "guard", "guard.py"), "24", log, "--", BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", *args, cwd=PROJECT):
            raise Stop(f"Blender stopped. The end of {log} says why. An old driver of the graphics card is the usual reason.")
        return log
    for s in ("bakuran", "kalye"):
        if not os.path.exists(os.path.join(pc, "base", s + ".blend")):
            print(f"  building the set {s} (on our Mac: about a minute)")
            blend(f"base_{s}.log", "-P", "blend/saligan.py", "--", full + "/base", s)
    print("  rendering four frames of Ang Tsinelas ni Nanay (the first time takes longer: Blender prepares the graphics card)")
    log = blend("render.log", "-P", "blend/render_shot.py", "--", "S01,S12,S16,S34", "--base", full + "/base", "--out", full, "--at", ".5", "--redo")
    with open(log, encoding="utf-8", errors="replace") as fh:
        seconds = [float(x) for x in re.findall(r"RENDERED S\d+ 1 frames ([\d.]+) s", fh.read())[-4:]]
    away = []
    for f in ("S01/film_0052", "S12/film_1156", "S16/film_1580", "S34/film_3527"):
        line = out(uv(), "run", "--no-project", "--python", "3.13", "--with", "numpy", "--with", "pillow", "python", os.path.join(KIT, "setup", "compare_frames.py"),
                   os.path.join(ref, "mac", f.split("/")[1] + ".png"), os.path.join(pc, *(f + ".png").split("/")))
        print(f"  {f}: {line}")
        away.append(float((re.findall(r"mean difference ([\d.]+)", line) or ["99"])[0]))
    say("ok" if max(away) < 2 else "NOT DONE", f"four frames of the example film: mean difference from ours {min(away):.2f} to {max(away):.2f} of 255 (under 2 is the same picture; both sets are in {ref}, folders mac and pc)")
    say("ok", f"speed: {min(seconds):.1f} to {max(seconds):.1f} s for a frame and the one before it (our Mac mini M4 Pro: 2.9 to 5.9 s)")


def stories():
    if shutil.disk_usage(KIT).free < 10e9:
        raise Stop("the stories need 10 GB of free space on this drive")
    with open(os.path.join(KIT, "setup", "stories.txt"), encoding="utf-8") as fh:
        INSTALLERS.update({name: (STORIES, checksum) for checksum, name in map(str.split, fh)})
    names = [n for n, (url, _) in INSTALLERS.items() if url == STORIES]
    folder = os.path.join(KIT, "installers")
    os.makedirs(folder, exist_ok=True)
    left = [n for n in names if not os.path.exists(os.path.join(folder, n + ".done"))]
    with concurrent.futures.ThreadPoolExecutor(16) as pool:     # all at once: GitHub gives one connection only about 1 MB/s
        for path in arrivals([pool.submit(get, n, True) for n in left], folder):
            with zipfile.ZipFile(path) as z:
                z.extractall(KIT)
            open(path + ".done", "w").close()                   # so that a second start does not write over files you have changed
            os.remove(path)
    say("ok", f"{len(names)} zips unpacked in {KIT}. README.md, 'All stories', says what is what")


STEPS = {"tools": tools, "key": key, "test": test, "stories": stories}


def main():
    sys.stdout.reconfigure(line_buffering=True)                 # keeps our lines and the programs' lines in order
    names = sys.argv[1:] or ["tools", "key", "test"]
    if any(n not in STEPS for n in names):
        raise SystemExit(__doc__)
    if not NT and not set(names) <= {"test", "stories"}:
        raise SystemExit("INSTALL.cmd is for Windows. On a Mac install Blender 5.3.1, FFmpeg and uv yourself; then this checks them:  uv run --no-project --python 3.13 setup/install.py test")
    if NT and platform.machine().upper() != "AMD64":
        raise SystemExit(f"This setup is for PCs with an Intel or AMD processor; this one is {platform.machine()}.")
    os.environ["PATH"] = os.pathsep.join([BIN, os.path.join(PROGRAMS, "Git", "cmd"), os.environ["PATH"]])
    with open(REPORT, "a", encoding="utf-8") as fh:
        fh.write(f"\nSetup of the video editor, {time.strftime('%Y-%m-%d %H:%M')}, steps: {' '.join(names)}\n")
    for n in names:
        print(f"\n== {n}", flush=True)
        try:
            STEPS[n]()
        except Stop as e:
            say("NOT DONE", f"{n}: {e}")
        except Exception as e:                                  # one broken step must not hide what the others did
            say("NOT DONE", f"{n}: {type(e).__name__}: {e}")
    print("\n" + "=" * 70 + "\n" + "\n".join(f"{s:9} {t}" for s, t in rows))
    if any(s == "NOT DONE" for s, _ in rows):
        print("\nStill open: the lines that say NOT DONE. Start INSTALL.cmd again: it only does what is missing. EDITOR-SETUP.md has help.")
    else:
        print(f"\nThe editor is ready. To make a story, open a new PowerShell window and type:\n\n  cd {KIT}\n  claude\n\nREADME.md says what to ask Claude first.")
    print(f"\nThe same list is in {REPORT}")


if __name__ == "__main__":
    main()
