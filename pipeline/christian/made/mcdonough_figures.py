"""The twelve figures of Mary E. McDonough's God's Plan of Redemption, drawn as her text tells the teacher to make the cards
("a piece of white cardboard, fourteen inches in length and eleven inches in width, to which is affixed a large disc of gilt
paper ..."). The printed figures could not be had.

    python made/mcdonough_figures.py FONT.ttf      # writes data/figures/mcdonough-N.png
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "data" / "figures"
GILT, BLACK, WHITE, LINE = "#D9AE3C", "#111111", "#FFFFFF", "#111111"
S = 3                                     # drawn larger, then made smaller, for smooth edges
W, H = 660, 840                           # 11 by 14
X, Y = W / 2, H / 2
BODY, SOUL, SPIRIT = 230, 152, 76         # the three circles


class Card:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.image = Image.new("RGB", (w * S, h * S), WHITE)
        self.d = ImageDraw.Draw(self.image)
        self.d.rectangle([2 * S, 2 * S, (w - 3) * S, (h - 3) * S], outline="#888888", width=2 * S)

    def disc(self, x, y, r, fill=None, line=LINE, width=3):
        self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=fill, outline=line, width=width * S)

    def words(self, x, y, text, size=34, fill=BLACK):
        self.d.multiline_text((x * S, y * S), text, font=ImageFont.truetype(FONT, size * S), fill=fill, anchor="mm", align="center", spacing=6 * S)

    def star(self, x, y, outer, inner, points, fill=GILT, turn=0.0):
        at = [(x + r * math.sin(a), y - r * math.cos(a)) for k in range(2 * points) for r, a in [((outer, inner)[k % 2], turn + math.pi * k / points)]]
        self.d.polygon([(a * S, b * S) for a, b in at], fill=fill, outline=LINE, width=2 * S)

    def man(self, fill, line, words, spirit=True, x=X, y=Y):
        """The three circles of spirit, soul and body."""
        for r in (BODY, SOUL, SPIRIT):
            self.disc(x, y, r, fill, line)
        if spirit:
            self.words(x, y, "spirit", 28, words)
        self.words(x, y + (SOUL + SPIRIT) / 2, "soul", 28, words)
        self.words(x, y + (BODY + SOUL) / 2, "body", 28, words)

    def titles(self, above, below="", small=False):
        self.words(self.w / 2, 90, above, 42)
        if below:
            self.words(self.w / 2, self.h - 90, below, 32 if small else 42)

    def save(self, n):
        OUT.mkdir(exist_ok=True)
        self.image.resize((self.w, self.h), Image.LANCZOS).quantize(48).save(OUT / f"mcdonough-{n}.png", optimize=True)


def main():
    c = Card()
    c.disc(X, Y, BODY, GILT)
    c.titles("The Triune God", "Uncreated Life")
    c.save(1)

    c = Card()
    c.d.line([X * S, 250 * S, X * S, 480 * S], fill=LINE, width=5 * S)
    c.disc(X, 540, 60, width=5)
    c.titles("Created Life", "The First Adam")
    c.save(2)

    c = Card()
    c.man(WHITE, LINE, BLACK)
    c.save(3)

    c = Card()
    c.man(BLACK, WHITE, WHITE)
    c.save(4)

    for n in (5, 6, 7):
        c = Card()
        c.man(GILT if n == 7 else WHITE, LINE, BLACK, spirit=False)
        c.star(X, Y, SOUL - 6, 66, 5, "#F2D27A" if n == 7 else GILT)
        if n == 6:                        # a black disc with a round opening that shows the middle of the star
            whole = c.image.copy()
            c.disc(X, Y, BODY + 2, BLACK)
            hole, r = Image.new("L", c.image.size, 0), 60
            ImageDraw.Draw(hole).ellipse([(X - r) * S, (Y - r) * S, (X + r) * S, (Y + r) * S], fill=255)
            c.image.paste(whole, mask=hole)
        c.titles("The God-Man", "The Last Adam", small=True)
        c.save(n)

    c = Card()
    c.disc(X, Y, BODY, GILT)
    c.disc(X, Y, 128, "#F2D27A")
    c.words(X, Y, "God hath given\\nto us eternal life,\\nand this life is\\nin His Son.\\n1 John 5:11".replace("\\n", "\n"), 25)
    c.titles("The Triune God", "Uncreated Life")
    c.save(8)

    c = Card(H, W)
    c.d.rectangle([(H / 2 - 13) * S, 130 * S, (H / 2 + 13) * S, 560 * S], fill=BLACK)
    c.d.rectangle([(H / 2 - 95) * S, 235 * S, (H / 2 + 95) * S, 261 * S], fill=BLACK)
    c.disc(165, 370, 120, BLACK)
    c.disc(H - 165, 370, 120, GILT)
    c.words(165, 170, "Sphere of\nSin and Death", 32)
    c.words(H - 165, 170, "Sphere of Eternal Life\nin Christ Jesus", 30)
    c.save(9)

    c = Card()
    c.man(BLACK, WHITE, WHITE)
    c.disc(X, Y, 44, GILT)
    c.words(X, Y, "spirit", 24)
    c.save(10)

    c = Card()
    c.man(BLACK, WHITE, WHITE)
    c.star(X, Y, SOUL, 62, 8, turn=math.pi / 8)
    c.words(X, Y, "spirit", 28)
    c.save(11)

    c = Card()
    c.disc(X, Y, BODY + 9, BLACK)
    c.man(GILT, LINE, BLACK)
    c.save(12)


if __name__ == "__main__":
    FONT = sys.argv[1]
    main()
