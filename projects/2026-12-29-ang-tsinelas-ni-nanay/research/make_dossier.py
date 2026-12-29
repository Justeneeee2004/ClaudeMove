"""Writes the story dossier the user gets with the film. The story is fiction, so it takes the place of the master prompt's research
dossier: the story and the hints that lead to its twist, the few real details in it with their sources, what is invented, the words that
stand in the pictures, the other ideas, how the film was made, and what nobody has checked. The facts come from ../story.py, so they are the
ones the script was approved with.

  python3 -B research/make_dossier.py       writes research/dossier.html and ang-tsinelas-ni-nanay-dossier.pdf beside STORY.md

The PDF is printed by the headless Chrome that HyperFrames keeps in ~/.cache/hyperframes. Nothing is loaded from the internet.
"""
import glob
import html
import os
import pathlib
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
import story as S  # noqa: E402

MADE = [
    ("Pictures.", "Every shot is modelled, lit and rendered in Blender 5.3 (EEVEE): two sets made by script, the yard with the house, the aratiles "
     "tree, the hammock and the chalk wall, and the street before the gate, in the rain, at the fiesta and before sunrise. No photo, stock footage or "
     "AI picture is used, and no real person's likeness."),
    ("People.", "Blocky toy figures of our own design, new for this film: eyes, lids, brows, cheeks, teeth and tongue are modelled and move one by one. "
     "Buboy, Nanay and everybody else are invented. No Roblox characters, logos or names."),
    ("The three throws.", "Each one is seen twice. In the first half the picture leaves out what the slipper hits; you only hear a dull sound. After the "
     "twist we stand on the other side of the same place, and the same throw ends in a clear ring."),
    ("Voice.", "Ramon, an ElevenLabs v4 voice, one take of the approved script (626 credits). The voice is AI, so the reel needs Meta's AI label."),
    ("Music and sound.", "Made by our own program (numpy), without samples: a small guitar, a whistle, and a tin can as a drum. The slipper has its own "
     "sound, whup, whup, whup. “Lumingon ka” has four notes; the tune starts them again and again, and only shot 34 finishes them. Everything stops "
     "three times: after the twist, after “hindi ako lumingon”, and after “anak”, when he puts the slipper on her foot."),
    ("Type.", "Inter (SIL Open Font License) for the subtitles, the words in the pictures and the cover."),
]
# words and numbers in the pictures that nobody speaks
SCREENS = [
    ("On the wall, in chalk", "NANAY and BUBOY over the two columns, a zero, a hundred marks in bundles of five, and at the end 100 and 101"),
    ("In yellow", "1, 2 and 3 for the three throws, SAPUL! five times (shots 18, 21, 22, 23 and 31), and 100 under NANAY in shot 24"),
    ("In red", "SABLAY! three times (shots 7, 9 and 13)"),
    ("On a house", "SARI-SARI STORE. It was not on the page you approved"),
]
ADDED = [
    "Shot 4: the wash tub stands on a crate, so that the children can sit behind it like a court.",
    "Shot 11: two swells of blue light instead of one flash. A hard flicker on her face looked like a fault in the video.",
    "Shots 12 and 23: the slipper skips once on the water before it hits the switch.",
    "Shot 19: Nanay dusts off her hands and stands there with one bare foot, instead of putting the slipper on again.",
    "Shot 26: she smooths the neck of his T-shirt, because he wears no collar.",
    "Shot 28: she kneels, breathes out and wipes her eyes. Her walk to fetch the slipper did not fit into the time.",
    "Shot 34: after her sentence we see her foot, the slipper and his hands, then his face through her eyes, first blurred, then sharp.",
]
OPEN = [
    "No fluent speaker except you has read the Tagalog, and nobody has heard it. The stress of the words in voice/say_it.txt was checked by our "
    "script only.",
    "The sound was measured, not heard: loudness, true peak and how far the voice stands above the rest in every subtitle.",
    "Nobody has watched the film play. Claude looked at still frames only.",
    "Whether one switch on a post can turn off a whole street anywhere. In this toy world it has to be one big lever.",
    "Whether the same story has been told before. Seven searches found no film, advert or post with this twist, which does not prove that there is none.",
    "Most sources were read as search excerpts or short quotes, not page by page.",
]
e = lambda t: html.escape(str(t), quote=True)  # noqa: E731
links = lambda items: "".join(f'<li><a href="{e(u)}">{e(t)}</a></li>' for t, u in items)  # noqa: E731

