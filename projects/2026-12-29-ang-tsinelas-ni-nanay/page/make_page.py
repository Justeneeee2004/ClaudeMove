"""Writes everything a reader needs from story.py: narration.txt, the text for the voice, STORY.md and the script page to correct.
Copied from an earlier film; new here: the look test (pictures and the first shot as a clip, from renders/drafts/<project>/look) and why people may stay.

  python3 page/make_page.py OUT_DIR        OUT_DIR/ang-tsinelas-ni-nanay-script.html is one file, it works without the internet
  python3 page/make_page.py --story        only STORY.md, with the times of the finished film (blend/timing.py) and what it shows (FILM_FIX)
"""
import base64
import html
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path[:0] = [HERE, PROJECT, os.path.join(PROJECT, "voice")]
import predict as P  # noqa: E402
import story as S  # noqa: E402

START, LEAD, HOLD, CREDITS = 0.15, 0.10, 2.75, 0.4   # the voice begins here; a shot starts this long before its first word; the last shot holds this long; credits a character
SMALL = {w: w for w in "ang at ba kay kung lang may na ni nga pa po raw rin sa si".split()} | {"ng": "nang", "mga": "ma-NGA", "ko": "ko", "ka": "ka"}
VOICE_TEXT = [("'Nay", "Nay"), ("sino'ng", "sinong")]
CREDITS_LEFT = "`voice/elevenlabs.py status` says how many are left"
TAKE_CREDITS = 626                             # what the chosen take cost, once it is made
SLUG, TWIST = "ang-tsinelas-ni-nanay", "“Anak, sino'ng may sabing ikaw ang inaasinta ko?”"
LOOK = os.path.join(os.path.dirname(os.path.dirname(PROJECT)), "renders", "drafts", os.path.basename(PROJECT), "look")
SIDES = {"yard": "The yard", "wall": "The chalk wall", "street": "The street", "truth": "The same places, from behind", "today": "Today"}
ENDS = ".,:;?!”"
esc = lambda s: html.escape(s, quote=True)  # noqa: E731
bare = lambda w: re.sub(r"[^\w\-']", "", w).lower()  # noqa: E731
clock = lambda s: f"{int(s + .5) // 60}:{int(s + .5) % 60:02d}"  # noqa: E731


def narration():
    parts = {}
    for r in S.LINES:
        parts.setdefault(r["part"], []).append(r["text"])
    return "\n\n".join(" ".join(p) for p in parts.values()) + "\n"


def voice_text():
    out, last = [], None
    for r in S.LINES:
        t = r["text"]
        for a, b in VOICE_TEXT:
            t = t.replace(a, b)
        t = (r["tag"] + " " if r.get("tag") else "") + t
        out.append(("\n\n" if last is not None and r["part"] != last else " " if out else "") + t)
        last = r["part"]
    text = "".join(out) + "\n"
    assert not re.search(r"\d", text), "a number is still in digits: add it to VOICE_TEXT"
    return text


def times():
    """Start and end of every shot, and when each line is spoken: [(start, end, first word, last word)]. The planned silences are added."""
    said, rows, k, more = P.predict(narration(), START), [], 0, 0.0
    for r in S.LINES:
        n, a = 0, said[k][2]
        while n < len(r["text"].split()):
            n += len(said[k][1].split())
            b = said[k][3]
            k += 1
        assert n == len(r["text"].split()), r["text"]
        rows.append((a + more, b + more))
        more += r.get("hold", 0)
    starts = [0.0] + [a - LEAD for a, _ in rows[1:]] + [rows[-1][1] + HOLD]
    return [(starts[i], starts[i + 1], a, b) for i, (a, b) in enumerate(rows)]


def film_times():
    """Start and end of every line's shot in the finished film and its first word, from the measured voice (blend/timing.py). A line with two shots has S20 and S20b."""
    sys.path.insert(0, os.path.join(PROJECT, "blend"))
    import timing as T
    span = {}
    for name, _, a, b in T.shots():
        q = span.setdefault(name[:3], [(a - 1) / T.FPS, b / T.FPS])
        q[1] = b / T.FPS
    return [(*q, (T.word(i, 0) - 1) / T.FPS) for i, q in enumerate(span.values())]


