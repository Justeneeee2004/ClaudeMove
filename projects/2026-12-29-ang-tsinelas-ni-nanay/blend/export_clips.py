"""The film's shots as separate clips, for use in any editor: one silent MP4 a shot, without subtitles.

  python3 export_clips.py [--frames DIR] [--out DIR] [--shots S01,S24]

1080 x 1920, 30 fps, H.264 at a high quality (CRF 14), named by shot and by what it shows. The words that belong to the
picture (1, 2, 3, SABLAY!, SAPUL!, the score and the closing question) are built in the shots, so they stay. The frames are
those of render_shot.py, in one folder through film_links.py. Four encodes run at a time.
"""
import concurrent.futures
import os
import shutil
import subprocess
import sys

import timing as T

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DRAFTS = os.path.join(WORKSPACE, "renders", "drafts", "2026-12-29-ang-tsinelas-ni-nanay")
FFMPEG = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")
SHOWS = dict(S01="tsinelas-sa-hangin", S02="isandaang-guhit", S03="ako-si-buboy", S04="batas-naming-mga-bata", S05="puno-ng-aratiles",
             S06="buboy-lumingon-ka", S07="sablay", S08="sa-duyan", S09="dumaan-sa-ilong-ko", S10="ligo-sa-ulan", S11="sigaw-sa-ulan",
             S12="namatay-ang-ilaw", S13="brownout", S14="nanay-zero", S15="lumaki-ako", S16="sampung-hagis", S16b="mabait-na-aso", S17="tabi-anak",
             S18="lipad-ang-lata", S19="asintado-ka-pala", S20="sinong-may-sabi", S20b="sa-mata-ni-buboy", S21="may-ahas", S22="nahuhulog-na-niyog",
             S23="putol-na-kable", S23b="pinatay-ang-ilaw", S24="isandaang-hagis", S24b="gansa", S24c="paso", S24d="bisikleta", S24e="isandaang-tama",
             S25="bakit-hindi-mo-sinabi", S26="lagi-kong-sinasabi", S27="takot-pala", S28="hindi-ako-lumingon", S29="malabo-na-ang-mata",
             S29b="paalis-na-si-buboy", S30="lumingon-ka-ulit", S31="sapul-ako", S32="lumingon-ako", S33="walang-ahas", S33b="walang-niyog",
             S33c="si-nanay-lang", S34="patingin-ng-mukha-mo", S34b="tsinelas-sa-paa", S34c="mukha-ng-anak", S35="nanay-isandaan", S35b="isandaan-at-isa",
             S36="tanong")

args = sys.argv[1:]
opt = lambda n, d: args[args.index(n) + 1] if n in args else d  # noqa: E731
FRAMES, OUT = opt("--frames", os.path.join(DRAFTS, "film")), opt("--out", os.path.join(DRAFTS, "clips"))
ONLY = opt("--shots", "").split(",") if "--shots" in args else list(SHOWS)


def encode(shot):
    name, _, a, b = shot
    out = os.path.join(OUT, f"{name}_{SHOWS[name]}.mp4")
    subprocess.run([FFMPEG, "-v", "error", "-y", "-framerate", str(T.FPS), "-start_number", str(a), "-i", os.path.join(FRAMES, "film_%04d.png"),
                    "-frames:v", str(b - a + 1), "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "14", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", out], check=True)
    return out


def main():
    shots = [s for s in T.shots() if s[0] in ONLY]
    gone = [f for _, _, a, b in shots for f in range(a, b + 1) if not os.path.exists(os.path.join(FRAMES, f"film_{f:04d}.png"))]
    if gone:
        raise SystemExit(f"{len(gone)} frames not rendered yet, first {gone[:5]}")
    os.makedirs(OUT, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        made = list(pool.map(encode, shots))
    print(f"{len(made)} clips, {sum(map(os.path.getsize, made)) / 1e6:.0f} MB, in {OUT}")


if __name__ == "__main__":
    main()