CSS = """
@font-face{font-family:Film;src:url('../assets/fonts/Inter-ExtraBold.ttf')}
@page{size:A4;margin:15mm 16mm 16mm 16mm}
*{box-sizing:border-box}
body{margin:0;font:10.2pt/1.43 Charter,Georgia,serif;color:#1f2632;-webkit-print-color-adjust:exact;print-color-adjust:exact}
h1,h2,b,.n,th{font-family:Film,sans-serif;font-weight:800}
h1{font-size:33pt;line-height:1.02;letter-spacing:-.02em;margin:0 0 3mm}
h2{font-size:15pt;line-height:1.2;margin:7.5mm 0 2.2mm;break-after:avoid}
.keep{break-inside:avoid}
p{margin:0 0 2.4mm;max-width:168mm}
.top{background:#142340;color:#fff;margin:0 0 6mm;padding:9mm 9mm 8mm}
.top p{margin:0;color:#dbe3f2}
.wall{position:relative;width:76mm;height:30mm;margin:0 0 7mm;border-radius:.6mm;background:#6f6d69 repeating-linear-gradient(0deg,transparent 0 9.4mm,#8b8882 9.4mm 10mm)}
.wall u{position:absolute;top:2.6mm;font:800 8.6pt/1 Film,sans-serif;color:#f4f2ec;text-decoration:none}
.wall b{position:absolute;left:6mm;top:9mm;font:800 34pt/1 Film,sans-serif;color:#ffc414}
.wall i{position:absolute;width:.55mm;height:5.2mm;background:#f4f2ec}
.wall s{position:absolute;width:7.4mm;height:.55mm;background:#f4f2ec;transform:rotate(-24deg)}
a{color:#0b5a7c;text-decoration:none;border-bottom:.25mm solid #9cc3d3}
ul{margin:0;padding:0;list-style:none}
.src li{display:inline}
.src li+li:before{content:"; "}
.fact{display:grid;grid-template-columns:25mm 1fr;break-inside:avoid}
.n{background:#142340;color:#fff;font-size:10pt;line-height:1.5;text-align:center;padding:3.4mm 0}
.n span{display:block}
.fact>div+div{padding:3mm 0 3.6mm 6mm;border-bottom:.25mm solid #ccd4e0}
.fact .say{font-family:Film;font-size:10pt;line-height:1.35;margin-bottom:1.2mm}
.fact p{margin-bottom:1.2mm}
.src{font-size:9.2pt;line-height:1.4}
table{border-collapse:collapse;width:100%}
th{text-align:left;font-size:9.4pt;padding:0 4mm 1.6mm 0;border-bottom:.5mm solid #142340}
td{vertical-align:top;padding:1.6mm 4mm 1.6mm 0;border-bottom:.25mm solid #ccd4e0}
tr{break-inside:avoid}
td:first-child{font-family:Film;font-size:9.4pt;line-height:1.4;width:52mm}
.list li{margin:0 0 1.5mm;break-inside:avoid;max-width:170mm}
b{font-size:9.6pt}
"""


def film(t):
    """The approved words of story.py, where the finished film has gone another way."""
    return t.replace("A blue flash lights Nanay's face.", "Twice a blue light swells on Nanay's face.").replace("and I would put one line about it in the caption", "and the caption has one line about it")