def say_line(text, table):
    out = []
    for w in text.split():
        tail = w[len(w.rstrip(ENDS)):]
        head = "“" if w.startswith("“") else ""
        k = bare(w)
        s = table.get(k) or SMALL.get(k)
        if s is None:
            raise SystemExit(f"no way to say “{w}”: add it to voice/say_it.txt")
        out.append(head + (s if tail else s.replace("’", "")) + tail)
    return " ".join(out)


def say_table():
    rows = [ln.strip().split("|") for ln in open(os.path.join(PROJECT, "voice", "say_it.txt"), encoding="utf-8") if ln.strip() and not ln.startswith("#")]
    return {r[0]: r[2] for r in rows}


# ---- the page
def score():
    """The chalk wall: a zero for Nanay, a hundred marks for Buboy."""
    def bundle(i):
        x, y, q = 176 + i % 10 * 41, 44 + i // 10 * 44, lambda k: ((i * 7 + k * 5) % 5 - 2) * .6                      # q: no hand draws twice the same
        return "".join(f"M{x + 7 * k + q(k):.1f} {y + q(k + 2):.1f}l{q(k + 1):.1f} 30" for k in range(4)) + f"M{x - 4} {y + 24 + q(1):.1f}L{x + 27} {y + 5 + q(3):.1f}"
    return ('<svg class="score" viewBox="0 0 590 136" role="img" aria-label="Chalk marks on a wall: Nanay zero, Buboy a hundred"><text x="4" y="24">NANAY</text><path d="M44 58c-18 2-25 22-19 40 6 17 27 18 34 2 7-17 2-43-17-42"/>'
            f'<text x="172" y="24">BUBOY</text><path d="{"".join(bundle(i) for i in range(20))}"/></svg>')


def data(name):
    """A file of the look test as a data address, so the page stays one file."""
    kind = {"jpg": "image/jpeg", "mp4": "video/mp4"}[name.rsplit(".", 1)[1]]
    with open(os.path.join(LOOK, name), "rb") as fh:
        return f"data:{kind};base64," + base64.b64encode(fh.read()).decode()


def strip(ts):
    """The film as one strip: every shot as wide as it is long, in the colour of its place."""
    end = ts[-1][1]
    shots = "".join(f'<a class="{r["side"]}" href="#line-{i}" style="flex-grow:{t[1] - t[0]:.2f}" title="{clock(t[2])} {esc(r["text"])}" aria-label="Line {i}, {SIDES[r["side"]]}"></a>' for i, (r, t) in enumerate(zip(S.LINES, ts), 1))
    at = next(t[2] for r, t in zip(S.LINES, ts) if r["text"] == TWIST)
    ticks = "".join(f'<span style="left:{100 * s / end:.2f}%">{clock(s)}</span>' for s in range(0, int(end), 30))
    return f'<div class="strip"><p class="flag" style="left:{100 * at / end:.2f}%">The twist</p><div class="shots">{shots}</div><div class="ticks" aria-hidden="true">{ticks}</div></div>'


def links(items):
    return "".join(f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in items)


def options(name, items, first):
    out = []
    for i, it in enumerate(items):
        t = P.predict(it[0], 0.0)[-1][3]
        extra = f'<span class="dim">First picture: {esc(it[1])}</span>' if len(it) == 3 else ""
        out.append(f'<label class="option"><input type="radio" name="{name}" value="{"ABC"[i]}"{" checked" if i == 0 else ""}><span class="pick"><b lang="tl">{esc(it[0])}</b>'
                   f'<span class="dim">About {t:.1f} seconds, {len(it[0].split())} words{first if i == 0 else ""}</span>{extra}<span>{esc(it[-1])}</span></span></label>')
    return "\n".join(out)


def choices():
    out = []
    for k, (q, items) in enumerate(S.CHOICES):
        opts = "".join(f'<label class="option"><input type="radio" name="story-{k}" value="{"ABC"[i]}"{" checked" if i == 0 else ""}><span class="pick"><b>{esc(t)}</b><span>{esc(why)}</span></span></label>'
                       for i, (t, why) in enumerate(items))
        out.append(f'<li class="choice" data-q="{esc(q)}"><h3>{esc(q)}</h3>{opts}</li>')
    return "\n".join(out)


