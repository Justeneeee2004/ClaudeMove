"""Text with a tighter hyphen: in this cut of Inter the hyphen stands a fifth of an em away from its neighbours, so that Tagalog words
such as "labing-anim" and "gabi-gabi" fall apart. Used by make_graphics.py and make_storyboard.py."""
import re

TIGHT = 0.085                 # em taken off on each side of a hyphen


def parts(text, f):
    """[(x offset, piece)] of a line, and its length."""
    x, out = 0.0, []
    for piece in re.split(r"(?<=\S)(-)(?=\S)", text):
        if piece == "-":
            x -= TIGHT * f.size
            out.append((x, piece))
            x += f.getlength(piece) - TIGHT * f.size
        elif piece:
            out.append((x, piece))
            x += f.getlength(piece)
    return out, x


def length(text, f):
    return parts(text, f)[1]


def draw(d, x, y, text, f, fill, anchor="ls", stroke=0, ink=None):
    """Draws a line from its left end; with a stroke, all outlines go down before the letters."""
    ps = parts(text, f)[0]
    if stroke:
        for dx, piece in ps:
            d.text((x + dx, y), piece, font=f, anchor=anchor, fill=ink, stroke_width=stroke, stroke_fill=ink)
    for dx, piece in ps:
        d.text((x + dx, y), piece, font=f, anchor=anchor, fill=fill)