def page():
    many = lambda n: f"Shot {n[0]}" if len(n) == 1 else "Shots " + ", ".join(map(str, n[:-1])) + f" and {n[-1]}"  # noqa: E731
    lst = lambda items: "<ul class='list'>" + "".join(f"<li>{e(t)}</li>" for t in items) + "</ul>"  # noqa: E731
    marks = "".join(f'<i style="left:{43 + 9.6 * c + 1.5 * k:.1f}mm;top:{9.5 + 9.6 * r:.1f}mm"></i>' for r in range(2) for c in range(3) for k in range(4))
    marks += "".join(f'<s style="left:{41.8 + 9.6 * c:.1f}mm;top:{12 + 9.6 * r:.1f}mm"></s>' for r in range(2) for c in range(3))      # his marks in bundles of five
    o = [f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{e(S.TITLE)}: story dossier</title><style>{CSS}</style><body>',
         f'<div class="top"><div class="wall"><u style="left:6mm">NANAY</u><u style="left:43mm">BUBOY</u><b>101</b>{marks}</div><h1>{e(S.TITLE)}</h1><p>Story dossier for the reel. Fiction, written for this film.<br>'
         f'{e(S.PLACE)}.<br>{e(S.DATES)}.<br>Sources read on 29 December 2026.</p></div>',
         "<h2>The story</h2>", f'<p>{e(" ".join(S.SUMMARY))}</p>',
         f"<p><b>Hook.</b> {e(S.HOOKS[0][0])}<br><b>Closing question.</b> {e(S.QUESTIONS[0][0])}</p>",
         "<h2>The hints on the way to the twist</h2><p>Nobody points at them. They are there for people who watch the film a second time.</p>",
         "<table><tr><th>Where</th><th>What</th></tr>"]
    o += [f"<tr><td>{many(n)}</td><td>{e(film(c))}</td></tr>" for n, c in S.CLUES]
    o.append("</table><h2>The real details in it</h2><p>A fiction still leans on real things. On the left the shots that use them, then the words of "
             "the film, the evidence and the sources.</p>")
    for shots, claim, proof, src in S.FACTS:
        nums = "".join(f"<span>S{n:02d}</span>" for n in shots)
        said = " / ".join(S.LINES[n - 1]["text"] for n in shots)
        o.append(f'<div class="fact"><div class="n">{nums}</div><div><p class="say">{e(said)}</p><p>{e(claim)} {e(film(proof))}</p>'
                 f'<ul class="src">{links(src)}</ul></div></div>')
    o.append("<h2>What is invented</h2>" + lst(S.DRAMATISED[:-1]))
    o.append("<h2>Left out on purpose</h2>" + lst(S.LEFT_OUT))
    o.append("<h2>Words in the pictures</h2><p>They can be read in the film but nobody speaks them. All of them were on the script page you approved, except the sign of the "
             "store.</p><table><tr><th>Where</th><th>What it says</th></tr>")
    o += [f"<tr><td>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in SCREENS]
    o.append("</table><h2>What the pictures add</h2>" + lst(ADDED))
    o.append("<h2>How it was made</h2><ul class='list'>" + "".join(f"<li><b>{e(a)}</b> {e(b)}</li>" for a, b in MADE) + "</ul>")
    o.append("<div class='keep'><h2>Story ideas weighed</h2><table><tr><th>Idea</th><th>Why or why not</th></tr>")
    o += [f"<tr><td>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in S.TOPICS]
    o.append("</table></div>")
    o.append("<div class='keep'><h2>What nobody has checked</h2>" + lst(OPEN) + "</div></body></html>")
    return "\n".join(o)


def main():
    src, out = os.path.join(HERE, "dossier.html"), os.path.join(PROJECT, "ang-tsinelas-ni-nanay-dossier.pdf")
    with open(src, "w", encoding="utf-8") as fh:
        fh.write(page())
    shells = glob.glob(os.path.expanduser("~/.cache/hyperframes/chrome/chrome-headless-shell/*/chrome-headless-shell-*/chrome-headless-shell*"))
    chrome = sorted(shells, key=lambda p: [int(x) for x in re.findall(r"\d+", p.replace(os.sep, "/").split("chrome-headless-shell/")[1].split("/")[0])])[-1]
    subprocess.run([chrome, "--no-pdf-header-footer", f"--print-to-pdf={out}", pathlib.Path(src).as_uri()], check=True, capture_output=True, timeout=60)
    print(f"dossier: {len(S.FACTS)} real details, {os.path.getsize(out) / 1024:.0f} KB: {out}")


if __name__ == "__main__":
    main()
