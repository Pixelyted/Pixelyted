#!/usr/bin/env python3
"""Draws the animated pixel-art SVGs for the profile README.

Run:  python3 tools/make_art.py          new random dice rolls each time (needs Pillow)
      python3 tools/make_art.py 7        same rolls every time for the same number
Every sprite is plain pixels; animation is CSS inside the SVG, which GitHub allows.
"""
import math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets"

# palette: same torch-lit stone as "every tracker u need"
C = dict(
    o="#0b0908", k="#14110f", a="#262019", b="#3a3129", c="#4d4237", d="#6b5c4b",
    t="#efe6d8", m="#a59a8a", y="#f0a830", g="#e8c34a", G="#a87a1e", H="#6b5418", w="#fff6d8",
    r="#e0473e", R="#9c2a26", q="#5c1a18", f="#ff8a4a",
    p="#a35cf0", P="#6a35a8", Q="#3b1d63",
    s="#c3c8d4", S="#858da0", D="#4f566a", n="#5f8f4e", N="#365a2c",
    B="#4f8fd0", U="#2c5488", z="#8a5a34", Z="#5a3820", e="#f2c79a",
)

FONT = {
 'a':"010101111101101",'b':"110101110101110",'c':"011100100100011",'d':"110101101101110",
 'e':"111100110100111",'f':"111100110100100",'g':"011100101101011",'h':"101101111101101",
 'i':"111010010010111",'j':"001001001101010",'k':"101101110101101",'l':"100100100100111",
 'o':"010101101101010",'p':"110101110100100",'q':"010101101111011",'r':"110101110101101",
 's':"011100010001110",'t':"111010010010010",'u':"101101101101111",'v':"101101101101010",
 'x':"101101010101101",'y':"101101010010010",'z':"111001010100111",
 '0':"111101101101111",'2':"110001010100111",'1':"010110010010111",'!':"010010010000010",
 '3':"111001011001111", '4':"101101111001001", '5':"111100110001110", '6':"011100111101111",
 '7':"111001010010010", '8':"111101111101111", '9':"111101111001110",' ':"000000000000000",
}
WIDE = {'&':"0110010000011011001001101",'m':"1000111011101011000110001",'w':"1000110001101011101110001",'n':"10011101101110011001"}

