"""The film's edit, in Blender's video editor: tsinelas_edit.blend, put together from the rendered frames.

  Blender -b --factory-startup --python-exit-code 1 -P build_edit.py -- [--frames DIR] [--render] [--out DIR] [--percent 50] [--tag half]

Channels: 1 and 2 the shots (one image strip each, from <shot>/film_NNNN.png of render_shot.py: their numbers are the film's own frames),
3 the subtitles (make_graphics.py: one image per state, subs.json has the frames), 6 music, 7 ambience, 8 effects, 9 the narration (all
four from make_audio.py, on the film's clock and at their level in the mix: voice.wav is Ramon's take at -16 LUFS).
The words in the picture, the closing question too, are 3D letters in the shots.

With --render it writes the draft MP4 under renders/drafts/<project>/: the picture from the timeline, the sound mixed down as WAV and
mastered by FFmpeg to -14 LUFS with a true peak of at most -1 dB after the AAC encode. --percent 50 makes a half-size draft from the
preview frames; --tag adds a word to the file's name (its date and time stay in it, so no draft is ever written over).
"""
import datetime
import glob
import json
import math
import os
import shutil
import subprocess
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timing as T  # noqa: E402

PROJECT_ID = "2026-12-29-ang-tsinelas-ni-nanay"
PROJECT = os.path.dirname(HERE)
WORKSPACE = os.path.dirname(os.path.dirname(PROJECT))
DRAFTS = os.path.join(WORKSPACE, "renders", "drafts", PROJECT_ID)
SUBS = os.path.join(PROJECT, "assets", "graphics", "subs")
AUDIO = os.path.join(PROJECT, "assets", "audio")
FPS = T.FPS
TARGET, PEAK = -14.0, -2.2       # the film's loudness (LUFS) and its true peak before the AAC encode, which adds about 0.5 dB
HEADROOM = -6.0                  # dB: the timeline plays this much lower, so that voice and effects together never reach full scale

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: args[args.index(n) + 1] if n in args else d  # noqa: E731
FRAMES = os.path.abspath(opt("--frames", os.path.join(DRAFTS, "frames")))
OUT = os.path.abspath(opt("--out", DRAFTS))
OUT_BLEND = opt("--blend", os.path.join(HERE, "tsinelas_edit.blend"))
PERCENT = int(opt("--percent", 100))
FFMPEG = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")


def rel(path):
    return bpy.path.relpath(path, start=os.path.dirname(OUT_BLEND))


def measure(path):
    """(integrated loudness, true peak) of a sound or film file, by FFmpeg."""
    err = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    m = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
    return float(m["input_i"]), float(m["input_tp"])


def master(raw, out):
    """One gain for the whole film up to TARGET, with a limiter (at 192 kHz, so it sees the true peaks) that only touches the few loudest
    moments. The limiter takes a little loudness away, so the gain is found in a few rounds."""
    loud = measure(raw)[0]
    if not math.isfinite(loud) or loud < -40:
        raise RuntimeError(f"the sound mixed down from the timeline is silent or nearly so ({loud} LUFS)")
    gain = TARGET - loud
    for _ in range(4):
        chain = f"volume={gain:.3f}dB,aresample=192000,alimiter=limit={10 ** (PEAK / 20):.4f}:attack=3:release=70:level=false,aresample=48000"
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", raw, "-af", chain, "-c:a", "pcm_s24le", out], check=True)
        i, tp = measure(out)
        if abs(i - TARGET) < 0.08:
            break
        gain += TARGET - i
    print(f"master: gain {gain:.2f} dB, {i:.2f} LUFS, true peak {tp:.2f} dBTP")