def word(kind, item):
    w, say, why = item
    at = [i + 1 for i, r in enumerate(S.LINES) if re.search(r"(?<![\w\-'])" + re.escape(w) + r"(?![\w\-'])", r["text"], re.I)]
    if not at:
        raise SystemExit(f"{w} is not in the script")
    where = "Line " + str(at[0]) if len(at) == 1 else "Lines " + ", ".join(map(str, at))
    return (f'<li class="word" data-word="{esc(w)}" data-say="{esc(say)}" data-where="{where}" data-why="{esc(why)}"><div class="head"><b lang="tl">{esc(w)}</b><span class="say" lang="tl">{esc(say)}</span><a href="#line-{at[0]}">{where}</a></div>'
            f'<p>{esc(why)}</p><div class="judge"><label><input type="radio" name="{kind}-{bare(w)}" value="right"> Right</label><label><input type="radio" name="{kind}-{bare(w)}" value="wrong"> Wrong</label>'
            f'<input type="text" name="{kind}-{bare(w)}-note" lang="tl" spellcheck="false" placeholder="How you say it" aria-label="How you say {esc(w)}"></div></li>')


def page():
    tab, ts = say_table(), times()
    credits = math.ceil(len(voice_text().strip()) * CREDITS)
    again = sorted((len(r["text"]) + len("[Filipino accent] ")) * CREDITS for r in S.LINES)
    lines, shots, last = [], [], None
    for i, (r, t) in enumerate(zip(S.LINES, ts), 1):
        if r["part"] != last:
            end = next((x[0] for x, q in zip(ts, S.LINES) if q["part"] == r["part"] + 1), ts[-1][1])
            lines.append(f'<li class="part"><h3>{esc(S.PARTS[r["part"]][0])}</h3><span class="dim">{clock(t[0])} to {clock(end)}. {esc(S.PARTS[r["part"]][1])}.</span></li>')
        last = r["part"]
        hush = f'<p class="hush">Then {r["hold"]:g} extra seconds of silence.</p>' if r.get("hold") else ""
        lines.append(f'<li class="line {r["side"]}" id="line-{i}" data-n="{i}" data-at="{clock(t[2])}" data-side="{SIDES[r["side"]]}"><div class="when"><b>{i}</b><span>{clock(t[2])}</span></div><div class="rail"></div><div class="body">'
                     f'<p class="words" lang="tl">{esc(r["text"])}</p><p class="sayline" lang="tl">{esc(say_line(r["text"], tab))}</p>{hush}'
                     f'<textarea name="fix-{i}" lang="tl" rows="1" spellcheck="false" placeholder="Your correction" aria-label="Your correction for line {i}"></textarea></div></li>')
        mark = "HOOK. " if r["part"] == 0 else "CTA. " if r["part"] == len(S.PARTS) - 1 else ""
        cam = f' <span class="inpic">Comes back: {esc(r["cam"].lower())}.</span>' if r.get("cam") else ""
        wd = f' <span class="inpic">Words in the picture: {esc(r["words"])}.</span>' if r["words"] else ""
        shots.append(f'<tr class="{r["side"]}"><th scope="row">S{i:02d}</th><td>{clock(t[0])}<br><span class="dim">{t[1] - t[0]:.1f} s</span></td><td>{mark}{esc(r["when"])}<br><span class="dim">{esc(r["place"])}</span></td>'
                     f'<td lang="tl">{esc(r["text"])}</td><td>{esc(r["seen"])}{wd}</td><td>{esc(r["camera"])}{cam}</td><td>{esc(r["sound"])}</td></tr>')
    ref = lambda n: ", ".join(f'<a href="#line-{x}">{x}</a>' for x in n)  # noqa: E731
    facts = "\n".join(f'<tr><td>{", ".join(map(str, n))}</td><td>{esc(c)}</td><td><p>{esc(e)}</p><ul>{links(src)}</ul></td></tr>' for n, c, e, src in S.FACTS)
    clues = "\n".join(f'<li><span>Line{"s" if len(n) > 1 else ""} {ref(n)}</span><p>{esc(c)}</p></li>' for n, c in S.CLUES)
    topics = "\n".join(f'<li class="topic{" chosen" if i == 0 else ""}"><h3>{esc(n)}</h3><p>{esc(why)}</p></li>' for i, (n, why) in enumerate(S.TOPICS))
    pairs = "".join(f'<li><b>{esc(k)}.</b> Shots {", ".join(str(i + 1) for i, r in enumerate(S.LINES) if r.get("cam") == k)}: {esc(v)}.</li>' for k, v in S.PAIRS.items())
    ul = lambda items: "".join(f"<li>{esc(x)}</li>" for x in items)  # noqa: E731
    fill = dict(TITLE=esc(S.TITLE), LENGTH=clock(ts[-1][1]), WORDS=str(len(narration().split())), SHOTS=str(len(S.LINES)), STRIP=strip(ts), SCORE=score(), STORY="".join(f"<p>{esc(x)}</p>" for x in S.SUMMARY), CLUES=clues,
                HOOKS=options("hook", S.HOOKS, f", finished {ts[0][3]:.1f} seconds into the film"), LINES="\n".join(lines), QUESTIONS=options("question", S.QUESTIONS, ", then almost 3 seconds to read"),
                CHOICES=choices(), MUSTS=str(len(S.MUST)), KEY="".join(f'<span class="{k}"><i></i>{v}</span>' for k, v in SIDES.items()), MUST="\n".join(word("must", w) for w in S.MUST), CHOICE="\n".join(word("choice", w) for w in S.CHOICE), TOPICS=topics, FACTS=facts, LEFTOUT=ul(S.LEFT_OUT), STRUCTURE=ul(S.STRUCTURE), PAIRS=pairs,
                TABLE="\n".join(shots), PLACES=ul(S.PLACES), PEOPLE=ul(S.PEOPLE), OBJECTS=ul(S.OBJECTS), SOUND=ul(S.SOUND), DRAMATISED=ul(S.DRAMATISED), UNCHECKED=ul(S.UNCHECKED),
                REACH="\n".join(f'<li><h3>{esc(a)}</h3><p>{esc(b.replace("{TWIST}", clock(next(t[2] for r, t in zip(S.LINES, ts) if r["text"] == TWIST))))}</p></li>' for a, b in S.REACH), REACHSRC=links(S.REACH_SOURCES),
                LOOK="\n".join(f"<li><h3>{esc(a)}</h3><p>{esc(b)}</p></li>" for a, b in S.LOOK), CREDITS=str(credits), LEFT=CREDITS_LEFT, AGAIN=f"{again[0]:.0f} to {again[-1]:.0f}", AVERAGE=f"{ts[-1][1] / len(ts):.1f}", STYLE=esc(S.STYLE), PLACE=esc(S.PLACE), DATES=esc(S.DATES))
    out = open(os.path.join(HERE, "page.html"), encoding="utf-8").read()
    for k, v in fill.items():
        out = out.replace("{{" + k + "}}", v)
    out = re.sub(r"\{\{(\w+\.(?:jpg|mp4))\}\}", lambda m: data(m[1]), out)
    assert "{{" not in out, re.search(r"\{\{\w*", out)
    return out, credits, ts


