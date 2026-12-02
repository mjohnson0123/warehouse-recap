"""Northpeak Outfitters — Hagerstown DC morning briefing (prototype, seeded data)."""
import sys, subprocess, os
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
FD = "/usr/share/fonts/opentype/inter/"
_fc = {}
def F(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FD + name + ".otf", size)
    return _fc[k]
REG, MED, SEMI, BOLD, DISP = "Inter-Regular", "Inter-Medium", "Inter-SemiBold", "Inter-Bold", "InterDisplay-Bold"

BG = (13, 17, 23); PANEL = (24, 30, 39); LINE = (40, 48, 60)
INK = (238, 241, 245); MUTED = (139, 149, 163)
GREEN = (52, 199, 128); RED = (242, 87, 87); AMBER = (246, 182, 62); BLUE = (92, 152, 255); STEEL = (120, 134, 156)
L, R = 120, 1800

def clamp(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ap(t, s, d=0.6): return ease((t - s) / d)
def mix(c, a, base=BG): return tuple(int(base[i] + (c[i] - base[i]) * a) for i in range(3))
def fmt(n): return f"{int(round(n)):,}"

def T(d, x, y, s, font, c, a=1.0, anchor="la", base=BG, slide=22):
    if a <= 0: return
    d.text((x, y + (1 - a) * slide), s, font=font, fill=mix(c, a, base), anchor=anchor)

def tw(s, font): return font.getlength(s)

def fit(s, name, size, maxw):
    while size > 20 and tw(s, F(name, size)) > maxw: size -= 2
    return F(name, size)

def wrap(s, font, maxw):
    words, lines, cur = s.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if tw(trial, font) <= maxw: cur = trial
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def panel(d, box, a, fill=PANEL, r=18):
    if a <= 0: return
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0 + (1 - a) * 22, x1, y1 + (1 - a) * 22), r, fill=mix(fill, a))

def pill(d, x, y, s, c, a, base=BG, anchor_right=False):
    if a <= 0: return
    f = F(SEMI, 26); w = tw(s, f) + 44
    if anchor_right: x = x - w
    y += (1 - a) * 22
    d.rounded_rectangle((x, y - 24, x + w, y + 24), 24, fill=mix(mix(c, 0.18, base), a, base))
    d.ellipse((x + 16, y - 5, x + 26, y + 5), fill=mix(c, a, base))
    d.text((x + 34, y), s, font=f, fill=mix(c, a, base), anchor="lm")

def mountain(d, cx, cy, s, c):
    d.polygon([(cx - s, cy + s * 0.6), (cx - s * 0.15, cy - s * 0.7), (cx + s * 0.35, cy), (cx + s * 0.55, cy - s * 0.3), (cx + s, cy + s * 0.6)], fill=c)

def kicker(d, t, s): T(d, L, 150, s, F(MED, 28), MUTED, ap(t, 0.05))
def headline(d, t, s, y=196, size=62, start=0.2): T(d, L, y, s, F(DISP, size), INK, ap(t, start))

# ---------------------------------------------------------------- scenes
def s_title(d, t, dur):
    a = ap(t, 0.1, 0.9)
    mountain(d, 960, 372 + (1 - a) * 20, 52, mix(BLUE, a))
    T(d, 960, 470, "Northpeak Outfitters", F(DISP, 92), INK, ap(t, 0.3, 0.8), "mt")
    T(d, 960, 600, "Hagerstown DC  ·  Morning Briefing", F(MED, 40), MUTED, ap(t, 0.7, 0.8), "mt")
    w = 360 * ap(t, 1.0, 1.0)
    if w > 0: d.rectangle((960 - w, 676, 960 + w, 678), fill=LINE)
    T(d, 960, 712, "Thursday, December 3, 2026", F(SEMI, 40), INK, ap(t, 1.2, 0.8), "mt")
    T(d, 960, 1000, "Prototype  ·  sample data for a fictional brand", F(REG, 24), MUTED, ap(t, 1.6, 0.8), "mb", slide=0)