def main():
    length = T.length()
    gone = [f for n, _, a, b in T.shots() for f in range(a, b + 1) if not os.path.exists(os.path.join(FRAMES, n, f"film_{f:04d}.png"))]
    if gone:
        raise RuntimeError(f"{len(gone)} frames not rendered yet, first {gone[:5]} in {FRAMES}")
    sc = bpy.context.scene
    sc.name = "Tsinelas_Edit"
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, PERCENT
    r.fps, r.fps_base = FPS, 1.0
    sc.frame_start, sc.frame_end = 1, length
    sc.view_settings.view_transform = "Standard"      # the shots already carry their look
    img = r.image_settings
    img.media_type = "VIDEO"
    img.file_format = "FFMPEG"
    ff = r.ffmpeg
    ff.format, ff.codec, ff.constant_rate_factor, ff.ffmpeg_preset = "MPEG4", "H264", "HIGH", "GOOD"
    ff.audio_codec, ff.audio_bitrate, ff.audio_mixrate, ff.audio_channels = "AAC", 192, 48000, "STEREO"
    se = sc.sequence_editor_create()
    strips = {}
    for i, (name, place, a, b) in enumerate(T.shots()):
        st = se.strips.new_image(name=f"{name}_{place}", filepath=os.path.join(FRAMES, name, f"film_{a:04d}.png"), channel=1 + i % 2, frame_start=a, fit_method="FIT")
        st.directory = rel(os.path.join(FRAMES, name)) + os.sep
        for f in range(a + 1, b + 1):
            st.elements.append(f"film_{f:04d}.png")
        st.frame_final_duration = b - a + 1
        strips[name] = st
        sc.timeline_markers.new(name, frame=a)
    with open(os.path.join(SUBS, "subs.json")) as fh:
        states = json.load(fh)
    for f0, f1, png in states:
        cs = se.strips.new_image(name=png[:-4], filepath=os.path.join(SUBS, png), channel=3, frame_start=f0, fit_method="ORIGINAL")
        cs.directory = rel(SUBS) + os.sep
        cs.frame_final_duration = f1 - f0
        cs.blend_type = "ALPHA_OVER"
    head = 10 ** (HEADROOM / 20)                     # make_audio.py wrote all four at their level in the mix
    for ch, name, path in ((6, "music", "music.wav"), (7, "ambience", "ambience.wav"), (8, "sfx", "sfx.wav"), (9, "narration", "voice.wav")):
        path = os.path.join(AUDIO, path)
        snd = se.strips.new_sound(name=name, filepath=path, channel=ch, frame_start=1)
        snd.volume = head
        snd.sound.filepath = rel(path)
        if snd.frame_final_end > length + 1:
            snd.frame_final_end = length + 1
    sc["story"] = PROJECT_ID
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, relative_remap=True)
    for snd in bpy.data.sounds:                      # until the file had a place on disk, // meant the folder Blender was started in
        snd.filepath = snd.filepath
    print(f"saved {OUT_BLEND}: {length} frames, {len(strips)} shots, {len(states)} subtitle states")
    if "--render" not in args:
        return
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    name = f"{PROJECT_ID}_{stamp}" + (f"_{opt('--tag', '')}" if '--tag' in args else "")
    os.makedirs(OUT, exist_ok=True)
    raw, mastered = os.path.join(OUT, name + "_raw.wav"), os.path.join(OUT, name + "_master.wav")
    bpy.ops.sound.mixdown(filepath=raw, container="WAV", codec="PCM", format="S24", mixrate=48000)      # first: a fault in the sound stops here
    master(raw, mastered)
    r.filepath = os.path.join(OUT, name + "_")
    bpy.ops.render.render(animation=True)
    made = sorted(glob.glob(os.path.join(OUT, name + "_*.mp4")))
    if not made:
        raise RuntimeError("no MP4 written")
    final = os.path.join(OUT, name + ".mp4")
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", made[-1], "-i", mastered, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", "-t", f"{length / FPS:.3f}", final], check=True)
    i, tp = measure(final)
    print(f"film: {i:.2f} LUFS, true peak {tp:.2f} dBTP")
    os.remove(raw)
    os.remove(mastered)
    os.remove(made[-1])
    print("wrote", final)
    if abs(i - TARGET) > 0.5 or tp > -1:
        raise RuntimeError("the film's sound is not at its level")


main()