# Where the finished film shows or sounds something else than the approved page said: {line: dict(seen=, words=, camera=, sound=)}. Only STORY.md
# takes these; story.py and the page keep the approved words.
FILM_FIX = {
    1: dict(sound="Everything is silent except the slipper: whup, whup, whup. Then all of it at once: wind, feet, and the shout, which is a slide on a tin-can trombone."),
    3: dict(sound="The branch creaks. The tune stops one note short, and the missing note is the pop when he spits out a stalk."),
    4: dict(seen="Three children hold court behind a wash tub that stands upside down on a crate. Buboy bangs a ladle like a judge, Totoy holds up a drawing of a slipper with wings, Nene nods. Then the shadow of a slipper passes over the tub, and all three are gone. Three clouds of dust hang in the air. On the last word Buboy's head shoots back into the picture, finger raised, eyes shut tight."),
    9: dict(seen="His face, very large, lies in the hammock and is turned to us. The red slipper passes over it so slowly that we can read the pattern of the sole. One eye opens and follows it. Then a TOK outside the picture. Behind him a coconut rolls through the yard. He looks at us, laughs and snores on.",
            camera="Very close and half in slow motion, first from the side, then from a little above."),
    10: dict(seen="Dusk, and rain like ropes. The street lamps are on, and every puddle shines. Buboy dances under a broken gutter, his arms in the air and foam on his head. Beside him, from the post, a cable hangs down."),
    11: dict(seen="Nanay runs out into the rain without an umbrella, the slipper already in her hand. Twice a blue light swells on her face from the front. It could be lightning.",
             sound="The shout through the rain. A short crackle with each blue light, and no thunder."),
    12: dict(seen="The slipper flies low over the water and skips once on it. Buboy hops aside, and it goes past his hip, out of the picture. A hard CLACK. Then the lamps go out, one after the other, down the whole street, and the last one is the one above him."),
    14: dict(camera="From the zero under NANAY back until all of it is in the picture."),
    16: dict(seen="The same street, dry and full of paper flags and coloured bulbs. In a chalk circle stands one tin can. Buboy, a grown man now, throws slipper after slipper. They lie everywhere: on the ground, in the flags, on the head of a very patient dog. The can has not moved.",
             camera="On the ground behind the can, looking at him through a rain of slippers. Then on the dog."),
    17: dict(seen="Nanay steps into the picture from the left, and grown Buboy and the crowd make way. Seen from the ground, like a duel in an old western: her hem, her hand, her fingers that move once, and the old slipper with the wire.",
             camera="On the ground behind her feet, with the can tiny in the distance."),
    18: dict(seen="We fly behind the slipper: under the flags, past Buboy, between two children, over the dog, all the way down the street. It meets the can. The can goes up past the bulbs, past the roofs, and crosses the moon."),
    19: dict(camera="On both of them, Nanay in front. She dusts off her hands; one of her feet is bare."),
    23: dict(seen="Behind the dancing boy the end of the cable jumps in the water, and blue sparks run over the puddle toward his bare heels. The slipper goes past his hip, skips once on the water and hits the big switch on the post. The sparks die one step behind him.",
             camera="The other side of shot 12, low over the water, racing the sparks. Then from the front, with the switch behind him."),
    26: dict(seen="She smooths the neck of his shirt, as she did when he was small, and says it again, this time without shouting. It is the gentlest sentence of the film.",
             camera="On both of them, from the front."),
    28: dict(seen="In front, small Buboy runs toward us, laughing, and out of the picture. The camera stays. Behind him Nanay drops to her knees, breathes out, and wipes her eyes with the hem of her dress."),
    31: dict(camera="Close to her at the gate, then sideways with the slipper until it finds him."),
    34: dict(camera="Close on her, very slowly nearer. A cut in the silence: close to the road, her foot, the slipper and his hands. Then through her eyes: his face between her hands, first blurred, then sharp."),
    35: dict(seen="The old wall, the chalk almost gone. With his hand the grown Buboy wipes away the zero under NANAY and writes 100. Then he thinks, looks at his mother, and makes it 101."),
    36: dict(seen="Both lean against the wall, shoulder to shoulder, in the first sun. The question comes in line by line above them and stays. In the last second Nanay slips off her slipper, weighs it in her hand and looks at Buboy. His eyes grow wide, and the film can begin again."),
}