def s_headline(d, t, dur):
    kicker(d, t, "Look back  ·  Wednesday, Dec 2")
    c = ap(t, 0.3, 2.2)
    T(d, L - 8, 210, fmt(46180 * c), F(DISP, 236), INK, ap(t, 0.3))
    T(d, L, 480, "orders shipped", F(SEMI, 46), INK, ap(t, 0.6))
    T(d, L, 545, "of 48,612 received", F(REG, 34), MUTED, ap(t, 0.8))
    stats = [("96.4%", AMBER, "On-time ship  ·  target 98%"),
             ("7,940", RED, "Orders in backlog  ·  up 2,432 from Tuesday"),
             ("142 UPH", AMBER, "Units per labor hour  ·  plan 155")]
    x = 1110
    for i, (v, col, lab) in enumerate(stats):
        a = ap(t, 1.0 + i * 0.45); y = 200 + i * 150
        if i: d.line((x, y - 22, R, y - 22), fill=mix(LINE, a), width=2)
        T(d, x, y, v, F(DISP, 70), col, a)
        T(d, x, y + 84, lab, F(REG, 28), MUTED, a)
    a = ap(t, 3.0, 0.7)
    panel(d, (L, 770, R, 900), a)
    T(d, L + 44, 835, "We took in 2,432 more orders than we shipped. That backlog carries into today.",
      F(SEMI, 38), INK, a, "lm", base=PANEL)

def s_zones(d, t, dur):
    kicker(d, t, "Look back  ·  Throughput by zone")
    headline(d, t, "Zone C dragged the building down.")
    x0, span, vmax = 470, 1100, 180
    px = lambda v: x0 + span * v / vmax
    zones = [("Zone A", "Apparel", 158, GREEN), ("Zone B", "Footwear", 151, STEEL), ("Zone C", "Equipment", 118, RED)]
    a = ap(t, 0.6)
    pxp = px(155)
    if a > 0:
        for yy in range(350, 720, 18):
            d.line((pxp, yy, pxp, yy + 9), fill=mix(MUTED, a), width=2)
        T(d, pxp, 334, "Plan 155", F(MED, 24), MUTED, a, "ms", slide=0)
    for i, (z, sub, v, col) in enumerate(zones):
        y = 380 + i * 118; s = 0.8 + i * 0.35; a = ap(t, s)
        T(d, L, y + 4, z, F(SEMI, 36), INK, a)
        T(d, L, y + 48, sub, F(REG, 26), MUTED, a)
        g = ap(t, s + 0.1, 1.3)
        if g > 0:
            xe = x0 + (px(v) - x0) * g
            d.rounded_rectangle((x0, y + 8, xe, y + 72), 10, fill=col)
            if xe - x0 > 140:
                T(d, xe - 20, y + 40, fmt(v * g), F(DISP, 40), BG, ap(t, s + 0.3), "rm", base=col, slide=0)
    a = ap(t, 3.2, 0.7)
    panel(d, (L, 770, R, 920), a)
    T(d, L + 44, 796, "Why", F(SEMI, 28), AMBER, a, base=PANEL)
    T(d, L + 44, 840, "Replenishment fell behind picking: 214 pick-face stockouts in Zone C between 1 and 5 PM.",
      F(MED, 36), INK, a, base=PANEL)

def s_carriers(d, t, dur):
    kicker(d, t, "Look back  ·  Carriers and freight")
    headline(d, t, "UPS missed its second pull.")
    T(d, L, 282, "1,850 packages rolled to today's 6 PM pickup.", F(MED, 38), MUTED, ap(t, 0.4))
    cols = [(L, "Carrier", "la"), (930, "Packages", "ra"), (1230, "Pickups", "ra"), (1380, "Status", "la")]
    a = ap(t, 0.7)
    for x, h, an in cols: T(d, x, 384, h, F(MED, 26), MUTED, a, an, slide=0)
    d.line((L, 428, R, 428), fill=mix(LINE, a), width=2)
    rows = [("UPS", 22410, "2 of 3", "Missed pull", RED),
            ("FedEx", 14920, "2 of 2", "On time", GREEN),
            ("USPS", 8850, "1 of 1", "On time", GREEN)]
    for i, (c, n, p, st, col) in enumerate(rows):
        y = 470 + i * 96; a = ap(t, 1.0 + i * 0.35)
        T(d, L, y, c, F(SEMI, 40), INK, a)
        T(d, 930, y, fmt(n * ap(t, 1.0 + i * 0.35, 1.2)), F(SEMI, 40), INK, a, "ra")
        T(d, 1230, y, p, F(REG, 38), INK, a, "ra")
        pill(d, 1380, y + 24, st, col, ap(t, 1.3 + i * 0.35))
        d.line((L, y + 74, R, y + 74), fill=mix(LINE, a), width=1)
    a = ap(t, 3.0, 0.7)
    panel(d, (L, 800, R, 930), a)
    T(d, L + 44, 826, "Freight", F(SEMI, 28), AMBER, a, base=PANEL)
    T(d, L + 44, 868, "8 of 9 LTL and truckload departures on time. The truckload to Summit Sports DC left 3 hours late.",
      F(MED, 34), INK, a, base=PANEL)