class Grid(dict):
    """{(x, y): colour}"""
    def art(self, rows, x=0, y=0, flip=False):
        for j, row in enumerate(rows):
            if flip: row = row[::-1]
            for i, ch in enumerate(row):
                if ch not in ". ": self[x+i, y+j] = C[ch]
        return self
    def rect(self, x, y, w, h, c):
        for j in range(h):
            for i in range(w): self[x+i, y+j] = C.get(c, c)
        return self
    def text(self, s, x, y, c, shadow=None):
        for ch in s.lower():
            bits = WIDE.get(ch) or FONT[ch]; w = len(bits)//5
            for i, b in enumerate(bits):
                if b == "1":
                    if shadow:
                        self.setdefault((x+i%w, y+i//w+1), C[shadow])
                    self[x+i%w, y+i//w] = C[c]
            x += w+1
        return self
    def outline(self, c="o"):
        for x, y in list(self):
            for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                self.setdefault((x+dx, y+dy), C[c])
        return self
    def put(self, other, dx=0, dy=0):
        for (x, y), c in other.items(): self[x+dx, y+dy] = c
        return self
    def svg(self):
        by = {}
        rows = {}
        for (x, y), c in self.items(): rows.setdefault(y, {})[x] = c
        for y in sorted(rows):
            r = rows[y]; xs = sorted(r); i = 0
            while i < len(xs):
                j = i
                while j+1 < len(xs) and xs[j+1] == xs[j]+1 and r[xs[j+1]] == r[xs[i]]: j += 1
                n = xs[j]-xs[i]+1
                by.setdefault(r[xs[i]], []).append(f"M{xs[i]} {y}h{n}v1h-{n}z")
                i = j+1
        return "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in by.items())

def text_w(s): return sum((len(WIDE.get(c) or FONT[c])//5)+1 for c in s.lower())-1

class Doc:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.css, self.body, self.n = [], [], 0
    def add(self, svg): self.body.append(svg)
    def show(self, grid, dur, spans, still=False):
        """Show grid only during spans [(from, to)] seconds of a dur-second loop."""
        self.n += 1; k = f"k{self.n}"
        pts = {0: 0}
        for a, b in spans: pts[a] = 1; pts.setdefault(b, 0)
        frames = "".join(f"{t/dur*100:.3f}%{{opacity:{v}}}" for t, v in sorted(pts.items()) if t < dur)
        self.css.append(f"@keyframes {k}{{{frames}}}.{k}{{animation:{k} {dur}s step-end infinite}}")
        g = grid if isinstance(grid, str) else grid.svg()
        self.add(f'<g class="{k}" opacity="{int(still)}">{g}</g>')
    def move(self, inner, dur, pts, delay=0):
        """Step through [(time, dx, dy)]."""
        self.n += 1; k = f"k{self.n}"
        fr = "".join(f"{t/dur*100:.3f}%{{transform:translate({x}px,{y}px)}}" for t, x, y in pts)
        self.css.append(f"@keyframes {k}{{{fr}}}.{k}{{animation:{k} {dur}s step-end {-delay}s infinite}}")
        return f'<g class="{k}">{inner}</g>'
    def save(self, name):
        s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
             f'width="{self.w*4}" height="{self.h*4}" shape-rendering="crispEdges" role="img" aria-label="{self.label}">'
             f'<title>{self.label}</title>'
             f'<style>@media (prefers-reduced-motion:no-preference){{{"".join(self.css)}}}</style>'
             + "".join(self.body) + "</svg>\n")
        (OUT/name).write_text(s); print(f"{name}: {len(s)//1024} KB")

def loop(n, step, dur, i):
    """Spans for frame i of an n-frame cycle filling dur."""
    return [(round(t*step, 4), round((t+1)*step, 4)) for t in range(round(dur/step)) if t % n == i]

# ---------------------------------------------------------------- sprites
HERO = """
.......ppp............
.....ppppPp...........
....pPooooo...........
...pPossssso..........
...PossssSSSo.........
....osssSSSSo.......w.
....osskkkkko......ws.
....ossSkSkSo.....wsS.
....ossSSkSSo....wsS..
.....osSSSSo....wsS...
...oQQooooooo..wsS....
..oQPPossSSssogsS.....
..oPPPosssSSSogGg.....
.oQPPossssSSSSezg.....
.oQPPoBBBossSoeeo.....
.oPPoBgBBUoSo.oo......
.oPPogggBUoDo.........
oQPPoBgBBUozo.........
oQPPoBgBBUoDo.........
oQPQoUBBUoDDo.........
oQPQ.oUUoSoSSo........
oQPo.osooo.osSo.......
.oQo.osSo..osSo.......
.....oDDDo.oDDDo......
""".strip("\n").split("\n")

FLAMES = [s.strip("\n").split("\n") for s in ("""
...r...
..rf...
..rff..
.rfyfr.
.fyyyf.
.fywyf.
..ywy..
""", """
....r..
...fr..
..rfr..
..fyfr.
.rfyyf.
.fywyf.
..ywy..
""", """
..r....
...r...
..rfr..
.rfyf..
.fyyfr.
.fywyf.
..ywy..
""")]
SCONCE = """
.cddddc.
..zzzz..
..ZzzZ..
..ZzzZ..
...Zz...
..cddc..
...cc...
""".strip("\n").split("\n")

def paint(draw_fn, w, h):
    im = Image.new("P", (w, h), 0); draw_fn(ImageDraw.Draw(im)); return im

def dragon(breath=0, wing=0, mouth=False, blink=False):
    """Red dragon facing left, about 70x46, sitting on its hoard."""
    keys = [None]+list("rRqfgGoHwy")
    ix = {k: i for i, k in enumerate(keys)}
    def d_(d):
        P = lambda pts, c: d.polygon(pts, fill=ix[c])
        b, v = -breath, wing
        # far wing
        P([(40,24+b),(33,3+v),(28,1+v),(26,13+v),(30,17+v),(31,24+b)], "q")
        # tail
        d.line([(54,38),(64,40),(69,36),(70,29),(66,25)], fill=ix["R"], width=5)
        d.line([(55,37),(64,38),(68,35),(69,29)], fill=ix["r"], width=2)
        P([(66,27),(61,24),(66,18),(71,25)], "R"); P([(66,25),(64,23),(66,20)], "r")
        # body
        d.ellipse((26,20+b,58,43), fill=ix["R"]); d.ellipse((28,20+b,55,37), fill=ix["r"])
        # neck
        d.line([(33,30+b),(25,25+b),(21,18+b),(20,12+b)], fill=ix["R"], width=10)
        d.line([(35,27+b),(28,22+b),(24,16+b),(22,11+b)], fill=ix["r"], width=6)
        # belly plates
        P([(15,13+b),(19,13+b),(20,20+b),(24,27+b),(31,33),(33,41),(27,41),(21,32+b),(16,23+b)], "g")
        for i, (x1, y1, x2, y2) in enumerate([(15,16,19,16),(15,20,20,19),(17,25,22,23),(20,30,26,27),(23,35,31,33),(26,39,32,38)]):
            d.line((x1,y1+b,x2,y2+b), fill=ix["G"])
        # haunch and feet
        d.ellipse((42,26+b//1,57,43), fill=ix["R"]); d.ellipse((43,26+b,55,38), fill=ix["r"])
        d.rectangle((36,40,52,43), fill=ix["R"]); d.rectangle((37,40,50,41), fill=ix["r"])
        d.rectangle((28,34,33,42), fill=ix["R"]); d.rectangle((28,34,31,41), fill=ix["r"]); d.rectangle((24,41,33,43), fill=ix["R"])
        for x in (24,27,30,36,39,42): d.point([(x,43),(x-1,43)], fill=ix["w"])
        # near wing
        P([(38,26+b),(41,9+v),(47,-1+v),(53,1+v),(61,6+v),(68,14+v),(62,14+v),(60,20+v),(55,18+v),(52,25+v),(47,22+b),(43,28+b)], "R")
        P([(43,22+b),(46,4+v),(51,17+v),(47,20+b)], "f"); P([(48,4+v),(57,8+v),(55,15+v),(52,16+v)], "f")
        P([(51,3+v),(60,8+v),(64,12+v),(59,12+v)], "f")
        d.line([(38,26+b),(41,9+v),(47,0+v)], fill=ix["r"], width=2)
        for e in ((52,24),(60,19),(67,13)): d.line([(47,1+v),(e[0],e[1]+v)], fill=ix["q"])
        d.line([(46,-1+v),(44,-3+v)], fill=ix["w"])
        # head
        j = 3 if mouth else 0
        P([(6,13+b+j),(18,12+b+j),(20,15+b),(16,17+b+j),(7,16+b+j)], "R")
        if mouth: P([(6,12+b),(17,12+b),(18,15+b),(7,15+b)], "q"); d.line((8,14+b,14,14+b), fill=ix["y"])
        P([(3,9+b),(5,7+b),(11,7+b),(14,3+b),(21,2+b),(25,7+b),(24,14+b),(16,13+b),(5,12+b)], "r")
        P([(5,7+b),(11,7+b),(14,3+b),(20,2+b),(20,3+b),(15,5+b),(12,9+b),(5,9+b)], "f")
        for x in (6,9,12): d.point((x,13+b), fill=ix["w"])
        d.point((4,9+b), fill=ix["o"])
        if blink: d.line((14,7+b,17,7+b), fill=ix["q"])
        else:
            d.rectangle((14,6+b,17,7+b), fill=ix["y"]); d.rectangle((15,6+b,15,7+b), fill=ix["o"]); d.line((13,5+b,17,5+b), fill=ix["q"])
        # horns and spikes
        P([(20,3+b),(24,5+b),(32,-1+b),(27,0+b)], "g"); d.line([(22,5+b),(27,3+b),(31,0+b)], fill=ix["G"])
        for x, y in ((26,10),(28,15),(31,19)): P([(x,y+b),(x+4,y-1+b),(x+1,y+4+b)], "g")
    im = Image.new("P", (78, 52), 0)
    # draw with 5px headroom
    class Off:
        def __init__(s, d): s.d = d
        def f(s, p):
            if isinstance(p[0], (tuple, list)): return [(a+2, b+5) for a, b in p]
            return [v+(2 if i % 2 == 0 else 5) for i, v in enumerate(p)]
        def __getattr__(s, n): return lambda p, **k: getattr(s.d, n)(s.f(p), **k)
    d_(Off(ImageDraw.Draw(im)))
    g = Grid({(x, y): C[keys[im.getpixel((x, y))]] for x in range(78) for y in range(52) if im.getpixel((x, y))})
    return g.outline()

def hoard(w=80, h=11):
    rnd = random.Random(20); g = Grid()
    for x in range(w):
        top = round(h-h*math.sin(math.pi*(x+.5)/w)**.6 + rnd.choice((0,0,1)))
        for y in range(top, h):
            g[x, y] = C[rnd.choice("gggGGyH" if y-top < 4 else "GGgHH")]
    for x in range(6, w-6, 9):
        y = rnd.randint(4, h-3); g.rect(x, y, 3, 1, "w"); g.rect(x, y+1, 3, 1, "g")
    g.art([".Bw.","BBwB",".UB.","..U."], 13, 4); g.art([".pw.","PppP",".PP."], 58, 3)
    g.art(["g.g.g","ggrgg","GGGGG"], 68, 3)
    return g.outline()

def d20(angle, r=10, num=None, glow=False, fail=False):
    size = 2*r+3; m = r+1; im = Image.new("P", (size, size), 0); d = ImageDraw.Draw(im)
    pt = lambda a, q: (m+q*math.sin(math.radians(a+angle)), m-q*math.cos(math.radians(a+angle)))
    hexa = [pt(60*i, r) for i in range(6)]; tri = [pt(120*i, r*.62) for i in range(3)]
    def shade(pts):
        cx = sum(p[0] for p in pts)/3-m; cy = sum(p[1] for p in pts)/3-m
        v = (-cx-cy*1.6)/r; return 1 if v > .45 else 2 if v > -.45 else 3
    d.polygon(hexa, fill=2)
    for i in range(3):
        a, b, t, t2 = hexa[2*i], hexa[2*i+1], tri[i], tri[(i+1)%3]; e = hexa[(2*i+2)%6]
        for f in ((a,b,t),(b,t,t2),(b,e,t2)): d.polygon(f, fill=shade(f))
    d.polygon(tri, fill=1 if not glow else 4)
    for i in range(3):
        d.line([tri[i], tri[(i+1)%3]], fill=5); d.line([tri[i], hexa[2*i]], fill=5)
        d.line([tri[i], hexa[2*i+1]], fill=5); d.line([tri[(i+1)%3], hexa[2*i+1]], fill=5)
    pal = {1:"p",2:"P",3:"Q",4:"p",5:"Q"}
    if glow: pal = {1:"g",2:"y",3:"G",4:"g",5:"H"}
    if fail: pal = {1:"r",2:"R",3:"q",4:"r",5:"q"}
    g = Grid({(x, y): C[pal[im.getpixel((x, y))]] for x in range(size) for y in range(size) if im.getpixel((x, y))})
    if num:
        w = text_w(num); x = m-w//2
        g.rect(x-1, m-2, w+2, 7, "w" if glow else "q" if fail else "Q").text(num, x, m-1, "o" if glow else "w")
    return g.outline()

# ---------------------------------------------------------------- scenery
BAYER = [[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]
RAMP = ["#0d0b0a","#14110f","#1d1916","#282019","#372b20","#4b3826","#64482b"]

def wall(w, h, floor, lights):
    g = Grid(); rnd = random.Random(7)
    tone = {}
    for y in range(h):
        for x in range(w):
            if y < floor:
                row = y//7; off = 7*(row % 2); col = (x+off)//14
                edge = y % 7 == 6 or (x+off) % 14 == 13
                hi = y % 7 == 0
                base = tone.setdefault((row, col), rnd.choice((0,0,0,.35,-.35)))
            else:
                yy = y-floor; row = 0 if yy < 4 else 1 if yy < 10 else 2
                size = (18,24,32)[row]; shift = int((x-w/2)*(1-yy*.012)+w)+row*9
                edge = yy in (3, 9) or shift % size == 0; hi = yy in (0, 4, 10)
                base = .5+tone.setdefault((9+row, shift//size), rnd.choice((0,.3,-.2)))
            light = sum(p*max(0, 1-math.hypot((x-lx), (y-ly)*1.15)/rad) for lx, ly, rad, p in lights)
            v = 1.3+base+light+(.55 if hi else 0)-(1.25 if edge else 0)
            # vignette
            v -= .8*max(0, abs(x-w/2)/(w/2)-.85)*6
            lvl = int(v + (BAYER[y//1 % 4][x % 4]+.5)/16*.55+.2)
            g[x, y] = RAMP[max(0, min(len(RAMP)-1, lvl))]
    return g

def torch(doc, x, y, phase=0):
    doc.add(Grid().art(SCONCE, x-1, y+7).outline().svg())
    for i in range(3):
        doc.show(Grid().art(FLAMES[(i+phase) % 3], x, y), .48, [(i*.16, (i+1)*.16)], still=i == 0)

def fire(n, L=50):
    """Dragon breath, travelling left from (0,0)."""
    rnd = random.Random(n*31+5); g = Grid()
    for x in range(L):
        half = 1+x*.13+rnd.random()*1.6
        if x > L-10: half *= max(0, (L-x)/10)
        cy = x*.34+math.sin(x*.5+n*2)*.8
        for y in range(-10, 38):
            q = abs(y-cy)/half if half else 9
            if q < 1 and not (q > .7 and rnd.random() < .35):
                g[-x, y] = C["w" if q < .25 and x < L-14 else "y" if q < .55 else "f" if q < .8 else "r"]
    return g

def recolour(g, fn): return Grid({k: fn(c) for k, c in g.items()})

def knight(pose="idle"):
    """All poses share HERO's box: 22 wide, feet on row 23."""
    base = Grid().art(HERO)
    if pose == "idle": return base
    g = Grid({(x, y): c for (x, y), c in base.items() if not (x >= 15 and y <= 15)})   # sword arm off
    if pose in ("run1", "run2"):
        g = Grid({k: c for k, c in base.items() if k[1] < 20})
        legs = {"run1": ["...oSSo..oSSo.", "..oSSo....oSSo", ".oDDo......oDD", ".ooo........oo"],
                "run2": [".....oSSSSo...", "......oSSo....", ".....oDDSo....", "......oDDDo..."]}[pose]
        g.art(legs, 4, 20)
    elif pose == "slash":
        g.art(["......................o.", "oo.yo.wwwwwwwwwwwwwwwo", "SeegGgssssssssssssssswo", "oo.yo.SSSSSSSSSSSSSSo", "......................"], 13, 12)
    elif pose == "raise":
        g.art([".w.","wws","wws","wws","wws","wws","wws","wws","wws","wws","ggg",".e.","See","Soo"], 15, -1)
    elif pose == "block":
        for k in list(g):                                   # shield leaves the back arm
            if g[k] in (C["B"], C["U"], C["g"]) and k[1] > 12: g[k] = C["S"]
        g.art([".ooooooo.","oBBBgBBUo","oBBBgBBUo","oBBBgBBUo","ogggggggo","oBBBgBBUo","oBBBgBBUo","oBBBgBBUo","oBBBgBBUo",".oBBgBUo.",".oBBgBUo.","..oBgUo..","...ooo..."], 14, 7)
    elif pose == "fallen":
        g = Grid({(23-y, x+6): c for (x, y), c in g.items()})
        lo = max(y for _, y in g); g = Grid({(x, y+23-lo): c for (x, y), c in g.items()})
        g.art(["..g.........", "zzgwwwwwwwww", "..gSSSSSSSS."], 28, 21)      # dropped sword
    return g

def scorch(g):
    dark = {C["w"]:C["m"], C["s"]:C["S"], C["S"]:C["d"], C["D"]:C["c"], C["p"]:C["c"], C["P"]:C["b"], C["Q"]:C["a"],
            C["B"]:C["c"], C["U"]:C["b"], C["g"]:C["d"], C["G"]:C["c"], C["e"]:C["d"], C["y"]:C["d"]}
    return recolour(g, lambda c: dark.get(c, c))

def random_rolls():
    """Eight shuffled rolls: always one 1 and one 20, plus two random misses, blocks and hits."""
    rnd = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else None)
    rolls = [1, 20] + rnd.sample(range(2, 10), 2) + rnd.sample(range(10, 15), 2) + rnd.sample(range(15, 20), 2)
    rnd.shuffle(rolls)
    return rolls

def outcome(n): return "fumble" if n == 1 else "miss" if n < 10 else "block" if n < 15 else "hit" if n < 20 else "crit"

def banner():
    W, H, F = 208, 82, 62
    doc = Doc(W, H, "A pixel knight rolls a natural 20 in front of a red dragon in a torch-lit dungeon")
    doc.add(wall(W, H, F, [(20,16,62,3.6),(106,16,62,3.6)]).svg())
    # torch-light flicker
    glow = ""
    for r, o in ((13,.10),(7,.13)):
        g = Grid({(cx+x, 15+y): C["y"] for cx in (20,106) for x in range(-r,r+1) for y in range(-r,r+1) if x*x+y*y <= r*r+2})
        glow += f'<g opacity="{o}">{g.svg()}</g>'
    doc.show(glow, .96, [(0,.32),(.48,.8)], still=True)
    torch(doc, 17, 10); torch(doc, 103, 10, 1)
    # ---- story: roll the die, then the number decides what the knight does
    rolls = random_rolls(); R = 8.4; T = R*len(rolls); kinds = [outcome(n) for n in rolls]
    print("rolls:", ", ".join(f"{n} {k}" for n, k in zip(rolls, kinds)))
    def spans(**when):
        """when: kind=[(from, to)] in seconds after that roll starts."""
        return [(round(i*R+a, 3), round(i*R+b, 3)) for i, k in enumerate(kinds) for a, b in when.get(k, [])]
    def inverse(sp):
        out, t = [], 0
        for a, b in sorted(sp):
            if a > t+.001: out.append((t, a))
            t = max(t, b)
        return out+[(t, T)] if t < T-.001 else out
    def cycle(frames, step):
        """Self-contained short loop of frames, as an svg string."""
        start = len(doc.body); n = len(frames)
        for i, g in enumerate(frames): doc.show(g, step*n, [(i*step, (i+1)*step)], still=i == 0)
        out = "".join(doc.body[start:]); del doc.body[start:]; return out
    at = lambda x, y, inner: f'<g transform="translate({x} {y})">{inner if isinstance(inner, str) else inner.svg()}</g>'

    # dragon
    hx, hy = 122, 19
    doc.add(Grid({(x,y): C["o"] for x in range(122,204) for y in range(70,73) if (x+y)%2}).svg())
    breathe = spans(miss=[(5.3,6.7)], block=[(5.3,6.9)])
    laugh = spans(fumble=[(5.4,7.4)])
    hurt = spans(hit=[(5.9,6.5)], crit=[(5.7,6.0)])
    ko = spans(crit=[(6.0,8.2)])
    d0, d1 = dragon(0,0), dragon(1,1)
    doc.show(at(hx, hy, cycle([d0, d1], .8)), T, inverse(breathe+laugh+hurt+ko), still=True)
    roar = dragon(1,-1,mouth=True)
    doc.show(at(hx, hy, roar), T, breathe)
    doc.show(at(hx, hy, cycle([roar, d0], .2)), T, laugh)
    shut = dragon(0,2,blink=True)
    white = recolour(shut, lambda c: C["o"] if c == C["o"] else C["w"])
    doc.show(at(hx+3, hy, shut), T, hurt)
    doc.show(at(hx+3, hy, white), T, [(a, a+.12) for a, _ in hurt])     # one short flash, no strobing
    doc.show(at(hx+2, hy+1, shut), T, ko)
    doc.add(at(125, 62, hoard()))
    for i, (x, y) in enumerate(((139,68),(160,65),(181,68),(194,70))):
        doc.show(Grid().art([".w.","www",".w."], x, y), 3, [(i*.7,i*.7+.25)])
    star = [".g.","gwg",".g."]
    dizzy = []
    for f in range(6):
        g = Grid()
        for q in range(3):
            a = math.radians(f*20+q*120); g.art(star, round(11*math.cos(a)), round(3*math.sin(a)))
        dizzy.append(g.outline())
    doc.show(at(hx+18, hy-1, cycle(dizzy, .12)), T, ko)
    for n, (a, b) in enumerate(((5.6,6.0),(6.2,6.6),(6.8,7.2))):
        doc.show(Grid().text("ha", (111,104,110)[n], (29,36,43)[n], "t").outline(), T, spans(fumble=[(a, b+.6)]))

    # die
    def tumble_path():
        out = []
        for n in range(24):
            u = n/23; hop = abs(math.cos(u*math.pi*2.5))*(20*(1-u)); out.append((n*.1, round(52+u*30), round(48-hop)))
        return out+[(2.4, 82, 48)]
    spin = doc.move(cycle([d20(a) for a in (0,30,60,90)], .1), R, tumble_path())
    doc.show(spin, R, [(0,2.4)])
    rays = Grid()
    for a in range(0, 360, 45):
        for q in (15,16,17): rays[round(93+q*math.sin(math.radians(a))), round(59-q*math.cos(math.radians(a)))] = C["g"]
    label = dict(fumble="nat 1", miss="miss!", block="block!", hit="hit!", crit="nat 20!")
    colour = dict(fumble="r", miss="f", block="B", hit="t", crit="g")
    for i, (n, k) in enumerate(zip(rolls, kinds)):
        face = d20(0, num=str(n), glow=n == 20, fail=n == 1)
        doc.show(at(82, 48, face), T, [(i*R+2.4, i*R+4.4)], still=n == 20)
    doc.show(rays, T, spans(crit=[(2.4,2.6),(2.8,3.0),(3.2,3.4)]))
    for k in label:
        doc.show(Grid().text(label[k], 94-text_w(label[k])//2, 37, colour[k]).outline(), T, spans(**{k: [(2.6,4.4)]}), still=k == "crit")

    # knight: where he stands (dx, dy) over time
    def dash(t, x0, x1, n): return [(t+q*.1, round(x0+(x1-x0)*(q+1)/n), 0) for q in range(n)]
    path = dict(
        fumble=dash(4.4,0,20,6)+dash(7.4,20,0,6),
        miss=dash(4.4,0,28,9)+dash(7.1,28,0,9),
        block=dash(4.4,0,28,9)+dash(7.1,28,0,9),
        hit=dash(4.4,0,80,13)+dash(6.7,80,0,14),
        crit=[(t, 0, d) for t, d in ((6.2,-4),(6.4,0),(6.6,-4),(6.8,0),(7.0,-4),(7.2,0))])
    pts = [(0,0,0)]+[(i*R+t, x, y) for i, k in enumerate(kinds) for t, x, y in path[k]]
    run = spans(fumble=[(4.4,5.0)], miss=[(4.4,5.3)], block=[(4.4,5.3)], hit=[(4.4,5.7)])
    back = spans(fumble=[(7.4,8.0)], block=[(7.1,8.0)], hit=[(6.7,8.1)])
    burnt, burnt_back = spans(miss=[(5.7,7.1)]), spans(miss=[(7.1,8.0)])
    slash = spans(hit=[(5.7,6.7)]); block = spans(block=[(5.3,7.1)]); fallen = spans(fumble=[(5.0,7.4)]); raised = spans(crit=[(4.4,5.1),(6.1,7.4)]); swing = spans(crit=[(5.1,6.1)])
    busy = run+back+burnt+burnt_back+slash+block+fallen+raised+swing
    legs = [knight("run1"), knight("run2")]
    mirror = lambda g: Grid({(20-x, y): c for (x, y), c in g.items()})
    start = len(doc.body)
    doc.add(Grid({(x,y): C["o"] for x in range(0,18) for y in range(22,25) if (x+y)%2}).svg())
    doc.show(doc.move(knight().svg(), 1.6, [(0,0,0),(.8,0,1)]), T, inverse(busy), still=True)
    doc.show(cycle(legs, .1), T, run)
    doc.show(cycle([mirror(g) for g in legs], .1), T, back)
    doc.show(scorch(knight()), T, burnt)
    doc.show(cycle([mirror(scorch(g)) for g in legs], .1), T, burnt_back)
    doc.show(knight("slash"), T, slash+swing)
    doc.show(knight("block"), T, block)
    doc.show(knight("fallen"), T, fallen)
    doc.show(knight("raise"), T, raised)
    puff = [Grid().art([".mm.","mmmm",".mm."], 6+q%2*3, -3-q*2) for q in range(4)]
    doc.show(cycle(puff, .2), T, spans(miss=[(6.7,7.1)]))
    hero = "".join(doc.body[start:]); del doc.body[start:]
    doc.add(at(28, 48, doc.move(hero, T, pts)))

    # effects in front of everyone
    doc.show(at(hx+7, hy+18, cycle([fire(q, 66) for q in range(3)], .1)), T, spans(miss=[(5.4,6.7)]))
    doc.show(at(hx+7, hy+18, cycle([fire(q, 50) for q in range(3)], .1)), T, spans(block=[(5.4,6.9)]))
    sparks = [Grid({(80+a, 60+b): C[c] for a, b, c in pts_}) for pts_ in (((0,-8,"w"),(3,-11,"y"),(-2,6,"y"),(2,9,"f")), ((2,-13,"y"),(-3,-10,"f"),(4,8,"w"),(-1,10,"y")))]
    doc.show(cycle(sparks, .1), T, spans(block=[(5.4,6.9)]))
    arc = Grid()
    for a in range(-70, 71, 4):
        for q, c in ((13,"y"),(14,"g"),(15,"w")):
            if q > 13 or abs(a) < 45: arc[round(q*math.cos(math.radians(a))), round(q*math.sin(math.radians(a)))] = C[c]
    doc.show(at(128, 56, arc), T, spans(hit=[(5.8,6.1)]))
    # critical hit: a golden wave flies from the sword to the dragon
    wave = [(5.1+q*.05, 48+q*7, 56-q) for q in range(12)]
    doc.show(doc.move(arc.svg(), T, [(0,48,56)]+[(i*R+t, x, y) for i, k in enumerate(kinds) if k == "crit" for t, x, y in wave]), T, spans(crit=[(5.1,5.7)]))
    boom = Grid()
    for a in range(0, 360, 30):
        for q in range(5, 13): boom[round(146+q*math.cos(math.radians(a))), round(46+q*math.sin(math.radians(a)))] = C["w" if q < 8 else "g"]
    doc.show(boom, T, spans(crit=[(5.7,5.9),(6.0,6.1)], hit=[(5.9,6.1)]))
    # embers
    rnd = random.Random(3)
    for i in range(10):
        x = rnd.choice((20,106))+rnd.randint(-8,8); y0 = rnd.randint(9,13); dur = rnd.choice((2,2.5,3))
        pts = [(dur*j/8, round(math.sin(j+i)*1.5), -j) for j in range(8)]
        inner = Grid({(x,y0): C["y" if i%2 else "f"]}).svg()
        doc.add(doc.move(inner, dur, pts, delay=i*.37))
    # stone frame
    fr = Grid()
    for x in range(W):
        fr[x,0]=fr[x,H-1]=C["c"]; fr[x,1]=fr[x,H-2]=C["o"]
    for y in range(H):
        fr[0,y]=fr[W-1,y]=C["c"]
        if 0<y<H-1: fr[1,y]=fr[W-2,y]=C["o"]
    for x in (0,W-4):
        for y in (0,H-4): fr.rect(x,y,4,4,"d").rect(x+1,y+1,2,2,"g")
    doc.add(fr.svg())
    doc.save("banner.svg")

def plate(g, w, h):
    """Stone slab with gold corner studs."""
    g.rect(0,0,w,h,"o").rect(1,1,w-2,h-2,"c").rect(2,2,w-4,h-4,"a")
    g.rect(2,2,w-4,1,"b")
    for x in (0,w-3):
        for y in (0,h-3): g.rect(x,y,3,3,"G"); g[x+1,y+1] = C["g"]
    return g

SWORD = """
.........o....................
........oyo...................
.oo.....oyooooooooooooooooo...
ogyoooooogwwwwwwwwwwwwwwwwwoo.
oGGzZzZzygsssssssssssssssssswo
ogyoooooogSSSSSSSSSSSSSSSSSoo.
.oo.....oyooooooooooooooooo...
........oyo...................
.........o....................
""".strip("\n").split("\n")

def heading(name, title):
    """Stone title bar with a sword on each side and a glint along the blades."""
    W, H = 208, 17
    doc = Doc(W, H, title.replace("&", "&amp;")); g = plate(Grid(), W, H)
    tw = text_w(title); x = (W-tw)//2
    t = Grid().text(title, x, 6, "g")
    for (a, b) in list(t):
        if b > 8: t[a,b] = C["y"]
    g.put(t.outline())
    g.art(SWORD, x-40, 4); g.art(SWORD, x+tw+10, 4, flip=True)
    doc.add(g.svg())
    for n in range(9):
        q = Grid().rect(x-30+2*n, 8, 2, 2, "w").rect(x+tw+28-2*n, 8, 2, 2, "w")
        doc.show(q, 5, [(1+n*.07, 1+(n+1)*.07)])
    doc.save(name)

SCROLL = """
.zzzzzzzzzzzzzz...
zeettttttttttttz..
zezzttttttttttttz.
zeezttttttttttttz.
.zzzttttttttttttz.
...zttkkkttkkttmz.
...ztttkttkttttmz.
...ztttktttkkttmz.
...ztttktttttktmz.
...zttkktttkkttmz.
...zttttttttttttz.
...zttmmmmmmmtttz.
...zttttttttttzzzz
...zttmmmmmttzeezz
...zttttttttttzzez
....zzzzzzzzzzeeez
.............zzzz.
""".strip("\n").split("\n")
SNAKE = """
....BBBBBBBB....
...BBwBBBBBBB...
...BBBBBBBBBB...
........BBBUB...
.BBBBBBBBBBUB.gg.
BBBBBBBBBBBUB.gyg
BBBBBBBBBBUUB.gyg
BBBUUUUUUUUB.ggyg
BBU.ggggggggggyg
BBU.gggggggggggyg
BBU.gyygggggggyy.
.BU.gygggggggyy.
....gygg........
....gyggggggggg.
....gyyggggggwgg
.....yyyyyyyggg.
""".strip("\n").split("\n")
HAT = """
................
.....UUU.UU.....
....UBBBUBBU....
...UBBBBBBBBU...
...UBwBBBBBBU...
...UBwBBBBBBU...
...UBBBBBBBBU...
..UBBBBBBBBBBU..
..UkkkkkkkkkgU..
..UkkkkkkkkggU..
UUBBBBBBBBBBBBUU
UBBwwBBBBBBBBBBU
.UUBBBBBBBBBBUU.
...UUUUUUUUUU...
""".strip("\n").split("\n")

def orb(phase):
    """Electron: glowing core with orbiting sparks."""
    g = Grid()
    for ang in (0, 60, 120):
        a = math.radians(ang)
        for q in range(72):
            u = math.radians(q*5); x, y = 11.5*math.cos(u), 4.2*math.sin(u)
            g[round(8+x*math.cos(a)-y*math.sin(a)), round(8+x*math.sin(a)+y*math.cos(a))] = C["U"]
    g.rect(6,6,5,5,'k').rect(7,6,3,5,'B').rect(6,7,5,3,'B').rect(7,7,2,2,'w')
    for ang in (0, 60, 120):
        a = math.radians(ang); u = math.radians(phase*45+ang*2); x, y = 11.5*math.cos(u), 4.2*math.sin(u)
        cx, cy = round(8+x*math.cos(a)-y*math.sin(a)), round(8+x*math.sin(a)+y*math.cos(a))
        g.rect(cx, cy, 2, 2, "B"); g[cx,cy] = C["w"]
    return g

def languages():
    items = [("javascript", SCROLL), ("python", SNAKE), ("electron", None), ("fedora", HAT)]
    W, H, sw = 208, 48, 48
    doc = Doc(W, H, "Languages and tools: JavaScript, Python, Electron, Fedora Linux")
    g = plate(Grid(), W, H); xs = [5+i*50 for i in range(4)]
    for x in xs:
        g.rect(x+8,4,32,30,"o").rect(x+9,5,30,28,"k").rect(x+9,32,30,1,"c").rect(x+38,5,1,28,"c")
    for x, (n, _) in zip(xs, items): g.text(n, x+(sw-text_w(n))//2, 38, "t", shadow="o")
    doc.add(g.svg())
    for i, (x, (n, rows)) in enumerate(zip(xs, items)):
        if rows:
            h = len(rows); inner = Grid().art(rows, x+16, 5+(28-h)//2).outline().svg()
            doc.add(doc.move(inner, 2, [(0,0,0),(1,0,-1)], delay=i*.5))
        else:
            for k in range(8):
                doc.show(f'<g transform="translate({x+15} 11)">{orb(k).svg()}</g>', .96, [(k*.12,(k+1)*.12)], still=k==0)
        # selection box walks along the slots
        box = Grid()
        for q in range(32): box[x+8+q,4]=box[x+8+q,33]=C["y"]
        for q in range(30): box[x+8,4+q]=box[x+39,4+q]=C["y"]
        doc.show(box, 6, [(i*1.5,(i+1)*1.5)], still=i==0)
    doc.save("languages.svg")

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    banner()
    for f, t in (("about", "about me"), ("current", "currently working on"),
                 ("projects", "other projects"), ("tools", "languages & tools")):
        heading(f"title-{f}.svg", t)
    languages()
