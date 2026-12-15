"""OpsCast Intelligence broadcast: Chesapeake Specialty Foods morning production briefing.
Reuses the Warehouse Recap drawing helpers (prototype/show.py) without changing them. Every figure comes from metrics.json.
  python3 show.py still metrics.json <scene> <seconds> out.png [timings.json]
  python3 show.py render metrics.json outdir timings.json <indexes...>
  python3 show.py plan metrics.json timings.json
"""
import sys, os, json, subprocess, datetime as dt
import importlib.util
_spec = importlib.util.spec_from_file_location("wr_show", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "prototype", "show.py"))
_wr = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_wr)
for _n in ("W H FPS F RC REG MED SEMI BOLD DISP BG BAR PANEL LINE INK MUTED DIM BLUE TEAL GOLD RED GREEN STEEL PAPER PAPER_INK L R TOP "
           "clamp ease ap mix tw n0 T panel pill fit kpi").split():
    globals()[_n] = getattr(_wr, _n)
from PIL import Image, ImageDraw

CORAL = (238, 110, 86)
SECTIONS = {"head": ("HEADLINES", BLUE), "yday": ("YESTERDAY", BLUE), "root": ("ROOT CAUSE", CORAL), "fin": ("FINANCIAL", GREEN),
            "today": ("TODAY", TEAL), "dec": ("DECISIONS", GOLD), "out": ("OUTLOOK", BLUE), "none": ("", BLUE)}
RD = (38, 24, 26); TL = (18, 36, 40)
def money(x): return f"${n0(x)}"
def md(iso): d = dt.date.fromisoformat(iso); return f"{d.strftime('%b')} {d.day}"

def build_ticker(M):
    S, F_, T_, O, MT, L4 = M["scorecard"], M["finance"], M["today"], M["orders"], M["materials"], M["l4"]
    l2 = next(x for x in M["lines"] if x["line"] == 2)
    items = [("ATTAINMENT", f"{S['attain']}%", f"-{n0(S['shortfall'])} units", RED), ("PLANT OEE", f"{S['oee']}%", f"target {S['oee_target']}%", RED),
             ("LINE 2 OEE", f"{round(100 * l2['oee'])}%", f"target {round(100 * l2['target_oee'])}%", RED), ("LABOR VARIANCE", money(F_["var"]), "vs plan", RED),
             ("OVERTIME", f"{n0(S['ot_hours'])} hrs", f"plan {n0(S['ot_plan'])}", RED), ("SCRAP", f"{S['scrap_rate']}%", f"target {S['scrap_target']}%", RED),
             ("FIRST-PASS YIELD", f"{S['fpy']}%", f"target {S['fpy_target']}%", GOLD), ("ON-TIME ORDERS", f"{n0(S['on_time'])}%", f"target {n0(S['on_time_target'])}%", GOLD),
             ("TODAY'S GAP", f"{n0(T_['gap'])} units", "vs capacity", RED), ("ON QUALITY HOLD", n0(L4["held_units"]), "Line 4", GOLD),
             ("REVENUE AT RISK", money(O["exposure"]), "none lost", GOLD), ("ALMONDS TOMORROW", f"-{n0(MT['shortfall'])} lb", "PO delayed", RED)]
    f1, f2, f3 = RC(26, 600), RC(26, 800), RC(24, 700)
    segs, x = [], 0
    for lab, val, chg, col in items:
        segs.append((x, lab, val, chg, col)); x += tw(lab, f1) + 14 + tw(val, f2) + tw(chg, f3) + 40 + 70
    width = int(x)
    img = Image.new("RGB", (width * 2 + W, 62), (16, 19, 25)); d = ImageDraw.Draw(img)
    for rep in range(3):
        for x0, lab, val, chg, col in segs:
            x = x0 + rep * width
            if x > img.width: break
            d.text((x, 31), lab, font=f1, fill=MUTED, anchor="lm"); x += tw(lab, f1) + 14
            d.text((x, 31), val, font=f2, fill=INK, anchor="lm"); x += tw(val, f2) + 16
            d.rectangle((x, 26, x + 9, 35), fill=col); x += 18
            d.text((x, 31), chg, font=f3, fill=col, anchor="lm")
            if x0: d.text((x0 + rep * width - 36, 31), "|", font=f1, fill=LINE, anchor="lm")
    return img, width

def chrome(d, img, sec, headline, st, M, ticker, gt, a=1.0):
    if a <= 0: return
    d.rectangle((0, 0, W, 84), fill=mix(BAR, a))
    d.rectangle((0, 0, 96, 84), fill=mix(BLUE, a))
    d.text((48, 43), "OC", font=F(DISP, 40), fill=mix(INK, a, BLUE), anchor="mm")
    d.text((120, 43), "OPSCAST INTELLIGENCE", font=RC(36, 800), fill=mix(INK, a, BAR), anchor="lm")
    d.text((120 + tw("OPSCAST INTELLIGENCE", RC(36, 800)) + 22, 44), "Morning production briefing", font=F(MED, 22), fill=mix(MUTED, a, BAR), anchor="lm")
    d.text((R + 40, 32), "TUESDAY, DECEMBER 15, 2026", font=RC(24, 700), fill=mix(INK, a, BAR), anchor="rm")
    d.text((R + 40, 60), "CHESAPEAKE SPECIALTY FOODS  ·  PLANT 1  ·  DEMO DATA", font=RC(20, 600), fill=mix(MUTED, a, BAR), anchor="rm")
    d.rectangle((0, 84, W, 87), fill=mix(BLUE, a))
    name, col = SECTIONS[sec]
    if headline:
        wipe = ap(st, 0.05, 0.5) * a
        if wipe > 0:
            d.rectangle((0, 892, 300, 966), fill=mix(col, a))
            d.text((150, 929), name, font=RC(30, 800), fill=mix(PAPER_INK if col == GOLD else INK, a, col), anchor="mm")
            d.rectangle((300, 892, 300 + (W - 300) * wipe, 966), fill=mix(PAPER, a))
            if wipe > 0.6: d.text((336, 929), headline, font=fit(headline, BOLD, 38, W - 380), fill=mix(PAPER_INK, ap(st, 0.3, 0.4) * a, PAPER), anchor="lm")
    d.rectangle((0, 966, W, 1028), fill=mix((16, 19, 25), a))
    d.rectangle((0, 966, 300, 1028), fill=mix((30, 36, 46), a))
    d.text((150, 997), "PLANT PULSE", font=RC(28, 800), fill=mix(INK, a, (30, 36, 46)), anchor="mm")
    d.rectangle((0, 1028, W, H), fill=mix(BAR, a))
    d.text((40, 1054), "Fictional company. Every figure is computed from seven seeded demo systems: ERP, MES, labor, quality, inventory, finance and maintenance.",
           font=F(REG, 20), fill=mix(DIM, a, BAR), anchor="lm")