def s_quality(d, t, dur):
    kicker(d, t, "Look back  ·  Accuracy and inbound")
    headline(d, t, "Accuracy held. Inbound is falling behind.")
    tiles = [("Mis-ship rate", "0.21%", "Target under 0.25%", GREEN),
             ("Short picks", "312", "198 of them in Zone C", AMBER),
             ("Dock-to-stock", "31 hrs", "Target 24 hrs", RED),
             ("Inbound POs", "14 of 16", "2 slipped to today", AMBER)]
    gap = 36; w = (R - L - 3 * gap) / 4
    for i, (lab, v, sub, col) in enumerate(tiles):
        x = L + i * (w + gap); a = ap(t, 0.7 + i * 0.3)
        panel(d, (x, 360, x + w, 760), a)
        if a > 0:
            yo = (1 - a) * 22
            d.ellipse((x + 36, 404 + yo, x + 52, 420 + yo), fill=mix(col, a, PANEL))
        T(d, x + 66, 396, lab, F(MED, 28), MUTED, a, base=PANEL)
        T(d, x + 36, 500, v, fit(v, DISP, 100, w - 72), col, a, base=PANEL)
        T(d, x + 36, 660, sub, F(REG, 27), MUTED, a, base=PANEL)
    T(d, L, 830, "Dock-to-stock is 7 hours over target — inbound receiving is the bottleneck to watch.",
      F(MED, 34), INK, ap(t, 2.6))

def s_today(d, t, dur):
    a = ap(t, 0.1, 0.7)
    T(d, L - 6, 380, "Today", F(DISP, 180), INK, a)
    T(d, L, 610, "Thursday, Dec 3  ·  Forecast and plan", F(MED, 42), MUTED, ap(t, 0.4))
    w = (R - L) * ap(t, 0.5, 1.6)
    if w > 0: d.rectangle((L, 700, L + w, 703), fill=BLUE)

def s_capacity(d, t, dur):
    kicker(d, t, "Today  ·  Volume vs. capacity")
    headline(d, t, "We're about 7,600 orders short.")
    T(d, L, 282, "Without action, the backlog grows again tonight.", F(MED, 38), MUTED, ap(t, 0.4))
    x0, span, vmax = 520, 1180, 62000
    px = lambda v: x0 + span * v / vmax
    # row 1: work to ship
    y1, y2, bh = 420, 590, 84
    a = ap(t, 0.8)
    T(d, L, y1 + 10, "Work to ship", F(SEMI, 34), INK, a)
    T(d, L, y1 + 52, "Backlog + forecast", F(REG, 26), MUTED, a)
    g = ap(t, 1.0, 1.4)
    if g > 0:
        xb = x0 + (px(7940) - x0) * g
        d.rounded_rectangle((x0, y1, max(xb, x0 + 20), y1 + bh), 10, fill=AMBER)
        xf = xb + (px(59940) - px(7940)) * g
        d.rounded_rectangle((xb + 4, y1, xf, y1 + bh), 10, fill=BLUE)
    la = ap(t, 2.0)
    T(d, x0 + 18, y1 + bh / 2, "7,940", F(SEMI, 28), BG, la, "lm", base=AMBER, slide=0)
    T(d, px(7940) + 26, y1 + bh / 2, "52,000 forecast", F(SEMI, 28), BG, la, "lm", base=BLUE, slide=0)
    T(d, px(59940) - 22, y1 + bh / 2, "59,940", F(DISP, 38), BG, la, "rm", base=BLUE, slide=0)
    # row 2: capacity
    a = ap(t, 1.4)
    T(d, L, y2 + 10, "Capacity at plan", F(SEMI, 34), INK, a)
    T(d, L, y2 + 52, "820 labor hrs × 155 UPH", F(REG, 26), MUTED, a)
    g = ap(t, 1.6, 1.4)
    if g > 0:
        xc = x0 + (px(52300) - x0) * g
        d.rounded_rectangle((x0, y2, xc, y2 + bh), 10, fill=STEEL)
    T(d, px(52300) - 22, y2 + bh / 2, "52,300", F(DISP, 38), BG, ap(t, 2.6), "rm", base=STEEL, slide=0)
    # gap bracket
    a = ap(t, 3.0, 0.6)
    if a > 0:
        xa, xb2 = px(52300), px(59940); c = mix(RED, a)
        d.rectangle((xa, y2, xb2, y2 + bh), fill=mix(mix(RED, 0.2), a), outline=c, width=3)
        for yy in range(y1 + bh, y2, 14): d.line((xa, yy, xa, yy + 7), fill=c, width=2)
        T(d, (xa + xb2) / 2, y2 + bh + 22, "Gap ≈ 7,640", F(DISP, 36), RED, a, "mt", slide=10)
    a = ap(t, 4.0, 0.7)
    panel(d, (L, 820, R, 940), a)
    T(d, L + 44, 880, "Adding about 120 labor hours on 2nd shift closes the gap.", F(SEMI, 38), INK, a, "lm", base=PANEL)

