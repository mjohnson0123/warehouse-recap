"""Warehouse Recap: broadcast-style morning briefing renderer.
Every figure comes from metrics.json (computed from the seeded database).
  python3 show.py still metrics.json <scene_key> <seconds> out.png [timings.json]
  python3 show.py render metrics.json outdir timings.json <scene indexes...>
"""
import sys, os, json, math, subprocess
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
INTER = "/usr/share/fonts/opentype/inter/"
ROBOTO = "/usr/share/fonts/truetype/google-fonts/ofl/roboto/Roboto[wdth,wght].ttf"
_fc = {}
def F(name, size):
    k = (name, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(INTER + name + ".otf", size)
    return _fc[k]
def RC(size, wght=700):
    k = ("rc", size, wght)
    if k not in _fc:
        f = ImageFont.truetype(ROBOTO, size); f.set_variation_by_axes([wght, 75]); _fc[k] = f
    return _fc[k]
REG, MED, SEMI, BOLD, DISP = "Inter-Regular", "Inter-Medium", "Inter-SemiBold", "Inter-Bold", "InterDisplay-Bold"

BG = (8, 10, 14); BAR = (13, 16, 22); PANEL = (18, 22, 30); LINE = (40, 47, 60)
INK = (240, 243, 247); MUTED = (136, 147, 163); DIM = (88, 98, 114)
BLUE = (41, 121, 255); TEAL = (20, 184, 166); GOLD = (245, 176, 50); RED = (242, 84, 84); GREEN = (46, 200, 124); STEEL = (112, 128, 152)
PAPER = (243, 245, 248); PAPER_INK = (12, 15, 20)
L, R, TOP, BOT = 80, 1840, 112, 868

def clamp(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ap(t, s, d=0.55): return ease((t - s) / d)
def mix(c, a, base=BG): return tuple(int(base[i] + (c[i] - base[i]) * a) for i in range(3))
def tw(s, f): return f.getlength(s)
def n0(x): return f"{int(round(x)):,}"
def hm(hhmm):
    h, m = map(int, hhmm.split(":")); return f"{(h - 1) % 12 + 1}{':%02d' % m if m else ''} {'AM' if h < 12 else 'PM'}"

def T(d, x, y, s, f, c, a=1.0, anchor="la", base=BG, slide=18):
    if a <= 0: return
    d.text((x, y + (1 - a) * slide), s, font=f, fill=mix(c, a, base), anchor=anchor)
def panel(d, box, a, fill=PANEL, r=10, title=None, base=BG):
    if a <= 0: return
    x0, y0, x1, y1 = box; o = (1 - a) * 18
    d.rounded_rectangle((x0, y0 + o, x1, y1 + o), r, fill=mix(fill, a, base))
    if title: d.text((x0 + 28, y0 + 26 + o), title, font=RC(24, 700), fill=mix(MUTED, a, fill))
def pill(d, x, y, s, c, a, base=PANEL, right=False, size=22):
    if a <= 0: return
    f = RC(size, 700); w = tw(s, f) + 30
    if right: x -= w
    y += (1 - a) * 18
    d.rounded_rectangle((x, y - 18, x + w, y + 18), 6, fill=mix(mix(c, 0.22, base), a, base))
    d.text((x + 15, y), s, font=f, fill=mix(c, a, base), anchor="lm")
def fit(s, name, size, maxw):
    while size > 18 and tw(s, F(name, size)) > maxw: size -= 2
    return F(name, size)

# ------------------------------------------------------------------ chrome
SECTIONS = {"brief": ("BRIEFING", BLUE), "back": ("LOOK BACK", BLUE), "today": ("TODAY", TEAL), "dec": ("DECISIONS", GOLD), "none": ("", BLUE)}

def build_ticker(M):
    S, C, CP, LK, Q, I, TD = M["scorecard"], M["cost"], M["carrier_plan"], M["leakage"], M["quality"], M["invoice"], M["today"]
    ups = next(x for x in CP["rows"] if x["carrier"] == "UPS")
    items = [("ORDERS SHIPPED", n0(S["shipped"]), None, None), ("ON-TIME SHIP", f"{S['on_time_pct']}%", f"{S['on_time_pct'] - S['on_time_target']:+.1f} vs target", RED),
             ("BACKLOG", n0(S["open_end"]), f"+{n0(S['backlog_change'])}", RED), ("COST / PKG", f"${C['cpp']:.2f}", f"+{C['delta_pct']}%", RED),
             ("SITE UPH", str(M["labor"]["site_uph"]), f"std {int(M['labor']['std_uph'])}", GOLD), ("UPS PROJECTED", n0(ups["projected"]), f"cap {n0(ups['cap'])}", RED),
             ("IN BUILDING 5 AM", n0(TD["in_building"]), None, None), ("MIS-SHIP", f"{Q['mis_ship_pct']}%", "under ceiling", GREEN),
             ("DOCK-TO-STOCK", f"{Q['dock_to_stock']} hrs", f"target {int(Q['dock_to_stock_target'])}", RED), ("RATE-SHOP LEAK", f"${n0(LK['dollars'])}", "yesterday", GOLD),
             ("INVOICE DISPUTABLE", f"${n0(I['recoverable'])}", "UPS 2648", GOLD)]
    f1, f2, f3 = RC(26, 600), RC(26, 800), RC(24, 700)
    segs, x = [], 0
    for lab, val, chg, col in items:
        segs.append((x, lab, val, chg, col)); x += tw(lab, f1) + 14 + tw(val, f2) + (tw(chg, f3) + 40 if chg else 0) + 70
    width = int(x)
    img = Image.new("RGB", (width * 2 + W, 62), (16, 19, 25)); d = ImageDraw.Draw(img)
    for rep in range(3):
        for x0, lab, val, chg, col in segs:
            x = x0 + rep * width
            if x > img.width: break
            d.text((x, 31), lab, font=f1, fill=MUTED, anchor="lm"); x += tw(lab, f1) + 14
            d.text((x, 31), val, font=f2, fill=INK, anchor="lm"); x += tw(val, f2)
            if chg:
                x += 16; up = chg.startswith("+")
                tri = [(x, 39), (x + 14, 39), (x + 7, 25)] if up else [(x, 25), (x + 14, 25), (x + 7, 39)]
                if col in (RED, GOLD, GREEN) and not chg[0] in "+-": tri = None
                if tri: d.polygon(tri, fill=col); x += 22
                d.text((x, 31), chg, font=f3, fill=col, anchor="lm")
            d.text((x0 + rep * width - 36, 31), "|", font=f1, fill=LINE, anchor="lm") if x0 else None
    return img, width

def chrome(d, img, gt, sec, headline, st, M, ticker, a=1.0):
    if a <= 0: return
    # top bar
    d.rectangle((0, 0, W, 84), fill=mix(BAR, a))
    d.rectangle((0, 0, 96, 84), fill=mix(BLUE, a))
    d.text((48, 43), "WR", font=F(DISP, 40), fill=mix(INK, a, BLUE), anchor="mm")
    d.text((120, 43), "WAREHOUSE RECAP", font=RC(36, 800), fill=mix(INK, a, BAR), anchor="lm")
    d.text((120 + tw("WAREHOUSE RECAP", RC(36, 800)) + 22, 44), "Morning operations briefing", font=F(MED, 22), fill=mix(MUTED, a, BAR), anchor="lm")
    d.text((R + 40, 32), "THURSDAY, DECEMBER 3, 2026", font=RC(24, 700), fill=mix(INK, a, BAR), anchor="rm")
    d.text((R + 40, 60), f"{M['brand'].upper()}  ·  {M['site'].upper()}  ·  SAMPLE DATA", font=RC(20, 600), fill=mix(MUTED, a, BAR), anchor="rm")
    d.rectangle((0, 84, W, 87), fill=mix(BLUE, a))
    # lower third: section tab + headline strip
    name, col = SECTIONS[sec]
    if headline:
        wipe = ap(st, 0.05, 0.5) * a
        if wipe > 0:
            d.rectangle((0, 892, 300, 966), fill=mix(col, a))
            d.text((150, 929), name, font=RC(30, 800), fill=mix(PAPER_INK if col == GOLD else INK, a, col), anchor="mm")
            x1 = 300 + (W - 300) * wipe
            d.rectangle((300, 892, x1, 966), fill=mix(PAPER, a))
            hf = fit(headline, BOLD, 38, W - 380)
            if wipe > 0.6: d.text((336, 929), headline, font=hf, fill=mix(PAPER_INK, ap(st, 0.3, 0.4) * a, PAPER), anchor="lm")
    # ticker
    d.rectangle((0, 966, W, 1028), fill=mix((16, 19, 25), a))
    off = int(gt * 110) % ticker[1]
    if a >= 1: img.paste(ticker[0].crop((off, 0, off + W - 300, 62)), (300, 966))
    d.rectangle((0, 966, 300, 1028), fill=mix((30, 36, 46), a))
    d.text((150, 997), "DC PULSE", font=RC(28, 800), fill=mix(INK, a, (30, 36, 46)), anchor="mm")
    d.rectangle((0, 1028, W, H), fill=mix(BAR, a))
    d.text((40, 1054), "All figures computed from a seeded demo database for a fictional brand.", font=F(REG, 20), fill=mix(DIM, a, BAR), anchor="lm")
    d.text((R + 40, 1054), "Next briefing: Fri 5:30 AM ET", font=RC(22, 600), fill=mix(MUTED, a, BAR), anchor="rm")

# ------------------------------------------------------------------ building blocks
def kpi(d, box, t, s, label, value, sub, col, base=BG):
    a = ap(t, s); panel(d, box, a)
    x0, y0, x1, y1 = box
    if a <= 0: return
    d.rectangle((x0, y0 + (1 - a) * 18, x0 + 6, y1 + (1 - a) * 18), fill=mix(col, a))
    T(d, x0 + 34, y0 + 30, label, RC(26, 700), MUTED, a, base=PANEL)
    T(d, x0 + 34, y0 + 72, value, fit(value, DISP, 80, x1 - x0 - 60), INK if col in (BLUE, STEEL) else col, a, base=PANEL)
    T(d, x0 + 34, y1 - 52, sub, F(REG, 25), MUTED, a, base=PANEL)

def hbar(d, x0, y, w, h, frac, col, g):
    if g <= 0: return
    d.rounded_rectangle((x0, y, x0 + max(w * frac * g, 8), y + h), 5, fill=col)

# ------------------------------------------------------------------ scenes
def s_intro(d, t, M, dur):
    g = ap(t, 0.0, 0.9)
    for k, (yy, col) in enumerate([(540, BLUE), (562, TEAL), (584, (60, 70, 90))]):
        w = W * ap(t, 0.1 + k * 0.12, 0.9)
        d.rectangle((0, yy, w, yy + 12), fill=col)
    a = ap(t, 0.8, 0.7)
    if a > 0:
        d.rectangle((560, 330, 560 + 130, 330 + 130), fill=mix(BLUE, a))
        d.text((625, 397), "WR", font=F(DISP, 64), fill=mix(INK, a, BLUE), anchor="mm")
    T(d, 720, 330, "WAREHOUSE RECAP", RC(96, 800), INK, ap(t, 1.0, 0.7))
    T(d, 724, 436, "MORNING OPERATIONS BRIEFING", RC(36, 600), MUTED, ap(t, 1.3, 0.7))
    T(d, 960, 640, f"{M['brand']}  ·  {M['site']}  ·  Thursday, December 3, 2026", F(MED, 36), INK, ap(t, 2.0, 0.8), "mt")
    T(d, 960, 1010, "Demo with seeded data for a fictional brand", F(REG, 22), DIM, ap(t, 2.4, 0.8), "mt", slide=0)

def s_open(d, t, M, dur):
    TD, CP, C = M["today"], M["carrier_plan"], M["cost"]
    T(d, L, TOP + 8, "THE THREE THINGS THAT MATTER TODAY", RC(30, 700), MUTED, ap(t, 0.2))
    cards = [("CAPACITY", n0(TD["gap"]), "orders over planned capacity", RED, "Demand {} vs capacity {}".format(n0(TD["demand"]), n0(TD["capacity"]))),
             ("CARRIERS", "+" + n0(CP["over_cap"]), "UPS packages over peak cap", GOLD, "Projected {} vs cap {}".format(n0(CP["rows"][0]["projected"]), n0(CP["rows"][0]["cap"]))),
             ("COST", f"+{C['delta_pct']}%", "cost per package vs baseline", GOLD, f"${C['cpp']:.2f} vs ${C['baseline_cpp']:.2f}")]
    gap = 40; w = (R - L - 2 * gap) / 3
    for i, (k, v, lab, col, sub) in enumerate(cards):
        x = L + i * (w + gap); a = ap(t, 0.8 + i * 1.6)
        panel(d, (x, 190, x + w, 820), a)
        if a <= 0: continue
        o = (1 - a) * 18
        d.rectangle((x, 190 + o, x + w, 198 + o), fill=mix(col, a))
        T(d, x + 40, 236, f"{i + 1}  ·  {k}", RC(30, 800), col, a, base=PANEL)
        T(d, x + 40, 330, v, fit(v, DISP, 150, w - 80), INK, a, base=PANEL)
        T(d, x + 40, 520, lab, F(SEMI, 34), INK, a, base=PANEL)
        d.line((x + 40, 640 + o, x + w - 40, 640 + o), fill=mix(LINE, a, PANEL), width=2)
        T(d, x + 40, 672, sub, F(REG, 28), MUTED, a, base=PANEL)

def s_scorecard(d, t, M, dur):
    S = M["scorecard"]
    gap = 32; w = (R - L - 3 * gap) / 4
    tiles = [("ORDERS RECEIVED", n0(S["received"]), "Wednesday, Dec 2", STEEL),
             ("ORDERS SHIPPED", n0(S["shipped"]), f"{n0(S['units'])} units  ·  {S['units_per_order']} per order", STEEL),
             ("ON-TIME SHIP", f"{S['on_time_pct']}%", f"Target {S['on_time_target']:g}%  ·  {n0(S['missed'])} missed", RED),
             ("BACKLOG", n0(S["open_end"]), f"Up {n0(S['backlog_change'])} from {n0(S['open_start'])}", RED)]
    for i, (lab, v, sub, col) in enumerate(tiles):
        x = L + i * (w + gap); kpi(d, (x, TOP + 10, x + w, TOP + 290), t, 0.5 + i * 0.5, lab, v, sub, col)
    # order flow equation
    a = ap(t, 3.0); panel(d, (L, 460, R, 840), a, title="ORDER FLOW  ·  WEDNESDAY")
    if a <= 0: return
    eq = [("Open at midnight", S["open_start"], STEEL), ("+  Received", S["received"], BLUE), ("−  Shipped", S["shipped"], TEAL), ("=  Open tonight", S["open_end"], RED)]
    vmax = S["received"]; x0, bw = L + 360, R - L - 520
    for i, (lab, v, col) in enumerate(eq):
        y = 520 + i * 62; b = ap(t, 3.3 + i * 0.35)
        T(d, L + 32, y + 8, lab, F(SEMI, 30), INK, b, base=PANEL)
        if b > 0: hbar(d, x0, y + 4 + (1 - b) * 18, bw, 40, v / vmax, mix(col, b, PANEL), ap(t, 3.4 + i * 0.35, 0.9))
        T(d, x0 + bw * v / vmax * ap(t, 3.4 + i * 0.35, 0.9) + 18, y + 8, n0(v), F(DISP, 32), INK, ap(t, 3.9 + i * 0.35), base=PANEL, slide=0)
    T(d, L + 32, 798, f"{n0(S['missed'])} orders missed their ship-by date, {n0(S['missed_zone_c'])} of them in Zone C.", F(MED, 26), GOLD, ap(t, 5.2), base=PANEL)

def s_labor(d, t, M, dur):
    LB = M["labor"]; std = LB["std_uph"]
    a = ap(t, 0.3); panel(d, (L, TOP + 10, 1000, 840), a, title="UNITS PER LABOR HOUR  ·  PICK & PACK")
    x0, span, vmax = L + 200, 600, 180
    px = lambda v: x0 + span * v / vmax
    if a > 0:
        for yy in range(230, 760, 16): d.line((px(std), yy, px(std), yy + 8), fill=mix(MUTED, a, PANEL), width=2)
        T(d, px(std), 214, f"Standard {int(std)}", RC(24, 700), MUTED, a, "ms", base=PANEL, slide=0)
    cols = {"A": GREEN, "B": STEEL, "C": RED}; names = {"A": "Apparel", "B": "Footwear", "C": "Equipment"}
    for i, z in enumerate(LB["zones"]):
        y = 270 + i * 160; b = ap(t, 0.8 + i * 0.4)
        T(d, L + 32, y + 6, f"Zone {z['zone']}", F(SEMI, 34), INK, b, base=PANEL)
        T(d, L + 32, y + 50, names[z["zone"]], F(REG, 24), MUTED, b, base=PANEL)
        g = ap(t, 1.0 + i * 0.4, 1.2)
        if g > 0:
            xe = x0 + (px(z["uph"]) - x0) * g
            d.rounded_rectangle((x0, y + 4, xe, y + 78), 6, fill=cols[z["zone"]])
            if xe - x0 > 120: d.text((xe - 18, y + 41), str(round(z["uph"] * g)), font=F(DISP, 40), fill=BG, anchor="rm")
        T(d, x0, y + 100, f"{n0(z['units'])} units  ·  {z['actual']:.0f} hrs vs {z['planned']:.0f} planned", F(REG, 22), MUTED, ap(t, 1.6 + i * 0.4), base=PANEL, slide=0)
    a = ap(t, 2.4); panel(d, (1040, TOP + 10, R, 840), a, title="LABOR HOURS BY FUNCTION")
    cx = [1072, 1450, 1600, 1770]
    for k, hdr in enumerate(["Function", "Plan", "Actual", "Var."]):
        T(d, cx[k], 200, hdr, RC(24, 700), MUTED, a, "la" if k == 0 else "ra", base=PANEL, slide=0)
    for i, f in enumerate(LB["functions"]):
        y = 250 + i * 76; b = ap(t, 2.7 + i * 0.3)
        if b > 0: d.line((1072, y - 12, 1800, y - 12), fill=mix(LINE, b, PANEL), width=1)
        T(d, cx[0], y + 8, f["function"], F(SEMI, 28), INK, b, base=PANEL)
        T(d, cx[1], y + 8, f"{f['planned']:.0f}", F(REG, 28), INK, b, "ra", base=PANEL)
        T(d, cx[2], y + 8, f"{f['actual']:.0f}", F(REG, 28), INK, b, "ra", base=PANEL)
        v = f["variance"]; col = RED if (v > 0 and f["function"] != "Replenishment") or (v < 0 and f["function"] == "Replenishment") else MUTED
        T(d, cx[3], y + 8, f"{v:+.0f}", F(SEMI, 28), col, b, "ra", base=PANEL)
    b = ap(t, 4.2)
    if b > 0:
        d.rounded_rectangle((1072, 630 + (1 - b) * 18, 1808, 800 + (1 - b) * 18), 8, fill=mix((36, 22, 26), b, PANEL))
    T(d, 1100, 652, "OVER STANDARD", RC(24, 700), RED, b, base=(36, 22, 26))
    T(d, 1100, 690, f"{LB['direct_over_hrs']} hrs  ·  ${n0(LB['direct_over_dollars'])}", F(DISP, 50), INK, b, base=(36, 22, 26))
    T(d, 1100, 758, f"Pick & pack at ${LB['wage']:.2f}/hr loaded labor", F(REG, 22), MUTED, b, base=(36, 22, 26))

def s_rootcause(d, t, M, dur):
    SO = M["stockouts"]
    a = ap(t, 0.3); panel(d, (L, TOP + 10, 1300, 840), a, title="ZONE C PICK-FACE STOCKOUTS BY HOUR  ·  WEDNESDAY")
    hrs = SO["zone_c_by_hour"]; vmax = max(v for h, v in hrs)
    x0, x1, yb, ht = L + 60, 1260, 760, 440
    bw = (x1 - x0) / len(hrs)
    if a > 0: d.line((x0, yb, x1, yb), fill=mix(LINE, a, PANEL), width=2)
    for i, (h, v) in enumerate(hrs):
        g = ap(t, 0.8 + i * 0.06, 0.8); hot = 13 <= h <= 16
        x = x0 + i * bw
        if g > 0:
            hh = ht * v / vmax * g
            d.rounded_rectangle((x + 8, yb - max(hh, 4), x + bw - 8, yb), 4, fill=RED if hot else STEEL)
            if hot and g > 0.9: d.text((x + bw / 2, yb - hh - 14), str(v), font=F(DISP, 30), fill=INK, anchor="ms")
        if a > 0 and i % 2 == 0:
            d.text((x + bw / 2, yb + 16), hm(f"{h}:00").replace(" ", ""), font=RC(20, 600), fill=mix(MUTED, a, PANEL), anchor="mt")
    b = ap(t, 2.4)
    if b > 0:
        xa, xb = x0 + 7 * bw, x0 + 11 * bw
        d.rectangle((xa, 222, xb, 228), fill=mix(RED, b, PANEL))
        T(d, (xa + xb) / 2, 240, f"{SO['zone_c_1to5']} stockouts, 1–5 PM", RC(26, 800), RED, b, "mt", base=PANEL, slide=0)
    # replenishment meter
    a = ap(t, 3.0); panel(d, (1340, TOP + 10, R, 840), a, title="REPLENISHMENT HOURS")
    T(d, 1372, 200, f"{SO['replen_actual']:.0f}", F(DISP, 130), RED, a, base=PANEL)
    T(d, 1372 + tw(f"{SO['replen_actual']:.0f}", F(DISP, 130)) + 16, 290, f"of {SO['replen_planned']:.0f} planned", F(SEMI, 30), MUTED, a, base=PANEL)
    g = ap(t, 3.4, 1.0)
    if a > 0:
        d.rounded_rectangle((1372, 400, 1808, 430), 6, fill=mix(LINE, a, PANEL))
        if g > 0: d.rounded_rectangle((1372, 400, 1372 + 436 * SO["replen_actual"] / SO["replen_planned"] * g, 430), 6, fill=RED)
    T(d, 1372, 470, f"{SO['replen_short']} hours short of plan", F(SEMI, 32), INK, ap(t, 3.8), base=PANEL)
    pp = next(f for f in M["labor"]["functions"] if f["function"] == "Pick & pack")
    T(d, 1372, 520, f"Pick & pack ran {pp['variance']:+.0f} hrs over plan", F(REG, 26), MUTED, ap(t, 4.0), base=PANEL)
    T(d, 1372, 556, "while replenishment ran short.", F(REG, 26), MUTED, ap(t, 4.0), base=PANEL)
    T(d, 1372, 660, "STOCKOUTS FOR THE DAY", RC(22, 700), MUTED, ap(t, 4.3), base=PANEL)
    zt = SO["by_zone"]
    T(d, 1372, 696, f"C  {zt['C']}    A  {zt['A']}    B  {zt['B']}", F(DISP, 40), INK, ap(t, 4.4), base=PANEL)

def s_carriers(d, t, M, dur):
    C = M["carriers"]
    a = ap(t, 0.3); panel(d, (L, TOP + 10, 1220, 840), a, title="PARCEL CARRIERS  ·  WEDNESDAY")
    cx = [L + 32, 520, 900, 1188]
    for k, hdr in enumerate(["Carrier", "Packages", "Share", "Pickups"]):
        T(d, cx[k], 200, hdr, RC(24, 700), MUTED, a, "la" if k in (0, 2) else "ra", base=PANEL, slide=0)
    for i, r in enumerate(C["rows"]):
        y = 260 + i * 120; b = ap(t, 0.8 + i * 0.4)
        if b > 0: d.line((L + 32, y - 20, 1188, y - 20), fill=mix(LINE, b, PANEL), width=1)
        T(d, cx[0], y + 10, r["carrier"], F(SEMI, 40), INK, b, base=PANEL)
        T(d, cx[1], y + 10, n0(r["packages"]), F(DISP, 40), INK, b, "ra", base=PANEL)
        g = ap(t, 1.0 + i * 0.4, 1.0)
        if b > 0:
            d.rounded_rectangle((580, y + 22, 860, y + 46), 5, fill=mix(LINE, b, PANEL))
            if g > 0: d.rounded_rectangle((580, y + 22, 580 + 280 * r["share"] / 100 * g, y + 46), 5, fill=BLUE)
        T(d, 870, y + 14, f"{r['share']:.0f}%", F(SEMI, 28), INK, b, base=PANEL)
        pill(d, 1188, y + 34, f"{r['pulls_ok']} of {r['pulls']}  ·  {r['status']}", RED if r["status"] != "On time" else GREEN, ap(t, 1.3 + i * 0.4), right=True)
    T(d, L + 32, 650, f"UPS no-showed its {hm(C['missed_time'])} pull.", F(SEMI, 32), INK, ap(t, 2.6), base=PANEL)
    T(d, L + 32, 698, f"{n0(C['rolled'])} packages rolled to today's pickups.", F(REG, 30), MUTED, ap(t, 2.8), base=PANEL)
    a = ap(t, 3.2); RD = (36, 22, 26)
    panel(d, (1260, TOP + 10, R, 840), a, fill=RD, title="LABELED, NO CARRIER SCAN")
    T(d, 1292, 210, n0(C["rolled"]), F(DISP, 110), RED, a, base=RD)
    T(d, 1292, 340, "UPS  ·  labeled yesterday", F(SEMI, 28), INK, a, base=RD)
    T(d, 1292, 378, "Customers see “shipped.”", F(REG, 26), MUTED, a, base=RD)
    b = ap(t, 4.2)
    if b > 0: d.line((1292, 450, 1808, 450), fill=mix(LINE, b, RD), width=2)
    T(d, 1292, 480, n0(C["unscanned_24h"]), F(DISP, 110), GOLD, b, base=RD)
    T(d, 1292, 610, f"{C['unscanned_carrier']}  ·  no scan since Monday", F(SEMI, 28), INK, b, base=RD)
    T(d, 1292, 648, "Over 24 hours. Trace or reship.", F(REG, 26), MUTED, b, base=RD)

def s_cost(d, t, M, dur):
    C = M["cost"]
    a = ap(t, 0.3); panel(d, (L, TOP + 10, 700, 840), a, title="COST PER PACKAGE")
    T(d, L + 32, 200, f"${C['cpp']:.2f}", F(DISP, 120), INK, a, base=PANEL)
    T(d, L + 32, 340, f"+${C['delta']:.2f}  ·  +{C['delta_pct']}% vs baseline", F(SEMI, 32), RED, ap(t, 0.6), base=PANEL)
    T(d, L + 32, 390, f"Baseline ${C['baseline_cpp']:.2f}: average of the last four Wednesdays", F(REG, 22), MUTED, ap(t, 0.8), base=PANEL)
    # trend
    tr = C["trend"]; x0, x1, y0, y1 = L + 50, 660, 500, 700
    vmin, vmax = min(v for _, v in tr) - 0.4, max(v for _, v in tr) + 0.3
    pts = [(x0 + (x1 - x0) * i / (len(tr) - 1), y1 - (y1 - y0) * (v - vmin) / (vmax - vmin)) for i, (_, v) in enumerate(tr)]
    g = ap(t, 1.2, 1.4)
    if g > 0:
        n = 1 + (len(pts) - 1) * g; k = int(n)
        seg = pts[:k] + ([(pts[k - 1][0] + (pts[min(k, len(pts) - 1)][0] - pts[k - 1][0]) * (n - k), pts[k - 1][1] + (pts[min(k, len(pts) - 1)][1] - pts[k - 1][1]) * (n - k))] if k < len(pts) else [])
        d.line(seg, fill=BLUE, width=5, joint="curve")
        for i, (x, y) in enumerate(pts[:k]):
            d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=RED if i == len(pts) - 1 else BLUE, outline=PANEL, width=3)
            lab = tr[i][0][5:].replace("-", "/").lstrip("0")
            d.text((x, y1 + 30), lab, font=RC(22, 600), fill=MUTED, anchor="mt")
            d.text((x, y - 18), f"${tr[i][1]:.2f}", font=RC(22, 700), fill=INK, anchor="ms")
    T(d, L + 32, 790, "Wednesdays, cost per package", F(REG, 22), MUTED, ap(t, 1.4), base=PANEL, slide=0)
    # waterfall
    a = ap(t, 2.0); panel(d, (740, TOP + 10, R, 840), a, title="WHAT MOVED COST PER PACKAGE")
    steps = [("Baseline", C["baseline_cpp"], "total")] + [(k, v, "delta") for k, v in C["parts"]] + [("Yesterday", C["cpp"], "total")]
    lo, hi = C["baseline_cpp"] - 0.35, C["cpp"] + 0.25
    yb, yt = 760, 250
    py = lambda v: yb - (yb - yt) * (v - lo) / (hi - lo)
    bw = (R - 780) / len(steps); run = C["baseline_cpp"]
    for i, (lab, v, kind) in enumerate(steps):
        g = ap(t, 2.4 + i * 0.45, 0.6); x = 780 + i * bw
        if kind == "total": top, bot, col = py(v), yb, STEEL if i == 0 else RED
        else: top, bot, col = py(run + v), py(run), GOLD; run += v
        if g > 0:
            d.rectangle((x + 20, bot - (bot - top) * g, x + bw - 20, bot), fill=col)
            val = f"${v:.2f}" if kind == "total" else f"+{v * 100:.0f}¢"
            if g > 0.9: d.text((x + bw / 2, top - 14), val, font=F(DISP, 32), fill=INK, anchor="ms")
            if i < len(steps) - 1 and g > 0.9:
                ny = py(run) if kind == "delta" else top
                for xx in range(int(x + bw - 20), int(x + bw + 20), 10): d.line((xx, ny, xx + 5, ny), fill=MUTED, width=2)
        words = lab.split(" ")
        T(d, x + bw / 2, yb + 18, words[0], RC(22, 700), MUTED, ap(t, 2.4 + i * 0.45), "mt", base=PANEL, slide=0)
        if len(words) > 1: T(d, x + bw / 2, yb + 44, " ".join(words[1:]), RC(22, 700), MUTED, ap(t, 2.4 + i * 0.45), "mt", base=PANEL, slide=0)

def s_money(d, t, M, dur):
    LK, I = M["leakage"], M["invoice"]
    a = ap(t, 0.3); panel(d, (L, TOP + 10, 900, 840), a, title="RATE-SHOP LEAKAGE  ·  YESTERDAY")
    T(d, L + 32, 200, f"${n0(LK['dollars'])}", F(DISP, 120), GOLD, a, base=PANEL)
    T(d, L + 32, 340, f"{n0(LK['packages'])} packages shipped on a costlier service", F(SEMI, 30), INK, ap(t, 0.6), base=PANEL)
    T(d, L + 32, 382, "than the cheapest one that met the promise date", F(REG, 26), MUTED, ap(t, 0.7), base=PANEL)
    b = ap(t, 1.4)
    if b > 0: d.rounded_rectangle((L + 32, 470 + (1 - b) * 18, 868, 640 + (1 - b) * 18), 8, fill=mix((28, 34, 44), b, PANEL))
    T(d, L + 60, 492, "BIGGEST SOURCE", RC(22, 700), MUTED, b, base=(28, 34, 44))
    T(d, L + 60, 528, f"{LK['top_from']}  →  {LK['top_to']}", F(SEMI, 32), INK, b, base=(28, 34, 44))
    T(d, L + 60, 580, f"{n0(LK['top_n'])} packages  ·  ${n0(LK['top_dollars'])}  ·  pinned rate-shop rule", F(REG, 24), MUTED, b, base=(28, 34, 44))
    T(d, L + 32, 700, f"About ${n0(LK['monthly'])} a month at this rate", F(SEMI, 32), GOLD, ap(t, 2.0), base=PANEL)
    a = ap(t, 2.6); panel(d, (940, TOP + 10, R, 840), a, title=f"UPS INVOICE {I['id'][-4:]}  ·  SHIP WEEK {I['week'].upper()}")
    T(d, 972, 200, f"${n0(I['recoverable'])}", F(DISP, 120), GREEN, a, base=PANEL)
    T(d, 972, 340, f"disputable of ${n0(I['extra_billed'])} in extra charges", F(SEMI, 30), INK, ap(t, 2.9), base=PANEL)
    vmax = max(c["billed"] for c in I["categories"])
    for i, c in enumerate(I["categories"]):
        y = 430 + i * 128; b = ap(t, 3.4 + i * 0.4)
        T(d, 972, y, c["type"], F(SEMI, 28), INK, b, base=PANEL)
        g = ap(t, 3.6 + i * 0.4, 1.0)
        if b > 0:
            d.rounded_rectangle((972, y + 46, 972 + 560 * c["billed"] / vmax * g + 6, y + 76), 5, fill=mix(LINE, b, PANEL))
            if g > 0: d.rounded_rectangle((972, y + 46, 972 + 560 * c["disputable"] / vmax * g + 6, y + 76), 5, fill=GREEN)
        T(d, R - 32, y + 44, f"${n0(c['disputable'])} of ${n0(c['billed'])}", F(SEMI, 26), INK, ap(t, 4.0 + i * 0.4), "ra", base=PANEL, slide=0)
        T(d, 972, y + 86, f"{n0(c['count'])} charges", F(REG, 22), MUTED, ap(t, 4.0 + i * 0.4), base=PANEL, slide=0)

def s_quality(d, t, M, dur):
    Q, FR = M["quality"], M["freight_lb"]
    gap = 32; w = (R - L - 3 * gap) / 4
    tiles = [("MIS-SHIP RATE", f"{Q['mis_ship_pct']}%", f"{Q['mis_ships']} orders  ·  ceiling {Q['mis_ship_max']}%", GREEN),
             ("SHORT PICKS", n0(Q["short_picks"]), f"{Q['short_picks_c']} of them in Zone C", GOLD),
             ("INBOUND POS", f"{Q['asn_arrived']} of {Q['asn_scheduled']}", f"{Q['asn_scheduled'] - Q['asn_arrived']} slipped to today", GOLD),
             ("DOCK-TO-STOCK", f"{Q['dock_to_stock']:.0f} hrs", f"Target {Q['dock_to_stock_target']:.0f} hrs", RED)]
    for i, (lab, v, sub, col) in enumerate(tiles):
        x = L + i * (w + gap); kpi(d, (x, TOP + 10, x + w, TOP + 330), t, 0.5 + i * 0.6, lab, v, sub, col)
    a = ap(t, 3.4); panel(d, (L, 500, R, 840), a, title="OUTBOUND FREIGHT  ·  LTL & TRUCKLOAD")
    T(d, L + 32, 570, f"{FR['on_time']} of {FR['loads']}", F(DISP, 96), INK, a, base=PANEL)
    T(d, L + 32 + tw(f"{FR['on_time']} of {FR['loads']}", F(DISP, 96)) + 30, 600, "loads departed on time", F(SEMI, 34), MUTED, a, base=PANEL)
    pill(d, L + 32, 740, f"{FR['late_mode']} to {FR['late_dest']} left {FR['late_hrs']:g} hours late", GOLD, ap(t, 4.0), size=26)

def s_inbuilding(d, t, M, dur):
    TD = M["today"]
    gap = 32; w = (R - L - 2 * gap) / 3
    tiles = [("IN THE BUILDING  ·  5 AM", n0(TD["in_building"]), f"{n0(TD['open_midnight'])} carried over + {n0(TD['overnight'])} overnight", STEEL),
             ("MUST SHIP TODAY", n0(TD["must_ship"]), "Due by promise date; fits within plan", GREEN),
             ("FORECAST THROUGH MIDNIGHT", n0(TD["forecast_rest"]), "More orders still to drop", STEEL)]
    for i, (lab, v, sub, col) in enumerate(tiles):
        x = L + i * (w + gap); kpi(d, (x, TOP + 10, x + w, TOP + 290), t, 0.5 + i * 0.6, lab, v, sub, col)
    a = ap(t, 2.6); panel(d, (L, 450, R, 840), a, title="TODAY'S DEMAND VS. PLANNED CAPACITY  ·  ORDERS")
    parts = [("Past due", TD["past_due"], RED), ("Due today", TD["due_today_open"], GOLD), ("Overnight", TD["overnight"], BLUE), ("Forecast", TD["forecast_rest"], STEEL)]
    x0, bw, vmax = L + 40, R - L - 120, TD["demand"] * 1.04
    px = lambda v: x0 + bw * v / vmax
    g = ap(t, 3.0, 1.6); run = 0; y = 600
    for i, (lab, v, col) in enumerate(parts):
        xa, xb = px(run), px(run + v)
        if g > 0:
            xe = min(xb, x0 + bw * g * TD["demand"] / vmax)
            if xe > xa: d.rectangle((xa, y, xe, y + 80), fill=col); d.line((xa, y, xa, y + 80), fill=PANEL, width=3)
        lx = L + 40 + i * 300; la = ap(t, 3.2 + i * 0.3)
        if la > 0: d.rectangle((lx, y + 112, lx + 18, y + 130), fill=mix(col, la, PANEL))
        T(d, lx + 30, y + 108, f"{lab}  {n0(v)}", F(SEMI, 24), INK, la, base=PANEL, slide=0)
        run += v
    b = ap(t, 4.8)
    if b > 0:
        xc = px(TD["capacity"]); xd = px(TD["demand"])
        d.line((xc, 540, xc, 700), fill=mix(INK, b, PANEL), width=4)
        T(d, xc - 12, 528, f"Capacity at plan  {n0(TD['capacity'])}", RC(24, 800), INK, b, "rs", base=PANEL, slide=0)
        d.rectangle((xc, 590, xd, 690), outline=mix(RED, b, PANEL), width=4)
        T(d, xd + 10, 528, f"Gap {n0(TD['gap'])}", RC(26, 800), RED, b, "ls" if xd + 200 < R else "rs", base=PANEL, slide=0)
    T(d, L + 40, 520, f"Total {n0(TD['demand'])}", RC(26, 800), INK, ap(t, 3.2), base=PANEL, slide=0)

def s_carrierplan(d, t, M, dur):
    CP = M["carrier_plan"]
    a = ap(t, 0.3); panel(d, (L, TOP + 10, 1260, 840), a, title="PROJECTED PACKAGES TODAY VS. PEAK ALLOCATION CAP")
    vmax = 36000; x0, bw = L + 200, 900
    px = lambda v: x0 + bw * v / vmax
    for i, r in enumerate(CP["rows"]):
        y = 260 + i * 170; b = ap(t, 0.8 + i * 0.4); g = ap(t, 1.0 + i * 0.4, 1.3)
        T(d, L + 32, y + 22, r["carrier"], F(SEMI, 40), INK, b, base=PANEL)
        if g > 0:
            xe = x0 + (px(r["projected"]) - x0) * g
            cap = r["cap"]
            if cap and r["projected"] > cap:
                d.rectangle((x0, y, min(xe, px(cap)), y + 80), fill=BLUE)
                if xe > px(cap): d.rectangle((px(cap), y, xe, y + 80), fill=RED)
            else:
                d.rectangle((x0, y, xe, y + 80), fill=BLUE)
        if r["cap"] and b > 0:
            xc = px(r["cap"])
            d.line((xc, y - 22, xc, y + 102), fill=mix(INK, b, PANEL), width=4)
            T(d, xc, y + 112, f"Cap {n0(r['cap'])}", RC(22, 700), INK, b, "mt", base=PANEL, slide=0)
        T(d, max(px(r["projected"]), px(r["cap"]) if r["cap"] else 0) + 18, y + 22, n0(r["projected"]), F(DISP, 38), INK, ap(t, 1.8 + i * 0.4), base=PANEL, slide=0)
        if not r["cap"]: T(d, x0, y + 100, "No peak cap", RC(22, 700), MUTED, b, base=PANEL, slide=0)
    T(d, L + 32, 790, f"Projection = planned capacity × yesterday's carrier mix, plus {n0(CP['rolled'])} rolled UPS packages.", F(REG, 22), MUTED, ap(t, 2.6), base=PANEL, slide=0)
    a = ap(t, 3.0); RD = (20, 34, 40)
    panel(d, (1300, TOP + 10, R, 840), a, fill=RD, title="RE-ROUTE OPTION")
    ups = CP["rows"][0]; fx = CP["rows"][1]
    T(d, 1332, 200, f"{n0(CP['over_cap'])}", F(DISP, 110), RED, a, base=RD)
    T(d, 1332, 330, "UPS packages over cap", F(SEMI, 30), INK, a, base=RD)
    b = ap(t, 4.0)
    if b > 0: d.line((1332, 400, 1808, 400), fill=mix(LINE, b, RD), width=2)
    T(d, 1332, 430, f"FedEx headroom  {n0(fx['cap'] - fx['projected'])}", F(SEMI, 30), TEAL, b, base=RD)
    T(d, 1332, 520, f"+${n0(CP['reroute_cost'])}", F(DISP, 90), INK, ap(t, 4.6), base=RD)
    T(d, 1332, 630, "to move the overflow to FedEx", F(REG, 26), MUTED, ap(t, 4.8), base=RD)
    T(d, 1332, 666, f"and USPS: about ${CP['reroute_per_pkg']:.2f} a package", F(REG, 26), MUTED, ap(t, 4.8), base=RD)
    T(d, 1332, 702, "at yesterday's rates", F(REG, 26), MUTED, ap(t, 4.8), base=RD)

def s_dock(d, t, M, dur):
    DK = M["dock"]; RD = (20, 34, 40)
    a = ap(t, 0.3); panel(d, (L, TOP + 10, 800, 840), a, fill=RD, title="PRIORITY INBOUND")
    T(d, L + 32, 200, DK["priority_po"], F(DISP, 100), TEAL, a, base=RD)
    T(d, L + 32, 320, DK["priority_vendor"], F(SEMI, 32), INK, a, base=RD)
    rows = [("Arrives", hm(DK["priority_time"])), ("Door", str(DK["priority_door"])), ("Units", n0(DK["priority_units"])), ("Releases", f"{n0(DK['priority_backorders'])} backorders")]
    for i, (k, v) in enumerate(rows):
        y = 420 + i * 92; b = ap(t, 0.9 + i * 0.3)
        if b > 0: d.line((L + 32, y - 16, 768, y - 16), fill=mix(LINE, b, RD), width=1)
        T(d, L + 32, y + 8, k, F(REG, 28), MUTED, b, base=RD)
        T(d, 768, y + 4, v, F(SEMI, 34), INK, b, "ra", base=RD)
    T(d, L + 32, 790, f"{DK['asn_count']} inbound POs today  ·  {n0(DK['asn_units'])} units", F(REG, 24), MUTED, ap(t, 2.4), base=RD, slide=0)
    a = ap(t, 2.0); panel(d, (840, TOP + 10, R, 840), a, title=f"OUTBOUND APPOINTMENTS  ·  {DK['loads']} LOADS")
    appts = M.get("appts_today") or []
    for i, ap_ in enumerate(appts):
        y = 196 + i * 52; b = ap(t, 2.3 + i * 0.12)
        un = not ap_["confirmed"]
        if b > 0 and un: d.rectangle((864, y - 6 + (1 - b) * 10, 1816, y + 40 + (1 - b) * 10), fill=mix((44, 30, 20), b, PANEL))
        T(d, 884, y + 2, hm(ap_["time"]), F(SEMI, 24), INK, b, base=PANEL, slide=10)
        T(d, 1030, y + 2, ap_["mode"], RC(24, 700), MUTED, b, base=PANEL, slide=10)
        T(d, 1110, y + 2, ap_["carrier"], F(REG, 24), INK, b, base=PANEL, slide=10)
        T(d, 1420, y + 2, ap_["dest"], F(REG, 24), MUTED, b, base=PANEL, slide=10)
        T(d, 1800, y + 2, "Unconfirmed" if un else "Confirmed", RC(24, 800), GOLD if un else GREEN, b, "ra", base=PANEL, slide=10)

def s_timeline(d, t, M, dur):
    a = ap(t, 0.2); panel(d, (L, TOP + 10, R, 840), a, title="THURSDAY, DECEMBER 3  ·  6 AM TO 10 PM")
    x0, x1, ay = 150, 1770, 500
    px = lambda h: x0 + (x1 - x0) * (h - 6) / 16
    g = ap(t, 0.5, 1.2)
    if g > 0:
        d.line((x0, ay, x0 + (x1 - x0) * g, ay), fill=LINE, width=4)
        for h in range(6, 23, 2):
            if px(h) <= x0 + (x1 - x0) * g:
                d.line((px(h), ay - 8, px(h), ay + 8), fill=LINE, width=2)
                d.text((px(h), ay + 20), hm(f"{h}:00"), font=RC(22, 600), fill=MUTED, anchor="mt")
    # waves as blocks on the axis
    for i, wv in enumerate(M["waves"]):
        b = ap(t, 1.2 + i * 0.15)
        if b > 0:
            h = int(wv["time"][:2]); d.rounded_rectangle((px(h) - 2, ay - 22, px(h) + 46, ay - 4), 4, fill=mix((40, 60, 96), b, PANEL))
            d.text((px(h) + 22, ay - 13), wv["wave"], font=RC(18, 800), fill=mix(INK, b, (40, 60, 96)), anchor="mm")
    kc = {"inbound": TEAL, "risk": RED, "ops": BLUE}
    tiers = [(-1, "l"), (1, "l"), (-1, "l"), (1, "l"), (-1, "r")]
    for i, ev in enumerate(M["timeline"]):
        b = ap(t, 1.8 + i * 0.7, 0.5)
        if b <= 0: continue
        h, m = map(int, ev["time"].split(":")); x = px(h + m / 60); col = kc[ev["kind"]]
        side, an = tiers[i]
        top = 230 if side < 0 else 600
        if side < 0: d.line((x, top + 128, x, ay - 24), fill=mix(col, b, PANEL), width=3)
        else: d.line((x, ay + 52, x, top + 8), fill=mix(col, b, PANEL), width=3)
        d.ellipse((x - 11, ay - 11, x + 11, ay + 11), fill=mix(col, b, PANEL), outline=PANEL, width=4)
        tx = x + 14 if an == "l" else x - 14; anc = "la" if an == "l" else "ra"
        T(d, tx, top + 10, hm(ev["time"]), RC(26, 800), col, b, anc, base=PANEL, slide=8)
        T(d, tx, top + 44, ev["label"], F(SEMI, 30), INK, b, anc, base=PANEL, slide=8)
        T(d, tx, top + 88, ev["sub"], F(REG, 23), MUTED, b, anc, base=PANEL, slide=8)

def decision_rows(d, t, items, accent, base_y=TOP + 10, rh=172, gap=20, money=None):
    for i, it in enumerate(items):
        y = base_y + i * (rh + gap); a = ap(t, 0.8 + i * 0.9)
        panel(d, (L, y, R, y + rh), a)
        if a <= 0: continue
        o = (1 - a) * 18; cy = y + rh / 2 + o
        d.rectangle((L, y + o, L + 8, y + rh + o), fill=mix(accent, a, PANEL))
        d.ellipse((L + 40, cy - 34, L + 108, cy + 34), fill=mix(accent, a, PANEL))
        d.text((L + 74, cy), str(i + 1), font=F(DISP, 38), fill=mix(BG, a, accent), anchor="mm")
        tf = fit(it["title"], SEMI, 38, R - L - 520)
        T(d, L + 140, y + rh / 2 - 46, it["title"], tf, INK, a, base=PANEL)
        T(d, L + 140, y + rh / 2 + 10, it["why"], fit(it["why"], REG, 28, R - L - 520), MUTED, a, base=PANEL)
        pill(d, R - 36, y + rh / 2, "Owner: " + it["owner"], STEEL, ap(t, 1.1 + i * 0.9), right=True, size=24)

def s_tactical(d, t, M, dur):
    decision_rows(d, t, M["decisions"]["tactical"], GOLD, rh=168, gap=22)

def s_strategic(d, t, M, dur):
    decision_rows(d, t, M["decisions"]["strategic"], TEAL, base_y=TOP + 40, rh=200, gap=36)

def s_close(d, t, M, dur):
    g = ap(t, 0.3, 0.9)
    for k, (yy, col) in enumerate([(560, BLUE), (582, TEAL), (604, (60, 70, 90))]):
        w = W * ap(t, 0.3 + k * 0.12, 0.9); d.rectangle((W - w, yy, W, yy + 12), fill=col)
    a = ap(t, 0.6, 0.7)
    if a > 0:
        d.rectangle((560, 360, 690, 490), fill=mix(BLUE, a)); d.text((625, 427), "WR", font=F(DISP, 64), fill=mix(INK, a, BLUE), anchor="mm")
    T(d, 720, 360, "WAREHOUSE RECAP", RC(96, 800), INK, ap(t, 0.8, 0.7))
    T(d, 724, 466, "MORNING OPERATIONS BRIEFING", RC(36, 600), MUTED, ap(t, 1.0, 0.7))
    T(d, 960, 700, "Next briefing  ·  Friday, December 4  ·  5:30 AM ET", F(MED, 36), INK, ap(t, 1.6, 0.8), "mt")
    T(d, 960, 1010, "Demo with seeded data for a fictional brand", F(REG, 22), DIM, ap(t, 2.0, 0.8), "mt", slide=0)

def headlines(M):
    S, LB, SO, C, CO, LK, I, Q, TD, CP, DK = (M["scorecard"], M["labor"], M["stockouts"], M["carriers"], M["cost"], M["leakage"], M["invoice"],
                                               M["quality"], M["today"], M["carrier_plan"], M["dock"])
    fx = CP["rows"][1]; peak_share = round(100 * dict(CO["parts"])["Peak surcharges"] / CO["delta"])
    return {
        "open": "Capacity gap, a UPS cap breach and rising parcel cost lead the day",
        "scorecard": f"Shipped {n0(S['shipped'])}; backlog grew {n0(S['backlog_change'])} to {n0(S['open_end'])}",
        "labor": f"Zone C ran {round(100 * (1 - LB['worst_zone']['uph'] / LB['std_uph']))}% below standard; {LB['direct_over_hrs']} extra labor hours",
        "rootcause": f"Replenishment ran {SO['replen_short']} hours short; Zone C stockouts spiked 1–5 PM",
        "carriers": f"UPS missed its {hm(C['missed_time'])} pull; {n0(C['rolled'])} packages have no carrier scan",
        "cost": f"Cost per package ${CO['cpp']:.2f}, up {CO['delta_pct']}%; peak surcharges drive {peak_share}% of the rise",
        "money": f"${n0(LK['dollars'])} in rate-shop leakage; ${n0(I['recoverable'])} disputable on last week's UPS invoice",
        "quality": f"Mis-ships {Q['mis_ship_pct']}%, under ceiling; dock-to-stock {Q['dock_to_stock']:.0f} hrs vs {Q['dock_to_stock_target']:.0f} target",
        "inbuilding": f"{n0(TD['in_building'])} orders already in; demand runs {n0(TD['gap'])} over planned capacity",
        "carrierplan": f"UPS projected {n0(CP['over_cap'])} over its peak cap; FedEx has {n0(fx['cap'] - fx['projected'])} of room",
        "dock": f"Priority {DK['priority_po']} at {hm(DK['priority_time'])}; {len(DK['unconfirmed'])} LTL loads unconfirmed",
        "timeline": "Today's critical moments",
        "tactical": f"{['No', 'One', 'Two', 'Three', 'Four', 'Five'][len(M['decisions']['tactical'])]} calls to make before 9 AM",
        "strategic": f"This week: {['no', 'one', 'two', 'three', 'four', 'five'][len(M['decisions']['strategic'])]} structural fixes for leadership",
    }

# key, fn, section, animation length (s)
SCENES = [("intro", s_intro, "none", 3.4), ("open", s_open, "brief", 4.6), ("scorecard", s_scorecard, "back", 6.0), ("labor", s_labor, "back", 5.0),
          ("rootcause", s_rootcause, "back", 5.0), ("carriers", s_carriers, "back", 5.0), ("cost", s_cost, "back", 5.6), ("money", s_money, "back", 5.4),
          ("quality", s_quality, "back", 4.8), ("inbuilding", s_inbuilding, "today", 5.6), ("carrierplan", s_carrierplan, "today", 5.4),
          ("dock", s_dock, "today", 4.6), ("timeline", s_timeline, "today", 5.6), ("tactical", s_tactical, "dec", 4.6), ("strategic", s_strategic, "dec", 3.8),
          ("close", s_close, "none", 2.8)]
LEAD, TAIL = 0.6, 2.5

def durations(timings):
    out = []
    for key, *_ in SCENES:
        if key == "intro": out.append(6.5)
        elif key == "close": out.append(max(9.0, LEAD + timings.get(key, 4) + 4.5))
        else: out.append(round(LEAD + timings.get(key, 10) + TAIL, 2))
    return out

class Show:
    def __init__(self, M, timings):
        self.M = M; self.dur = durations(timings); self.heads = headlines(M); self.ticker = build_ticker(M)
        self.start = [sum(self.dur[:i]) for i in range(len(self.dur))]
    def frame(self, i, t, cache):
        key, fn, sec, anim = SCENES[i]; dur = self.dur[i]; gt = self.start[i] + t
        fade_out = 1 - clamp((t - (dur - 0.35)) / 0.35)
        if key in ("intro", "close"):
            img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img); fn(d, t, self.M, dur)
            if key == "intro" and fade_out < 1: img = Image.blend(Image.new("RGB", (W, H), BG), img, fade_out)
            if key == "close": img = Image.blend(Image.new("RGB", (W, H), BG), img, 1 - clamp((t - (dur - 1.0)) / 1.0))
            return img
        ca = ap(t, 0, 0.5) if i == 1 else 1.0
        if t >= anim and fade_out >= 1 and cache.get("i") == i:
            img = cache["img"].copy()
        else:
            img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
            fn(d, t, self.M, dur)
            if fade_out < 1: img = Image.blend(Image.new("RGB", (W, H), BG), img, fade_out)
            chrome(ImageDraw.Draw(img), img, gt, sec, self.heads.get(key), t, self.M, self.ticker, ca)
            if t >= anim and fade_out >= 1: cache.update(i=i, img=img.copy())
        off = int(gt * 110) % self.ticker[1]          # ticker crawls live every frame
        if ca >= 1: img.paste(self.ticker[0].crop((off, 0, off + W - 300, 62)), (300, 966))
        return img

def encode(show, i, outdir):
    n = int(round(show.dur[i] * FPS)); tmp, fin = f"{outdir}/s{i:02d}.tmp.mp4", f"{outdir}/s{i:02d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    cache = {}
    for k in range(n): p.stdin.write(show.frame(i, k / FPS, cache).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, fin)
    else: sys.exit(f"scene {i} failed")

if __name__ == "__main__":
    mode, M = sys.argv[1], json.load(open(sys.argv[2]))
    if mode == "still":
        timings = json.load(open(sys.argv[6])) if len(sys.argv) > 6 else {}
        show = Show(M, timings); keys = [s[0] for s in SCENES]
        i = keys.index(sys.argv[3]); show.frame(i, float(sys.argv[4]), {}).save(sys.argv[5])
    elif mode == "render":
        show = Show(M, json.load(open(sys.argv[4])))
        for i in map(int, sys.argv[5:]): encode(show, i, sys.argv[3])
    elif mode == "plan":
        show = Show(M, json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {})
        for (k, *_), s, dd in zip(SCENES, show.start, show.dur): print(f"{k:12s} start {s:6.1f}  dur {dd:5.1f}")
        print("total", round(sum(show.dur), 1))