def wrap2(s, f, maxw):
    out = []
    for word in s.split():
        if out and tw(out[-1] + " " + word, f) <= maxw: out[-1] += " " + word
        else: out.append(word)
    return out[:3]

def bars_h(d, x0, y, w, h, frac, col, g, base=PANEL):
    if g > 0: d.rounded_rectangle((x0, y, x0 + max(8, w * frac * g), y + h), 5, fill=col)

def waterfall(d, t, box, steps, fmt, t0=0.6, step=0.45, lo=None, hi=None):
    x0, y0, x1, y1 = box
    vals = []; run = 0
    for lab, v, kind in steps:
        if kind == "total": vals += [v]; run = v
        else: run += v; vals += [run]
    lo = lo if lo is not None else min(vals) * 0.9; hi = hi if hi is not None else max(vals) * 1.04
    py = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)
    bw = (x1 - x0) / len(steps); run = 0
    for i, (lab, v, kind) in enumerate(steps):
        g = ap(t, t0 + i * step, 0.6); x = x0 + i * bw
        if kind == "total": top, bot, col = py(v), y1, (STEEL if i == 0 else BLUE); run = v; shown = fmt(v)
        else:
            a_, b_ = py(run), py(run + v); top, bot = min(a_, b_), max(a_, b_); col = RED if v < 0 else GOLD; run += v
            shown = ("+" if v > 0 else "−") + fmt(abs(v))
        if g > 0:
            if kind == "total": d.rectangle((x + 18, bot - (bot - top) * g, x + bw - 18, bot), fill=col)
            else: d.rectangle((x + 18, top, x + bw - 18, top + (bot - top) * g), fill=col)
            if g > 0.9:
                d.text((x + bw / 2, top - 14), shown, font=F(DISP, 30), fill=INK, anchor="ms")
                if i < len(steps) - 1:
                    ny = py(run)
                    for xx in range(int(x + bw - 18), int(x + bw + 18), 10): d.line((xx, ny, xx + 5, ny), fill=MUTED, width=2)
        words = lab.split(" "); half = (len(words) + 1) // 2
        T(d, x + bw / 2, y1 + 16, " ".join(words[:half]), RC(22, 700), MUTED, ap(t, t0 + i * step), "mt", slide=0)
        if len(words) > 1: T(d, x + bw / 2, y1 + 42, " ".join(words[half:]), RC(22, 700), MUTED, ap(t, t0 + i * step), "mt", slide=0)

# ------------------------------------------------------------------ scenes
def logo(d, t, y, a0=0.6):
    a = ap(t, a0, 0.7)
    if a > 0:
        d.rectangle((520, y, 650, y + 130), fill=mix(BLUE, a)); d.text((585, y + 67), "OC", font=F(DISP, 64), fill=mix(INK, a, BLUE), anchor="mm")
    T(d, 680, y, "OPSCAST INTELLIGENCE", RC(92, 800), INK, ap(t, a0 + 0.2, 0.7))
    T(d, 684, y + 104, "MORNING PRODUCTION BRIEFING", RC(34, 600), MUTED, ap(t, a0 + 0.4, 0.7))

def s_intro(d, t, M, dur):
    for k, (yy, col) in enumerate([(540, BLUE), (562, TEAL), (584, (60, 70, 90))]):
        d.rectangle((0, yy, W * ap(t, 0.1 + k * 0.12, 0.9), yy + 12), fill=col)
    logo(d, t, 340, 0.8)
    T(d, 960, 660, "Chesapeake Specialty Foods  ·  Plant 1  ·  Tuesday, December 15, 2026", F(MED, 36), INK, ap(t, 2.0, 0.8), "mt")
    T(d, 960, 1010, "Demo with fictional company and seeded data", F(REG, 22), DIM, ap(t, 2.4, 0.8), "mt", slide=0)

def s_headlines(d, t, M, dur):
    S, F_, T_, MT = M["scorecard"], M["finance"], M["today"], M["materials"]
    T(d, L, TOP + 8, "WHAT LEADERSHIP NEEDS TO KNOW THIS MORNING", RC(30, 700), MUTED, ap(t, 0.2))
    cards = [("ATTAINMENT", f"{S['attain']:.1f}%", f"{n0(S['shortfall'])} units short of plan", RED),
             ("LARGEST FAILURE", f"{M['headlines']['worst_share']}%", "of the shortfall from Line 2 packaging", CORAL),
             ("OVER PLAN", money(F_["documented"]), "labor and excess scrap, documented", GOLD),
             ("TODAY'S RISK", n0(T_["gap"]), f"units over capacity; almonds {n0(MT['shortfall'])} lb short tomorrow", RED)]
    gap = 30; w = (R - L - 3 * gap) / 4
    for i, (k, v, lab, col) in enumerate(cards):
        x = L + i * (w + gap); a = ap(t, 0.7 + i * 1.3)
        panel(d, (x, 186, x + w, 700), a)
        if a <= 0: continue
        o = (1 - a) * 18
        d.rectangle((x, 186 + o, x + w, 194 + o), fill=mix(col, a))
        T(d, x + 32, 226, k, RC(28, 800), col, a, base=PANEL)
        T(d, x + 32, 300, v, fit(v, DISP, 110, w - 64), INK, a, base=PANEL)
        lines_ = []
        for word in lab.split():
            if lines_ and tw(lines_[-1] + " " + word, F(SEMI, 30)) < w - 64: lines_[-1] += " " + word
            else: lines_.append(word)
        for j, ln in enumerate(lines_): T(d, x + 32, 470 + j * 42, ln, F(SEMI, 30), INK, a, base=PANEL)
    a = ap(t, 6.5)
    panel(d, (L, 730, R, 850), a, fill=(44, 36, 20))
    T(d, L + 36, 770, f"{len(M['decisions'])} decisions need an owner before first shift", F(BOLD, 38), GOLD, a, base=(44, 36, 20))