def s_timeline(d, t, dur):
    kicker(d, t, "Today  ·  The day ahead")
    headline(d, t, "Today's critical moments")
    x0, x1, ay = 170, 1750, 650
    px = lambda h: x0 + (x1 - x0) * (h - 6) / 16
    g = ap(t, 0.5, 1.4)
    if g > 0:
        d.line((x0, ay, x0 + (x1 - x0) * g, ay), fill=LINE, width=4)
        for h in range(6, 23, 2):
            if px(h) <= x0 + (x1 - x0) * g:
                lab = f"{(h - 1) % 12 + 1} {'AM' if h < 12 else 'PM'}"
                d.line((px(h), ay - 8, px(h), ay + 8), fill=LINE, width=2)
                d.text((px(h), ay + 22), lab, font=F(MED, 22), fill=MUTED, anchor="mt")
    ev = [  # hour, tier(+1 low-above, +2 high-above, -1 below), anchor, color, time, title, sub
        (7.0, 1, "l", BLUE, "7:00 AM", "Hot PO 4471 arrives", "4,200 jackets · frees 3,100 backorders"),
        (10.5, -1, "l", AMBER, "10:30 AM", "LTL appointments", "2 of 12 still unconfirmed"),
        (14.0, 1, "l", STEEL, "2:00 PM", "Wave 3 release", "Largest wave · 18,000 orders"),
        (18.0, -1, "l", RED, "6:00 PM", "UPS cutoff — at risk", "Includes 1,850 rolled packages"),
        (19.5, 2, "r", GREEN, "7:30 & 8:00 PM", "FedEx and USPS cutoffs", "On track"),
    ]
    tops = {1: 474, 2: 318, -1: 708}
    for i, (h, tier, an, col, tm, ti, sub) in enumerate(ev):
        a = ap(t, 1.6 + i * 0.75, 0.6)
        if a <= 0: continue
        x = px(h); top = tops[tier]
        if tier > 0: d.line((x, top + 116, x, ay), fill=mix(col, a), width=3)
        else: d.line((x, ay + 54, x, top + 28), fill=mix(col, a), width=3)
        d.ellipse((x - 11, ay - 11, x + 11, ay + 11), fill=mix(col, a), outline=BG, width=4)
        tx = x + 16 if an == "l" else x - 16; anc = "la" if an == "l" else "ra"
        if tier < 0: top += 40
        T(d, tx, top, tm, F(BOLD, 26), col, a, anc, slide=10)
        T(d, tx, top + 36, ti, F(SEMI, 32), INK, a, anc, slide=10)
        T(d, tx, top + 80, sub, F(REG, 25), MUTED, a, anc, slide=10)

def s_decisions(d, t, dur):
    kicker(d, t, "Decisions")
    headline(d, t, "Three calls to make before 9 AM")
    cards = [("Approve about 120 hours of 2nd-shift overtime", "Closes the 7,640-order gap and protects on-time ship.", "GM"),
             ("Lock in an extra UPS trailer for the 6 PM pull", "Covers 1,850 rolled packages plus today's volume.", "Transportation"),
             ("Fast-track PO 4471 to Door 7 on arrival", "4,200 jackets release 3,100 backordered orders.", "Inbound")]
    for i, (ti, sub, own) in enumerate(cards):
        y = 316 + i * 196; a = ap(t, 0.8 + i * 0.6)
        panel(d, (L, y, R, y + 172), a)
        if a > 0:
            yo = (1 - a) * 22; cy = y + 86 + yo
            d.ellipse((L + 40, cy - 38, L + 116, cy + 38), fill=mix(BLUE, a, PANEL))
            d.text((L + 78, cy), str(i + 1), font=F(DISP, 40), fill=mix(BG, a, PANEL), anchor="mm")
        T(d, L + 152, y + 38, ti, F(SEMI, 40), INK, a, base=PANEL)
        T(d, L + 152, y + 98, sub, F(REG, 30), MUTED, a, base=PANEL)
        pill(d, R - 40, y + 86, "Owner: " + own, STEEL, ap(t, 1.1 + i * 0.6), base=PANEL, anchor_right=True)