def story_md(ts, credits, film=False):
    b = lambda items: "\n".join(f"- {x}" for x in items)  # noqa: E731
    row = lambda *c: "| " + " | ".join(str(x).replace("|", "/") for x in c) + " |"  # noqa: E731
    src = lambda items: "; ".join(f"[{t}]({u})" for t, u in items)  # noqa: E731
    o = [f"# {S.TITLE}", "", f"Status: {S.STATUS}. Written from `story.py` by `page/make_page.py`: change `story.py`, not this file." + (" The table of shots says what the finished film shows; where that differs from the approved page, the words are in `FILM_FIX` there." if film else ""), "",
         f"- **Style:** {S.STYLE}", f"- **Place:** {S.PLACE}", f"- **Dates:** {S.DATES}", f"- **Length:** {clock(ts[-1][1])} ({'the finished film' if film else 'predicted, planned silences included'}), {len(narration().split())} words, {len(S.LINES)} shots",
         f"- **Voice:** Ramon, ElevenLabs v4, " + (f"one take, {credits} credits" if film else f"about {credits} credits for one take (estimate, {CREDITS} credits a character)"), "", "## The story", "", " ".join(S.SUMMARY), "", "Hints on the way to the twist:", "", b(f"Line {', '.join(map(str, n))}: {c}" for n, c in S.CLUES), "", "## Hook options", ""]
    o += [f"{'ABC'[i]}. **{w}** First picture: {f} {y}" for i, (w, f, y) in enumerate(S.HOOKS)] + ["", "## Closing question options", ""]
    o += [f"{'ABC'[i]}. **{w}** {y}" for i, (w, y) in enumerate(S.QUESTIONS)] + ["", "## Story choices", "", "The first choice under each question is the one the script uses.", ""]
    for q, items in S.CHOICES:
        o += [f"**{q}**", ""] + [f"{'ABC'[i]}. {t} {y}" for i, (t, y) in enumerate(items)] + [""]
    o += ["## How the film is built", "", b(S.STRUCTURE), "", b(f"{k}: {v}" for k, v in S.PAIRS.items()), "", "## Flow", "", row("Part", "Time", "What it does"), row("---", "---", "---")]
    for i, (n, d) in enumerate(S.PARTS):
        mine = [t for t, r in zip(ts, S.LINES) if r["part"] == i]
        o.append(row(f"{i + 1}. {n}", f"{clock(mine[0][0])} to {clock(mine[-1][1])}", d))
    o += ["", "## Shots", "", row("Shot", "Time", "When and where", "Place", "Narration", "What is seen", "Camera", "Sound"), row(*["---"] * 8)]
    for i, (r, t) in enumerate(zip(S.LINES, ts), 1):
        mark = "HOOK, " if r["part"] == 0 else "CTA, " if r["part"] == len(S.PARTS) - 1 else ""
        r = {**r, **FILM_FIX.get(i, {})} if film else r
        o.append(row(f"S{i:02d}", f"{clock(t[0])}, {t[1] - t[0]:.1f} s", f"{mark}{r['when']}. {r['place']}", SIDES[r["side"]], r["text"], r["seen"] + (f" Words: {r['words']}." if r["words"] else ""),
                     r["camera"] + (f" Comes back: {r['cam'].lower()}." if r.get("cam") else ""), r["sound"] + (f" {r['hold']:g} s of extra silence after the line." if r.get("hold") else "")))
    o += ["", "## Why people may stay, share and answer", "", b(f"**{x}** {y.replace('{TWIST}', clock(next(t[2] for r, t in zip(S.LINES, ts) if r['text'] == TWIST)))}" for x, y in S.REACH), "", "Sources: " + src(S.REACH_SOURCES), "", "## The new people", "", b(f"**{x}** {y}" for x, y in S.LOOK)]
    o += ["", "## Sound", "", b(S.SOUND), "", "## Places", "", b(S.PLACES), "", "## People", "", b(S.PEOPLE), "", "## Objects that come back", "", b(S.OBJECTS), "", "## Real details and sources", "", row("Lines", "The film says", "Evidence", "Sources"), row(*["---"] * 4)]
    o += [row(", ".join(map(str, n)), c, e, src(s)) for n, c, e, s in S.FACTS]
    o += ["", "Left out on purpose:", "", b(S.LEFT_OUT), "", "## Invented", "", b(S.DRAMATISED), "", "## Not checked when the script was approved" if film else "## Not checked", ""] + (["What is still unchecked in the finished film stands in `REVIEW.md`.", ""] if film else []) + [b(S.UNCHECKED), "", "## Story ideas considered", ""]
    o += [f"{i}. **{n}.** {w}" for i, (n, w) in enumerate(S.TOPICS, 1)]
    return "\n".join(o) + "\n"


def main():
    out = sys.argv[1]
    if out == "--story":
        with open(os.path.join(PROJECT, "STORY.md"), "w", encoding="utf-8") as fh:
            fh.write(story_md(film_times(), TAKE_CREDITS, True))
        return
    os.makedirs(out, exist_ok=True)
    text, credits, ts = page()
    for name, body in (("narration.txt", narration()), ("voice/narration_tts.txt", voice_text()), ("STORY.md", story_md(ts, credits))):
        with open(os.path.join(PROJECT, name), "w", encoding="utf-8") as fh:
            fh.write(body)
    with open(os.path.join(out, SLUG + "-script.html"), "w", encoding="utf-8") as fh:
        fh.write(text)
    odd = [i + 1 for i, t in enumerate(ts) if not 2 <= t[1] - t[0] <= 7]
    print(f"{len(ts)} shots, {len(narration().split())} words, film {ts[-1][1]:.1f} s, hook done {ts[0][3]:.2f} s, last shot {ts[-1][1] - ts[-1][0]:.1f} s, average {ts[-1][1] / len(ts):.2f} s, outside 2 to 7 s: {odd}; "
          f"voice text {len(voice_text().strip())} characters, {credits} credits; page {len(text) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