def s_scorecard(d, t, M, dur):
    S = M["scorecard"]
    tiles = [("GOOD UNITS", n0(S["good"]), f"Plan {n0(S['planned'])}  ·  {S['attain']}%", RED),
             ("PLANT OEE", f"{S['oee']}%", f"Target {S['oee_target']}%  ·  from A × P × Q", RED),
             ("DIRECT LABOR HOURS", n0(S["labor_hours"]), f"Plan {n0(S['labor_plan'])}  ·  +{n0(S['labor_hours'] - S['labor_plan'])}", RED),
             ("OVERTIME HOURS", n0(S["ot_hours"]), f"Plan {n0(S['ot_plan'])}  ·  +{n0(S['ot_hours'] - S['ot_plan'])}", RED),
             ("UNPLANNED DOWNTIME", f"{S['unplanned']} min", f"Target {n0(S['unplanned_target'])} min", RED),
             ("SCRAP RATE", f"{S['scrap_rate']}%", f"Target {S['scrap_target']}%  ·  {n0(S['scrap_units'])} units", RED),
             ("FIRST-PASS YIELD", f"{S['fpy']}%", f"Target {S['fpy_target']}%", GOLD),
             ("ON-TIME ORDERS", f"{n0(S['on_time'])}%", f"Target {n0(S['on_time_target'])}%  ·  {S['orders_late']} of {S['orders_due']} late", GOLD)]
    gap = 28; w = (R - L - 3 * gap) / 4
    for i, (lab, v, sub, col) in enumerate(tiles):
        x = L + (i % 4) * (w + gap); y = TOP + 10 + (i // 4) * 380
        kpi(d, (x, y, x + w, y + 350), t, 0.5 + i * 0.35, lab, v, sub, col)

def s_lines(d, t, M, dur):
    a = ap(t, 0.2); panel(d, (L, TOP + 10, R, 850), a, title="PRODUCTION BY LINE  ·  GOOD UNITS VS. PLAN  ·  OEE = AVAILABILITY × PERFORMANCE × QUALITY")
    cx = dict(name=L + 32, bar=420, var=1290, oee=1340, apq=1520)
    for k, (key, hdr) in enumerate([("bar", "Planned vs. actual good units"), ("var", "Variance"), ("oee", "OEE"), ("apq", "Avail.     Perf.     Quality")]):
        T(d, cx[key] + (20 if key == "oee" else 0), 200, hdr, RC(22, 700), MUTED, a, "ra" if key == "var" else "la", base=PANEL, slide=0)
    vmax = 34000
    for i, x in enumerate(M["lines"]):
        y = 250 + i * 150; b = ap(t, 0.6 + i * 0.5); g = ap(t, 0.8 + i * 0.5, 1.1)
        if b > 0: d.line((L + 32, y - 22, R - 32, y - 22), fill=mix(LINE, b, PANEL), width=1)
        T(d, cx["name"], y, f"Line {x['line']}", F(SEMI, 34), INK, b, base=PANEL)
        T(d, cx["name"], y + 44, x["name"], F(REG, 24), MUTED, b, base=PANEL)
        if b > 0:
            d.rounded_rectangle((420, y + 4, 420 + 600 * x["planned"] / vmax, y + 34), 5, fill=mix(LINE, b, PANEL))
            col = GREEN if x["var"] >= 0 else (RED if x["line"] == 2 else GOLD)
            bars_h(d, 420, y + 46, 600, 34, x["good"] / vmax, col, g)
        T(d, 420 + 600 * x["planned"] / vmax + 12, y + 4, f"Plan {n0(x['planned'])}", RC(22, 700), MUTED, b, base=PANEL, slide=0)
        T(d, 420 + 600 * x["good"] / vmax * g + 12, y + 50, n0(x["good"] * g), RC(24, 800), INK, ap(t, 1.0 + i * 0.5), base=PANEL, slide=0)
        vcol = GREEN if x["var"] >= 0 else RED
        T(d, cx["var"], y + 18, f"{x['var']:+,}", F(DISP, 36), vcol, ap(t, 1.4 + i * 0.5), "ra", base=PANEL)
        oc = GREEN if x["oee"] >= x["target_oee"] else RED
        T(d, cx["oee"] + 20, y + 6, f"{round(100 * x['oee'])}%", F(DISP, 40), oc, ap(t, 1.5 + i * 0.5), base=PANEL)
        T(d, cx["oee"] + 20, y + 56, f"target {round(100 * x['target_oee'])}%", RC(20, 600), MUTED, ap(t, 1.5 + i * 0.5), base=PANEL, slide=0)
        for j, v in enumerate((x["A"], x["P"], x["Q"])):
            T(d, cx["apq"] + j * 112, y + 18, f"{round(100 * v)}%", F(SEMI, 28), INK, ap(t, 1.7 + i * 0.5), base=PANEL)
    T(d, L + 32, 860 - 36, f"Plant OEE {M['scorecard']['oee']}% = total good units ÷ total ideal output at rated speed", F(REG, 22), MUTED, ap(t, 3.4), base=PANEL, slide=0)

def s_l2(d, t, M, dur):
    L2 = M["l2"]
    a = ap(t, 0.2); panel(d, (L, TOP + 10, 1120, 850), a, title="LINE 2 SNACK MIX  ·  FROM PLAN TO ACTUAL, GOOD UNITS")
    steps = [("Plan", L2["planned"], "total")] + [(k, v, "delta") for k, v in L2["bridge"]] + [("Actual", L2["good"], "total")]
    if a > 0: waterfall(d, t, (L + 30, 250, 1090, 740), steps, lambda v: n0(v), lo=22000, hi=33500)
    T(d, L + 32, 818, "Losses valued at plan rate and yield; sums exactly to the 6,400-unit gap", F(REG, 20), MUTED, ap(t, 3.4), base=PANEL, slide=0)
    a = ap(t, 2.8); panel(d, (1150, TOP + 10, R, 470), a, title="CONFIRMED  ·  MES + MAINTENANCE")
    pill(d, 1182, 196, "Confirmed", GREEN, a, size=22)
    T(d, 1182, 236, f"{L2['stoppages']} bagger stoppages, {L2['stoppage_min']} min", F(SEMI, 30), INK, a, base=PANEL)
    T(d, 1182, 278, f"Film tracking and seal-jaw faults; {L2['stoppage_s2']} on shift 2", F(REG, 24), MUTED, a, base=PANEL)
    T(d, 1182, 312, f"Maintenance work order {L2['mwo']} still open", F(REG, 24), MUTED, a, base=PANEL)
    T(d, 1182, 362, f"Changeovers {L2['co_actual']} min vs {L2['co_plan']} planned", F(SEMI, 30), INK, ap(t, 3.2), base=PANEL)
    T(d, 1182, 404, "Allergen-in changeover by a temp crew ran 46 min", F(REG, 24), MUTED, ap(t, 3.2), base=PANEL)
    b = ap(t, 4.2); panel(d, (1150, 500, R, 850), b, fill=(40, 34, 22), title="SUSPECTED  ·  LABOR SYSTEM")
    pill(d, 1182, 584, "Likely, not proven", GOLD, b, base=(40, 34, 22), size=22)
    T(d, 1182, 624, f"Shift 2: {L2['q_s2_present']} of {L2['q_s2_required']} certified operators", F(SEMI, 30), INK, b, base=(40, 34, 22))
    T(d, 1182, 666, f"{L2['abs_s2']} absences, {n0(L2['temp_s2'])} temp hours", F(REG, 24), MUTED, b, base=(40, 34, 22))
    T(d, 1182, 712, f"Run rate {L2['p2']}% of standard vs {L2['p1']}% on shift 1", F(SEMI, 30), INK, ap(t, 4.6), base=(40, 34, 22))
    T(d, 1182, 754, "Correlation in one day; confirm with operator", F(REG, 24), MUTED, ap(t, 4.6), base=(40, 34, 22))
    T(d, 1182, 786, "and maintenance interviews", F(REG, 24), MUTED, ap(t, 4.6), base=(40, 34, 22))

def s_recurring(d, t, M, dur):
    RC_ = M["recurring"]
    a = ap(t, 0.2); panel(d, (L, TOP + 10, 1300, 850), a, title="LINE 2 BAGGER  ·  FILM-TRACKING AND SEAL-JAW FAILURES, LAST 90 DAYS")
    d0, d1 = dt.date(2026, 9, 16), dt.date(2026, 12, 14); x0, x1, ay = L + 60, 1250, 560
    px = lambda iso: x0 + (x1 - x0) * (dt.date.fromisoformat(iso) - d0).days / (d1 - d0).days
    g = ap(t, 0.5, 1.2)
    if g > 0:
        d.line((x0, ay, x0 + (x1 - x0) * g, ay), fill=LINE, width=4)
        for m in ("2026-10-01", "2026-11-01", "2026-12-01"):
            if px(m) < x0 + (x1 - x0) * g:
                d.line((px(m), ay - 8, px(m), ay + 8), fill=LINE, width=2)
                d.text((px(m), ay + 22), md(m).split()[0], font=RC(22, 700), fill=MUTED, anchor="mt")
    for i, (day, mins) in enumerate(RC_["days"]):
        b = ap(t, 1.0 + i * 0.18, 0.4)
        if b <= 0: continue
        x = px(day); h = 30 + mins * 1.7
        d.rectangle((x - 7, ay - h * b, x + 7, ay - 6), fill=RED if day == M["yday"] else CORAL)
        if day == M["yday"] and b > 0.9: d.text((x, ay - h - 14), f"{mins} min", font=RC(22, 800), fill=INK, anchor="ms")
    for k, iv in enumerate(RC_["interventions"]):
        b = ap(t, 3.6 + k * 0.5)
        if b <= 0: continue
        x = px(iv["date"])
        d.ellipse((x - 16, ay + 30, x + 16, ay + 62), fill=mix(TEAL, b, PANEL))
        d.text((x, ay + 46), str(k + 1), font=F(DISP, 20), fill=mix(BG, b, TEAL), anchor="mm")
        cx_, cy_ = L + 40 + (k % 2) * 600, 650 + (k // 2) * 92
        d.ellipse((cx_, cy_ + 2, cx_ + 28, cy_ + 30), fill=mix(TEAL, b, PANEL))
        d.text((cx_ + 14, cy_ + 16), str(k + 1), font=F(DISP, 18), fill=mix(BG, b, TEAL), anchor="mm")
        txt = f"{md(iv['date'])}: {iv['action']}"
        T(d, cx_ + 42, cy_, txt, fit(txt, SEMI, 22, 540), INK, b, base=PANEL, slide=6)
        T(d, cx_ + 42, cy_ + 32, f"Failed again {iv['recurred_after_days']} days later", F(REG, 21), RED, b, base=PANEL, slide=6)
    a = ap(t, 2.4); panel(d, (1340, TOP + 10, R, 850), a, title="WHAT HISTORY ADDS")
    stats = [(n0(RC_["failure_days"]), "failure days in 90"), (f"{RC_['minutes'] / 60:.0f} hrs", "of downtime"),
             (f"~{n0(RC_['lost_units'])}", "good units lost"), (f"~{money(RC_['impact_90d'])}", "lost contribution + idle crew")]
    for i, (v, lab) in enumerate(stats):
        y = 200 + i * 140; b = ap(t, 2.6 + i * 0.4)
        T(d, 1372, y, v, F(DISP, 60), CORAL if i < 3 else GOLD, b, base=PANEL)
        T(d, 1372, y + 74, lab, F(REG, 24), MUTED, b, base=PANEL)
    T(d, 1372, 772, f"0 of {len(RC_['interventions'])} fixes held. Gap between", F(SEMI, 24), INK, ap(t, 4.4), base=PANEL)
    T(d, 1372, 804, f"failures: {RC_['gap_early']:g} → {RC_['gap_recent']:g} days", F(SEMI, 24), INK, ap(t, 4.4), base=PANEL)

def s_l4(d, t, M, dur):
    L4 = M["l4"]; bt = M["l4_batches"]
    a = ap(t, 0.2); panel(d, (L, TOP + 10, 1200, 850), a, title="LINE 4  ·  REJECT RATE BY BATCH, YESTERDAY  ·  QMS + INVENTORY LOTS")
    x0, x1, yb, ht = L + 60, 1160, 740, 440; vmax = 18.0
    bw = (x1 - x0) / len(bt)
    for i, b_ in enumerate(bt):
        g = ap(t, 0.6 + i * 0.15, 0.6); x = x0 + i * bw; col = RED if b_["new"] else STEEL
        if g > 0:
            h = ht * b_["rate"] / vmax * g
            d.rectangle((x + 14, yb - max(4, h), x + bw - 14, yb), fill=col)
            if g > 0.9: d.text((x + bw / 2, yb - h - 12), f"{b_['rate']:.1f}%", font=RC(22, 800), fill=INK, anchor="ms")
        T(d, x + bw / 2, yb + 14, b_["time"], RC(20, 700), MUTED, a, "mt", base=PANEL, slide=0)
    k = next(i for i, b_ in enumerate(bt) if b_["new"]); b = ap(t, 2.4)
    if b > 0:
        xc = x0 + k * bw
        for yy in range(240, yb, 16): d.line((xc, yy, xc, yy + 8), fill=mix(GOLD, b, PANEL), width=3)
        T(d, xc + 12, 232, f"Film lot {L4['lot_new']} loaded", RC(24, 800), GOLD, b, base=PANEL, slide=0)
    if a > 0:
        yl = yb - ht * L4["baseline"] / vmax
        d.line((x0, yl, x1, yl), fill=mix(GREEN, a, PANEL), width=2)
        T(d, x1, yl + 8, f"30-day baseline {L4['baseline']}%", RC(20, 700), GREEN, a, "ra", base=PANEL, slide=0)
    a = ap(t, 3.0); panel(d, (1240, TOP + 10, R, 850), a, title="CONNECTED EVIDENCE")
    rows = [("Reject rate", f"{L4['rate_before']}% → {L4['rate_after']}%"), ("Seal failures", f"{L4['seal_share']}% of rejects"),
            ("Seal settings", f"{L4['seal_temp']:.0f}°C, unchanged"), ("Last changed", md(L4['settings_last_changed'])),
            ("On quality hold", f"{n0(L4['held_units'])} units"), ("Suspect lot left", f"{n0(L4['lot_remaining'])} pouches")]
    for i, (k_, v) in enumerate(rows):
        y = 200 + i * 78; b = ap(t, 3.2 + i * 0.25)
        if b > 0 and i: d.line((1272, y - 14, 1808, y - 14), fill=mix(LINE, b, PANEL), width=1)
        T(d, 1272, y + 6, k_, F(REG, 25), MUTED, b, base=PANEL)
        T(d, 1808, y + 2, v, F(SEMI, 28), INK, b, "ra", base=PANEL)
    pill(d, 1272, 704, "Likely factor, not confirmed", GOLD, ap(t, 4.8), size=24)
    T(d, 1272, 746, "Quality + maintenance seal trials;", F(REG, 23), MUTED, ap(t, 5.0), base=PANEL)
    T(d, 1272, 776, "no release without approval", F(REG, 23), MUTED, ap(t, 5.0), base=PANEL)

def s_finance(d, t, M, dur):
    F_ = M["finance"]
    a = ap(t, 0.2); panel(d, (L, TOP + 10, 960, 700), a, title="LABOR COST  ·  PLAN TO ACTUAL")
    steps = [("Planned", F_["plan_cost"], "total"), ("Extra hours at $24", F_["var_hours"], "delta"), ("Added OT premium", F_["var_premium"], "delta"), ("Actual", F_["act_cost"], "total")]
    if a > 0: waterfall(d, t, (L + 30, 230, 930, 600), steps, lambda v: money(v), lo=26000, hi=35500)
    T(d, L + 32, 668, f"{n0(F_['idle_hours'])} crew hours were paid during Line 2 stoppages", F(REG, 22), MUTED, ap(t, 3.0), base=PANEL, slide=0)
    tiles = [("LABOR PER GOOD UNIT", f"${F_['lab_per_unit_act']:.3f}", f"Plan ${F_['lab_per_unit_plan']:.3f}"),
             ("COST PER GOOD UNIT", f"${F_['cpu_act']:.3f}", f"Plan ${F_['cpu_plan']:.3f}  ·  labor + material + overhead"),
             ("EXCESS SCRAP", money(F_["excess_scrap_cost"]), f"{n0(F_['excess_scrap_units'])} units over 1.8% target  ·  total {money(F_['scrap_cost'])}")]
    for i, (k, v, sub) in enumerate(tiles):
        y = TOP + 10 + i * 200; b = ap(t, 1.4 + i * 0.5)
        panel(d, (1000, y, R, y + 176), b)
        T(d, 1032, y + 26, k, RC(24, 700), MUTED, b, base=PANEL)
        T(d, 1032, y + 62, v, F(DISP, 64), RED, b, base=PANEL)
        T(d, 1032 + tw(v, F(DISP, 64)) + 24, y + 92, sub, F(REG, 23), MUTED, b, base=PANEL)
    # four kinds of money, kept separate
    kinds = [("DOCUMENTED", money(F_["documented"]), "labor + excess scrap", RED), ("REVENUE AT RISK", money(M["orders"]["exposure"]), "not lost", GOLD),
             ("PROJECTED COST", money(M["recovery"]["cost"]), "today's recovery plan", BLUE), ("ESTIMATED SAVINGS", M["structural"][0]["value"], "bagger fix", GREEN)]
    gw = (R - L - 3 * 20) / 4
    for i, (k, v, sub, col) in enumerate(kinds):
        x = L + i * (gw + 20); b = ap(t, 3.6 + i * 0.35)
        panel(d, (x, 730, x + gw, 856), b)
        if b > 0: d.rectangle((x, 730 + (1 - b) * 18, x + 6, 856 + (1 - b) * 18), fill=mix(col, b, PANEL))
        T(d, x + 28, 748, k, RC(22, 800), col, b, base=PANEL)
        T(d, x + 28, 782, v, F(DISP, 40), INK, b, base=PANEL)
        T(d, x + 28 + tw(v, F(DISP, 40)) + 14, 798, sub, F(REG, 21), MUTED, b, base=PANEL)

def s_orders(d, t, M, dur):
    O = M["orders"]
    a = ap(t, 0.2); panel(d, (L, TOP + 10, R, 640), a, title="CUSTOMER ORDERS DUE FOR PRODUCTION TODAY THAT AVAILABLE STOCK AND TODAY'S OUTPUT DON'T COVER")
    cols = [(L + 32, "PO", "la"), (300, "Customer", "la"), (720, "SKU", "la"), (1010, "Ordered", "ra"), (1190, "Short", "ra"), (1250, "Deliver", "la"),
            (1440, "Priority", "la"), (1808, "Revenue at risk", "ra")]
    for x, h_, an in cols: T(d, x, 200, h_, RC(22, 700), MUTED, a, an, base=PANEL, slide=0)
    for i, o in enumerate(O["at_risk"]):
        y = 256 + i * 110; b = ap(t, 0.7 + i * 0.5)
        if b > 0: d.line((L + 32, y - 20, 1808, y - 20), fill=mix(LINE, b, PANEL), width=1)
        T(d, cols[0][0], y, o["po"], F(SEMI, 28), INK, b, base=PANEL)
        T(d, cols[1][0], y, o["customer"], F(SEMI, 28), INK, b, base=PANEL)
        T(d, cols[2][0], y, o["sku"], RC(26, 700), MUTED, b, base=PANEL)
        T(d, cols[3][0], y, n0(o["qty"]), F(REG, 28), INK, b, "ra", base=PANEL)
        T(d, cols[4][0], y, n0(o["short"]), F(SEMI, 28), RED, b, "ra", base=PANEL)
        T(d, cols[5][0], y, md(o["deliver"]), F(REG, 28), INK, b, base=PANEL)
        pill(d, cols[6][0], y + 18, o["priority"], RED if o["priority"] == "A" else GOLD, b, size=22)
        T(d, cols[7][0], y, money(o["exposure"]), F(DISP, 32), GOLD, b, "ra", base=PANEL)
        if o["on_hold"]: T(d, cols[1][0], y + 40, f"{n0(o['on_hold'])} units of this SKU on quality hold", F(REG, 22), CORAL, b, base=PANEL, slide=0)
    gw = (R - L - 2 * 24) / 3
    for i, (k, v, sub, col) in enumerate([("REVENUE AT RISK", money(O["exposure"]), "if not produced in time", GOLD), ("REVENUE LOST", "$0", "no order cancelled or missed yet", GREEN),
                                           ("PRIORITY", "A first", "produce at-risk SKUs at the start of each run", BLUE)]):
        x = L + i * (gw + 24); b = ap(t, 2.6 + i * 0.4)
        panel(d, (x, 672, x + gw, 856), b)
        T(d, x + 30, 694, k, RC(24, 800), col, b, base=PANEL)
        T(d, x + 30, 730, v, F(DISP, 60), INK, b, base=PANEL)
        T(d, x + 30, 806, sub, F(REG, 22), MUTED, b, base=PANEL)

def s_today(d, t, M, dur):
    T_ = M["today"]
    a = ap(t, 0.2); panel(d, (L, TOP + 10, 1320, 850), a, title="SCHEDULED DEMAND VS. AVAILABLE CAPACITY BY LINE  ·  GOOD UNITS")
    vmax = 34000; x0, bw = L + 250, 860
    for i, b_ in enumerate(T_["by_line"]):
        y = 232 + i * 150; b = ap(t, 0.6 + i * 0.4); g = ap(t, 0.8 + i * 0.4, 1.1)
        T(d, L + 32, y + 6, f"Line {b_['line']}", F(SEMI, 32), INK, b, base=PANEL)
        T(d, L + 32, y + 48, b_["name"], F(REG, 22), MUTED, b, base=PANEL)
        if b > 0:
            d.rounded_rectangle((x0, y, x0 + bw * b_["demand"] / vmax, y + 34), 5, fill=mix(LINE, b, PANEL))
            col = RED if b_["cap"] < b_["demand"] * 0.9 else (GOLD if b_["cap"] < b_["demand"] * 0.985 else GREEN)
            bars_h(d, x0, y + 42, bw, 34, b_["cap"] / vmax, col, g)
        T(d, x0 + bw * b_["demand"] / vmax + 12, y + 2, f"Demand {n0(b_['demand'])}", RC(22, 700), MUTED, b, base=PANEL, slide=0)
        T(d, x0 + bw * b_["cap"] / vmax * g + 12, y + 46, f"Capacity {n0(b_['cap'])}", RC(22, 800), INK, ap(t, 1.2 + i * 0.4), base=PANEL, slide=0)
        T(d, x0, y + 92, f"Constraint: {b_['constraint']}", F(REG, 22), MUTED, ap(t, 1.3 + i * 0.4), base=PANEL, slide=0)
    a = ap(t, 2.6); panel(d, (1360, TOP + 10, R, 850), a, fill=RD, title="PLANT TODAY")
    T(d, 1392, 200, n0(T_["demand"]), F(DISP, 70), INK, a, base=RD); T(d, 1392, 284, "scheduled demand", F(REG, 24), MUTED, a, base=RD)
    T(d, 1392, 350, n0(T_["capacity"]), F(DISP, 70), INK, ap(t, 3.0), base=RD); T(d, 1392, 434, "available capacity", F(REG, 24), MUTED, ap(t, 3.0), base=RD)
    T(d, 1392, 500, f"−{n0(T_['gap'])}", F(DISP, 84), RED, ap(t, 3.4), base=RD); T(d, 1392, 600, "projected shortfall", F(SEMI, 26), INK, ap(t, 3.4), base=RD)
    for j, ln in enumerate(["Built from schedule, certified-operator", "roster, changeovers incl. allergen", "washdowns, 4-week run rates, film", "availability and sanitation time"]):
        T(d, 1392, 664 + j * 34, ln, F(REG, 22), MUTED, ap(t, 3.8), base=RD, slide=0)

def s_recovery(d, t, M, dur):
    R_ = M["recovery"]
    a = ap(t, 0.2); panel(d, (L, TOP + 10, R, 590), a, title="RECOVERY ACTIONS  ·  LINE 2  ·  INDIVIDUAL ESTIMATES")
    cols = [(L + 32, "Action", "la"), (1300, "Units", "ra"), (1480, "Cost", "ra"), (1808, "Confidence", "ra")]
    for x, h_, an in cols: T(d, x, 196, h_, RC(22, 700), MUTED, a, an, base=PANEL, slide=0)
    for i, ac in enumerate(R_["actions"]):
        y = 240 + i * 84; b = ap(t, 0.6 + i * 0.5)
        if b > 0: d.line((L + 32, y - 14, 1808, y - 14), fill=mix(LINE, b, PANEL), width=1)
        T(d, cols[0][0], y, ac["title"], F(SEMI, 27), INK, b, base=PANEL)
        T(d, cols[0][0], y + 36, ac["detail"], F(REG, 21), MUTED, b, base=PANEL)
        T(d, cols[1][0], y + 4, f"+{n0(ac['units'])}", F(DISP, 32), GREEN, b, "ra", base=PANEL)
        T(d, cols[2][0], y + 4, money(ac["cost"]) if ac["cost"] else "$0", F(SEMI, 28), INK, b, "ra", base=PANEL)
        T(d, cols[3][0], y + 6, ac["confidence"], F(SEMI, 26), GOLD if "Low" in ac["confidence"] or ac["confidence"] == "Medium" else GREEN, b, "ra", base=PANEL)
    # how the gap closes
    a = ap(t, 3.0); panel(d, (L, 616, R, 856), a, title="HOW THE GAP CLOSES")
    gap = M["today"]["gap"]; x0, bw = L + 32, R - L - 64
    g = ap(t, 3.3, 1.2)
    if g > 0:
        xr = x0 + bw * R_["combined"] / gap * g
        d.rectangle((x0, 700, xr, 760), fill=GREEN)
        if g > 0.99: d.rectangle((xr + 4, 700, x0 + bw, 760), fill=GOLD)
    T(d, x0, 776, f"Recovered {n0(R_['combined'])} (sum of parts {n0(R_['sum_individual'])}; overlap removed)  ·  cost {money(R_['cost'])}", F(SEMI, 24), GREEN, ap(t, 4.2), base=PANEL, slide=0)
    T(d, x0, 812, f"Remaining {n0(R_['residual'])}: move C-priority runs delivering Dec 18 to Wednesday ({n0(R_['deferrable'])} eligible)", F(SEMI, 24), GOLD, ap(t, 4.8), base=PANEL, slide=0)

def s_materials(d, t, M, dur):
    MT = M["materials"]
    a = ap(t, 0.2); panel(d, (L, TOP + 10, 1240, 850), a, title="ROASTED ALMONDS  ·  POUNDS  ·  INVENTORY + SUPPLIER + SCHEDULE + BOM")
    vmax = 7600; x0, bw = L + 330, 760
    rows = [("On hand now", MT["on_hand"], STEEL), ("Used today", MT["use_today"], BLUE), ("Left after today", MT["after_today"], TEAL), ("Needed tomorrow", MT["need_tomorrow"], CORAL)]
    for i, (lab, v, col) in enumerate(rows):
        y = 230 + i * 120; b = ap(t, 0.6 + i * 0.45); g = ap(t, 0.8 + i * 0.45, 1.0)
        T(d, L + 32, y + 12, lab, F(SEMI, 30), INK, b, base=PANEL)
        bars_h(d, x0, y, bw, 64, v / vmax, col, g)
        T(d, x0 + bw * v / vmax * g + 14, y + 14, f"{n0(v)} lb", F(DISP, 34), INK, ap(t, 1.2 + i * 0.45), base=PANEL, slide=0)
    b = ap(t, 2.8)
    if b > 0:
        xs = x0 + bw * MT["safety"] / vmax
        for yy in range(212, 700, 16): d.line((xs, yy, xs, yy + 8), fill=mix(GOLD, b, PANEL), width=3)
        T(d, xs, 704, f"Safety stock {n0(MT['safety'])}", RC(22, 800), GOLD, b, "mt", base=PANEL, slide=0)
    T(d, L + 32, 760, f"Short {n0(MT['shortfall'])} lb tomorrow; stock falls through safety stock today", F(SEMI, 28), RED, ap(t, 3.4), base=PANEL)
    a = ap(t, 3.0); panel(d, (1280, TOP + 10, R, 850), a, fill=TL, title="SUPPLIER AND MITIGATION")
    T(d, 1312, 196, MT["receipt_po"], F(DISP, 56), TEAL, a, base=TL)
    T(d, 1312, 268, f"{MT['supplier']}  ·  {n0(MT['receipt_qty'])} lb", F(SEMI, 26), INK, a, base=TL)
    T(d, 1312, 306, f"Due {md(MT['original'])} → now {md(MT['revised'])}", F(SEMI, 26), RED, a, base=TL)
    tips = [("Protect", f"{MT['protect_po']} trail mix (priority A)"), ("At risk", f"{n0(MT['alm12_short'])} units of almond granola"),
            ("Option", "Run Honey Oat first; no washdown"), ("Option", "Ask supplier for a partial shipment"),
            ("Check", "No approved alternate almond supplier" if not MT["alt_supplier"] else "Approved alternate on file")]
    for i, (k, v) in enumerate(tips):
        y = 384 + i * 84; b = ap(t, 3.6 + i * 0.35)
        T(d, 1312, y, k.upper(), RC(20, 800), MUTED, b, base=TL)
        T(d, 1312, y + 28, v, F(SEMI, 25), INK, b, base=TL)

def s_decisions(d, t, M, dur):
    a = ap(t, 0.2); panel(d, (L, TOP + 10, R, 856), a, title="MANAGEMENT ACTION REGISTER  ·  IMMEDIATE")
    cols = [(L + 32, "Decision and evidence", "la"), (1050, "Owner", "la"), (1290, "Deadline", "la"), (1540, "Impact", "la")]
    for x, h_, an in cols: T(d, x, 194, h_, RC(22, 700), MUTED, a, an, base=PANEL, slide=0)
    for i, dc in enumerate(M["decisions"]):
        y = 236 + i * 124; b = ap(t, 0.8 + i * 0.9)
        if b > 0: d.line((L + 32, y - 14, 1808, y - 14), fill=mix(LINE, b, PANEL), width=1)
        if b > 0:
            o = (1 - b) * 18
            d.ellipse((L + 32, y + 4 + o, L + 76, y + 48 + o), fill=mix(GOLD, b, PANEL))
            d.text((L + 54, y + 26 + o), str(dc["n"]), font=F(DISP, 26), fill=mix(BG, b, GOLD), anchor="mm")
        T(d, L + 96, y, dc["title"], fit(dc["title"], SEMI, 27, 850), INK, b, base=PANEL)
        T(d, L + 96, y + 38, dc["evidence"], fit(dc["evidence"], REG, 21, 850), MUTED, b, base=PANEL)
        T(d, L + 96, y + 70, f"Confidence: {dc['confidence']}  ·  Cost: {dc['cost']}", RC(20, 700), DIM, b, base=PANEL)
        for j, ln in enumerate(wrap2(dc["owner"], F(SEMI, 23), 225)): T(d, cols[1][0], y + 2 + j * 30, ln, F(SEMI, 23), INK, b, base=PANEL)
        for j, ln in enumerate(wrap2(dc["deadline"], F(SEMI, 23), 230)): T(d, cols[2][0], y + 2 + j * 30, ln, F(SEMI, 23), GOLD, b, base=PANEL)
        for j, ln in enumerate(wrap2(dc["impact"], F(REG, 21), 270)): T(d, cols[3][0], y + 2 + j * 28, ln, F(REG, 21), INK, b, base=PANEL)

def s_structural(d, t, M, dur):
    T(d, L, TOP + 8, "STRUCTURAL IMPROVEMENTS  ·  THIS QUARTER, NOT THIS SHIFT", RC(30, 700), MUTED, ap(t, 0.2))
    gap = 28; w = (R - L - gap) / 2
    kc = {"Estimated savings": GREEN, "Documented cost": RED, "Estimated capacity": BLUE, "Not yet quantified": STEEL}
    for i, s_ in enumerate(M["structural"]):
        x = L + (i % 2) * (w + gap); y = 180 + (i // 2) * 340; b = ap(t, 0.6 + i * 0.8)
        panel(d, (x, y, x + w, y + 310), b)
        col = kc.get(s_["value_kind"], STEEL)
        pill(d, x + 32, y + 46, s_["value_kind"], col, b, size=22)
        T(d, x + 32, y + 90, s_["title"], fit(s_["title"], SEMI, 36, w - 64), INK, b, base=PANEL)
        T(d, x + 32, y + 146, s_["why"], fit(s_["why"], REG, 25, w - 64), MUTED, b, base=PANEL)
        T(d, x + 32, y + 206, s_["value"], fit(s_["value"], DISP, 54, w - 64), col if col != STEEL else INK, b, base=PANEL)

def s_close(d, t, M, dur):
    end = dur - 6.0
    if t < end:
        a = ap(t, 0.2)
        T(d, L, TOP + 8, "CLOSING OUTLOOK", RC(30, 700), MUTED, a)
        cols = [("RISKS", RED, [f"{n0(M['today']['gap'])}-unit gap today", f"Almonds {n0(M['materials']['shortfall'])} lb short tomorrow", f"{money(M['orders']['exposure'])} revenue at risk"]),
                ("DECISIONS", GOLD, ["Line 2 recovery plan", "Line 4 film investigation", "Almond supplier plan"]),
                ("OPPORTUNITIES", GREEN, [f"Bagger fix, {M['structural'][0]['value']}", "Allergen-wheel scheduling", "Qualify packaging lots at receipt"])]
        gw = (R - L - 2 * 28) / 3
        for i, (k, col, items) in enumerate(cols):
            x = L + i * (gw + 28); b = ap(t, 0.6 + i * 0.8)
            panel(d, (x, 186, x + gw, 640), b)
            if b > 0: d.rectangle((x, 186 + (1 - b) * 18, x + gw, 194 + (1 - b) * 18), fill=mix(col, b, PANEL))
            T(d, x + 34, 230, k, RC(32, 800), col, b, base=PANEL)
            for j, it in enumerate(items): T(d, x + 34, 300 + j * 100, it, F(SEMI, 30), INK, ap(t, 0.9 + i * 0.8 + j * 0.25), base=PANEL)
    else:
        tt = t - end
        for k, (yy, col) in enumerate([(540, BLUE), (562, TEAL), (584, (60, 70, 90))]):
            w = W * ap(tt, 0.1 + k * 0.12, 0.9); d.rectangle((W - w, yy, W, yy + 12), fill=col)
        logo(d, tt, 340, 0.3)
        T(d, 960, 660, "Know what happened. Understand why. Decide what to do next.", F(MED, 36), INK, ap(tt, 1.2, 0.8), "mt")
        T(d, 960, 1010, "Demo with fictional company and seeded data", F(REG, 22), DIM, ap(tt, 1.6, 0.8), "mt", slide=0)

def headlines(M):
    S, L2, RC_, L4, F_, T_, R_, O, MT = M["scorecard"], M["l2"], M["recurring"], M["l4"], M["finance"], M["today"], M["recovery"], M["orders"], M["materials"]
    return {"headlines": f"{S['attain']}% of plan; Line 2 drove {M['headlines']['worst_share']}% of the shortfall",
            "scorecard": f"{n0(S['good'])} good units vs {n0(S['planned'])} planned; OEE {S['oee']}% vs {S['oee_target']}% target",
            "lines": "Granola beat plan; Snack Mix ran 6,400 short at 65% OEE",
            "l2": f"Confirmed: {L2['stoppages']} bagger stoppages and changeover overruns. Suspected: certified-operator gap",
            "recurring": f"Same bagger failure on {RC_['failure_days']} days in 90; {len(RC_['interventions'])} repairs, none held",
            "l4": f"Line 4 rejects {L4['rate_before']}% → {L4['rate_after']}% after film lot change; cause not yet confirmed",
            "finance": f"Labor {money(F_['var'])} over plan; cost per good unit ${F_['cpu_plan']:.2f} → ${F_['cpu_act']:.2f}",
            "orders": f"{len(O['at_risk'])} priority-A orders short; {money(O['exposure'])} revenue at risk, none lost",
            "today": f"Demand {n0(T_['demand'])} vs capacity {n0(T_['capacity'])}: {n0(T_['gap'])}-unit shortfall projected",
            "recovery": f"Plan recovers {n0(R_['combined'])} units for {money(R_['cost'])}; {n0(R_['residual'])} deferred by priority",
            "materials": f"Almond delivery slips to {md(MT['revised'])}; {n0(MT['shortfall'])} lb short for tomorrow's runs",
            "decisions": "Five decisions with owners and deadlines before the first shift",
            "structural": "Fix the causes, not just the day", "close": "Settle the recovery plan, the film investigation and the almond plan this morning"}

SCENES = [("intro", s_intro, "none", 3.4), ("headlines", s_headlines, "head", 7.2), ("scorecard", s_scorecard, "yday", 3.8), ("lines", s_lines, "yday", 4.0),
          ("l2", s_l2, "root", 5.4), ("recurring", s_recurring, "root", 6.0), ("l4", s_l4, "root", 5.4), ("finance", s_finance, "fin", 5.2),
          ("orders", s_orders, "fin", 4.0), ("today", s_today, "today", 4.4), ("recovery", s_recovery, "today", 5.6), ("materials", s_materials, "today", 5.4),
          ("decisions", s_decisions, "dec", 5.4), ("structural", s_structural, "dec", 3.6), ("close", s_close, "out", 3.2)]
LEAD, TAIL = 0.4, 1.5

def durations(tm):
    out = []
    for key, *_ in SCENES:
        if key == "intro": out.append(6.5)
        elif key == "close": out.append(round(LEAD + tm.get(key, 12) + 1.5 + 6.0, 2))
        else: out.append(round(LEAD + tm.get(key, 20) + TAIL, 2))
    return out

class Show:
    def __init__(self, M, tm):
        self.M, self.dur = M, durations(tm); self.heads = headlines(M); self.ticker = build_ticker(M)
        self.start = [sum(self.dur[:i]) for i in range(len(self.dur))]
    def frame(self, i, t, cache):
        key, fn, sec, anim = SCENES[i]; dur = self.dur[i]; gt = self.start[i] + t
        fade = 1 - clamp((t - (dur - 0.35)) / 0.35)
        if key == "intro":
            img = Image.new("RGB", (W, H), BG); fn(ImageDraw.Draw(img), t, self.M, dur)
            return Image.blend(Image.new("RGB", (W, H), BG), img, fade) if fade < 1 else img
        logo_phase = key == "close" and t >= dur - 6.0
        if logo_phase:
            img = Image.new("RGB", (W, H), BG); fn(ImageDraw.Draw(img), t, self.M, dur)
            return Image.blend(Image.new("RGB", (W, H), BG), img, 1 - clamp((t - (dur - 1.0)) / 1.0))
        ca = ap(t, 0, 0.5) if i == 1 else 1.0
        if key == "close": fade = 1 - clamp((t - (dur - 6.35)) / 0.35)
        hold = t >= anim and fade >= 1
        if hold and cache.get("i") == i: img = cache["img"].copy()
        else:
            img = Image.new("RGB", (W, H), BG); fn(ImageDraw.Draw(img), t, self.M, dur)
            if fade < 1: img = Image.blend(Image.new("RGB", (W, H), BG), img, fade)
            chrome(ImageDraw.Draw(img), img, sec, self.heads.get(key), t, self.M, self.ticker, gt, ca)
            if hold: cache.update(i=i, img=img.copy())
        if ca >= 1:
            off = int(gt * 110) % self.ticker[1]
            img.paste(self.ticker[0].crop((off, 0, off + W - 300, 62)), (300, 966))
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
    keys = [s[0] for s in SCENES]
    if mode == "still":
        show = Show(M, json.load(open(sys.argv[6])) if len(sys.argv) > 6 else {})
        show.frame(keys.index(sys.argv[3]), float(sys.argv[4]), {}).save(sys.argv[5])
    elif mode == "render":
        show = Show(M, json.load(open(sys.argv[4])))
        for i in map(int, sys.argv[5:]): encode(show, i, sys.argv[3])
    elif mode == "plan":
        show = Show(M, json.load(open(sys.argv[3])))
        for k, s_, dd in zip(keys, show.start, show.dur): print(f"{k:12s} {int(s_ // 60)}:{s_ % 60:04.1f}  {dd:5.1f}s")
        print("total", round(sum(show.dur), 1))