def s_end(d, t, dur):
    T(d, 960, 420, "That's today's briefing.", F(DISP, 88), INK, ap(t, 0.1, 0.8), "mt")
    T(d, 960, 560, "Next briefing: Friday, Dec 4 at 5:30 AM", F(MED, 40), MUTED, ap(t, 0.5, 0.8), "mt")

SCENES = [  # fn, duration, chrome, section
    (s_title, 5.0, False, None),
    (s_headline, 8.0, True, 0), (s_zones, 9.0, True, 0), (s_carriers, 9.0, True, 0), (s_quality, 7.5, True, 0),
    (s_today, 3.0, True, 1), (s_capacity, 10.0, True, 1), (s_timeline, 10.5, True, 1),
    (s_decisions, 11.0, True, 2), (s_end, 4.5, True, 3),
]
STARTS = []; _acc = 0
for s in SCENES: STARTS.append(_acc); _acc += s[1]
TOTAL = _acc
SECTIONS = [("Look back", 0), ("Today", 1), ("Decisions", 2)]
def sec_range(k):
    idx = [i for i, s in enumerate(SCENES) if s[3] == k]
    return STARTS[idx[0]], STARTS[idx[-1]] + SCENES[idx[-1]][1]

def chrome(d, gt, a):
    if a <= 0: return
    mountain(d, 142, 66, 22, mix(BLUE, a))
    d.text((180, 66), "Northpeak Outfitters", font=F(SEMI, 28), fill=mix(INK, a), anchor="lm")
    d.text((R, 66), "Hagerstown DC  ·  Morning Briefing  ·  Thu, Dec 3", font=F(MED, 24), fill=mix(MUTED, a), anchor="rm")
    d.line((L, 108, R, 108), fill=mix(LINE, a), width=2)
    gap = 16; w = (R - L - gap * 2) / 3
    for k, (name, _) in enumerate(SECTIONS):
        s0, s1 = sec_range(k); x = L + k * (w + gap)
        p = clamp((gt - s0) / (s1 - s0))
        active = s0 <= gt < s1
        d.rectangle((x, 1022, x + w, 1027), fill=mix(LINE, a))
        if p > 0: d.rectangle((x, 1022, x + w * p, 1027), fill=mix(BLUE if p < 1 else STEEL, a))
        d.text((x, 1004), name, font=F(SEMI if active else MED, 22), fill=mix(INK if active else MUTED, a), anchor="ls")

def frame(i, t):
    fn, dur, ch, _ = SCENES[i]
    gt = STARTS[i] + t
    base = Image.new("RGB", (W, H), BG)
    if ch:
        ca = ap(t, 0, 0.6) if i == 1 else 1.0
        if i == len(SCENES) - 1: ca *= 1 - clamp((t - (dur - 0.8)) / 0.8)
        chrome(ImageDraw.Draw(base), gt, ca)
    img = base.copy(); fn(ImageDraw.Draw(img), t, dur)
    out = 1 - clamp((t - (dur - 0.4)) / 0.4)
    if out < 1: img = Image.blend(base, img, out)
    return img

def render_scene(i, outdir):
    fn, dur, _, _ = SCENES[i]
    n = int(round(dur * FPS)); tmp = f"{outdir}/s{i:02d}.tmp.mp4"; fin = f"{outdir}/s{i:02d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for k in range(n): p.stdin.write(frame(i, k / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, fin)
    else: sys.exit(f"scene {i} failed")

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        i, t = int(sys.argv[2]), float(sys.argv[3])
        frame(i, t).save(sys.argv[4])
    elif mode == "scenes":
        for i in map(int, sys.argv[3:]): render_scene(i, sys.argv[2])
    print("total", TOTAL)
