"""OpsCast Intelligence demo: Chesapeake Specialty Foods (fictional contract snack manufacturer).

Builds SEVEN separate SQLite databases, one per simulated business system, so the intelligence engine has to
connect them: erp.db, mes.db, lms.db, qms.db, inventory.db, finance.db, maintenance.db.
90 calendar days of history (Sep 16 - Dec 14, 2026), yesterday's detailed actuals (Mon Dec 14), today's plan (Tue Dec 15).
Deterministic. Every company, customer, supplier, rate and cost is fictional demo data.

Usage: python3 seed.py <outdir>
"""
import os, sys, sqlite3, math, datetime as dt
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "db")
os.makedirs(OUT, exist_ok=True)
rng = np.random.RandomState(20261215)
D = dt.date
YDAY, TODAY, TMRW = D(2026, 12, 14), D(2026, 12, 15), D(2026, 12, 16)
START = YDAY - dt.timedelta(days=89)
CLOSED = {D(2026, 11, 26), D(2026, 11, 27)}
PROD_DAYS = [START + dt.timedelta(days=i) for i in range(90) if (START + dt.timedelta(days=i)).weekday() < 5
             and (START + dt.timedelta(days=i)) not in CLOSED]
SHIFT_MIN, SANITATION_MIN = 600, 30            # 10-hour shifts; 30 min end-of-shift sanitation
PPT_SHIFT = SHIFT_MIN - SANITATION_MIN          # planned production time per shift (min)
SHIFT_START = {1: 6, 2: 16}
REG_RATE, OT_RATE = 24.0, 36.0

LINES = {1: "Granola", 2: "Snack Mix", 3: "Trail Mix", 4: "Packaged Snacks"}
# std rate = ideal gross units/min (rated speed of the line's packaging equipment)
STD_RATE = {1: 30.594, 2: 34.548, 3: 27.008, 4: 21.866}
TARGET_OEE = {1: 0.80, 2: 0.82, 3: 0.78, 4: 0.80}
CREW = {1: 14, 2: 18, 3: 14, 4: 16}             # planned heads per shift
QUAL_REQ = {1: 2, 2: 3, 3: 2, 4: 3}             # certified packaging-machine operators required per shift
# sku: line, description, allergen, price, std material, std labor, std overhead, oz
SKUS = {
    "G-HON12": (1, "Honey Oat Granola 12 oz", "none", 1.92, 0.84, 0.17, 0.21, 12),
    "G-ALM12": (1, "Almond Crunch Granola 12 oz", "tree nut", 2.05, 0.97, 0.17, 0.21, 12),
    "G-PL16": (1, "Private Label Granola 16 oz", "none", 2.10, 1.02, 0.18, 0.22, 16),
    "S-BBQ8": (2, "BBQ Snack Mix 8 oz", "none", 1.42, 0.55, 0.15, 0.18, 8),
    "S-CHD8": (2, "Cheddar Snack Mix 8 oz", "milk", 1.48, 0.60, 0.15, 0.18, 8),
    "S-PTY10": (2, "Private Label Party Mix 10 oz", "milk", 1.55, 0.66, 0.16, 0.19, 10),
    "T-CLS10": (3, "Classic Trail Mix 10 oz", "peanut", 2.18, 1.02, 0.19, 0.22, 10),
    "T-TRP10": (3, "Tropical Trail Mix 10 oz", "tree nut", 2.32, 1.12, 0.19, 0.22, 10),
    "T-PL14": (3, "Private Label Trail Mix 14 oz", "peanut", 2.45, 1.21, 0.20, 0.23, 14),
    "P-PRZ6": (4, "Pretzel Bites 6 oz", "none", 1.22, 0.44, 0.16, 0.18, 6),
    "P-CRK6": (4, "Cheese Crackers 6 oz", "milk", 1.30, 0.49, 0.16, 0.18, 6),
    "P-PL6": (4, "Private Label Snack Bites 6 oz", "none", 1.28, 0.46, 0.16, 0.18, 6),
}

def conn(name, ddl):
    p = os.path.join(OUT, name)
    if os.path.exists(p): os.remove(p)
    c = sqlite3.connect(p); c.executescript(ddl); return c
def hhmm(day, minutes_from_midnight):
    return (dt.datetime.combine(day, dt.time()) + dt.timedelta(minutes=float(minutes_from_midnight))).strftime("%Y-%m-%d %H:%M")

mes = conn("mes.db", """
CREATE TABLE lines (line INT PRIMARY KEY, name TEXT, std_rate_per_min REAL, target_oee REAL);
CREATE TABLE work_orders (wo TEXT PRIMARY KEY, date TEXT, line INT, shift INT, sku TEXT, planned_qty INT, gross_qty INT, good_qty INT,
  rejected_qty INT, planned_minutes INT, run_minutes INT, status TEXT);
CREATE TABLE shift_runs (date TEXT, line INT, shift INT, planned_minutes INT, run_minutes INT, planned_changeover_min INT,
  actual_changeover_min INT, unplanned_downtime_min INT, sanitation_min INT, gross_qty INT, good_qty INT, rejected_qty INT, planned_good INT);
CREATE TABLE downtime_events (date TEXT, line INT, shift INT, start TEXT, minutes INT, category TEXT, reason_code TEXT, machine_id TEXT, note TEXT);
CREATE TABLE hourly_output (date TEXT, line INT, hour INT, gross_qty INT, std_qty INT);
CREATE TABLE equipment_settings (line INT, machine_id TEXT, parameter TEXT, value REAL, unit TEXT, set_at TEXT, set_by TEXT);
CREATE TABLE schedule (date TEXT, line INT, shift INT, seq INT, sku TEXT, planned_qty INT, changeover_before_min INT, changeover_type TEXT);
""")
lms = conn("lms.db", """
CREATE TABLE shift_labor (date TEXT, line INT, shift INT, planned_heads INT, actual_heads INT, planned_hours REAL, actual_hours REAL,
  regular_hours REAL, overtime_hours REAL, planned_overtime_hours REAL, temp_hours REAL, absences INT, qualified_required INT, qualified_present INT);
CREATE TABLE operators (operator_id TEXT, home_line INT, shift INT, packaging_certified INT, training_status TEXT, employment TEXT);
CREATE TABLE roster_today (operator_id TEXT, line INT, shift INT, status TEXT);
CREATE TABLE rates (name TEXT, value REAL);
""")
qms = conn("qms.db", """
CREATE TABLE batches (batch_id TEXT, date TEXT, line INT, shift INT, sku TEXT, start TEXT, gross_qty INT, rejected_qty INT, scrap_qty INT,
  rework_qty INT, seal_defects INT, pkg_defects INT, weight_defects INT, ingredient_lot TEXT, packaging_lot TEXT, hold INT, release_status TEXT);
CREATE TABLE inspections (batch_id TEXT, test TEXT, sample INT, failures INT, result TEXT);
CREATE TABLE holds (hold_id TEXT, date TEXT, line INT, sku TEXT, qty INT, reason TEXT, status TEXT);
""")
inv = conn("inventory.db", """
CREATE TABLE items (item TEXT PRIMARY KEY, description TEXT, type TEXT, uom TEXT, unit_cost REAL, safety_stock REAL, supplier TEXT);
CREATE TABLE on_hand (item TEXT, lot TEXT, qty REAL, status TEXT);
CREATE TABLE bom (sku TEXT, item TEXT, qty_per_unit REAL);
CREATE TABLE consumption (date TEXT, line INT, item TEXT, std_qty REAL, actual_qty REAL);
CREATE TABLE expected_receipts (po TEXT, item TEXT, supplier TEXT, qty REAL, original_date TEXT, expected_date TEXT, status TEXT, note TEXT);
CREATE TABLE fg_inventory (sku TEXT, on_hand INT, on_hold INT);
""")
fin = conn("finance.db", """
CREATE TABLE std_cost (sku TEXT, price REAL, material REAL, labor REAL, overhead REAL);
CREATE TABLE daily_budget (date TEXT, labor_hours REAL, overtime_hours REAL, labor_cost REAL, scrap_rate REAL, unplanned_downtime_min REAL,
  first_pass_yield REAL, on_time_pct REAL, mfg_expense REAL);
CREATE TABLE wage_rates (name TEXT, value REAL);
""")
mnt = conn("maintenance.db", """
CREATE TABLE machines (machine_id TEXT, line INT, description TEXT, condition TEXT, available_today INT);
CREATE TABLE work_orders (mwo TEXT, machine_id TEXT, opened TEXT, type TEXT, failure_code TEXT, description TEXT, downtime_min INT,
  est_repair_min INT, action_taken TEXT, intervention INT, closed TEXT);
CREATE TABLE pm_schedule (machine_id TEXT, task TEXT, due TEXT, minutes INT, window TEXT);
""")
erp = conn("erp.db", """
CREATE TABLE customers (customer_id TEXT, name TEXT, type TEXT, service_terms TEXT);
CREATE TABLE order_lines (po TEXT, customer_id TEXT, sku TEXT, qty INT, price REAL, committed_delivery TEXT, production_due TEXT,
  priority TEXT, status TEXT, completed_on TEXT);
""")

# ------------------------------------------------------------------ reference data
mes.executemany("INSERT INTO lines VALUES (?,?,?,?)", [(l, LINES[l], STD_RATE[l], TARGET_OEE[l]) for l in LINES])
fin.executemany("INSERT INTO std_cost VALUES (?,?,?,?,?)", [(s, v[3], v[4], v[5], v[6]) for s, v in SKUS.items()])
fin.executemany("INSERT INTO wage_rates VALUES (?,?)", [("regular", REG_RATE), ("overtime", OT_RATE)])
lms.executemany("INSERT INTO rates VALUES (?,?)", [("regular", REG_RATE), ("overtime", OT_RATE)])
machines = [("L1-VFFS-01", 1, "Vertical form-fill-seal bagger", "Good", 1), ("L1-WGH-01", 1, "Multihead weigher", "Good", 1),
            ("L2-VFFS-01", 2, "Vertical form-fill-seal bagger", "Degraded", 1), ("L2-WGH-01", 2, "Multihead weigher", "Good", 1),
            ("L2-FDR-01", 2, "Product feeder", "Good", 1), ("L3-SUP-01", 3, "Stand-up pouch filler", "Good", 1),
            ("L3-WGH-01", 3, "Multihead weigher", "Fair", 1), ("L4-HFFS-01", 4, "Horizontal flow wrapper / pouch sealer", "Good", 1),
            ("L4-CPK-01", 4, "Case packer", "Good", 1), ("L1-MDT-01", 1, "Metal detector", "Good", 1), ("L3-LBL-01", 3, "Labeler", "Good", 1)]
mnt.executemany("INSERT INTO machines VALUES (?,?,?,?,?)", machines)
customers = [("C100", "Harborview Markets", "Retail", "98% on-time, full case fill"), ("C200", "Blue Heron Grocers", "Private label", "Delivery window ±1 day"),
             ("C300", "Tidewater Club Stores", "Club", "Must-arrive-by date; fines for late delivery"),
             ("C400", "Piedmont Natural Foods", "Retail", "98% on-time"), ("C500", "Northshore Pantry Co.", "Private label", "Delivery window ±2 days")]
erp.executemany("INSERT INTO customers VALUES (?,?,?,?)", customers)

# items and BOM (lb or each)
items = [("RM-OAT", "Rolled oats", "ingredient", "lb", 0.62, 6000, "Shenandoah Mills"), ("RM-ALM", "Roasted almonds", "ingredient", "lb", 4.10, 2400, "Delmarva Nut Co."),
         ("RM-PNT", "Roasted peanuts", "ingredient", "lb", 1.65, 3000, "Tidewater Peanut"), ("RM-PRZ", "Pretzel pieces", "ingredient", "lb", 1.05, 3000, "Keystone Bakery Supply"),
         ("RM-CRK", "Cheese cracker base", "ingredient", "lb", 1.40, 2500, "Keystone Bakery Supply"), ("RM-SEA", "Seasoning blends", "ingredient", "lb", 3.20, 800, "Allegheny Spice"),
         ("RM-FRT", "Dried tropical fruit", "ingredient", "lb", 3.60, 1200, "Coastal Dried Fruit"),
         ("PK-BAG12", "Granola bag film 12-16 oz", "packaging", "ea", 0.09, 20000, "Atlantic Flexpack"),
         ("PK-BAG8", "Snack mix bag film 8-10 oz", "packaging", "ea", 0.07, 25000, "Atlantic Flexpack"),
         ("PK-SUP10", "Stand-up pouch 10-14 oz", "packaging", "ea", 0.14, 15000, "Bayline Pouch"),
         ("PK-POUCH6", "Sealed pouch film 6 oz", "packaging", "ea", 0.06, 18000, "Atlantic Flexpack"),
         ("PK-CASE", "Shipping case", "packaging", "ea", 0.38, 2000, "Chesapeake Corrugated")]
inv.executemany("INSERT INTO items VALUES (?,?,?,?,?,?,?)", items)
bom = [("G-HON12", "RM-OAT", 0.52), ("G-HON12", "PK-BAG12", 1), ("G-ALM12", "RM-OAT", 0.42), ("G-ALM12", "RM-ALM", 0.15), ("G-ALM12", "PK-BAG12", 1),
       ("G-PL16", "RM-OAT", 0.72), ("G-PL16", "PK-BAG12", 1),
       ("S-BBQ8", "RM-PRZ", 0.30), ("S-BBQ8", "RM-SEA", 0.03), ("S-BBQ8", "PK-BAG8", 1), ("S-CHD8", "RM-CRK", 0.30), ("S-CHD8", "RM-SEA", 0.03), ("S-CHD8", "PK-BAG8", 1),
       ("S-PTY10", "RM-PRZ", 0.20), ("S-PTY10", "RM-CRK", 0.18), ("S-PTY10", "PK-BAG8", 1),
       ("T-CLS10", "RM-PNT", 0.36), ("T-CLS10", "PK-SUP10", 1), ("T-TRP10", "RM-ALM", 0.16), ("T-TRP10", "RM-FRT", 0.20), ("T-TRP10", "PK-SUP10", 1),
       ("T-PL14", "RM-PNT", 0.50), ("T-PL14", "PK-SUP10", 1),
       ("P-PRZ6", "RM-PRZ", 0.36), ("P-PRZ6", "PK-POUCH6", 1), ("P-CRK6", "RM-CRK", 0.36), ("P-CRK6", "PK-POUCH6", 1), ("P-PL6", "RM-PRZ", 0.36), ("P-PL6", "PK-POUCH6", 1)]
inv.executemany("INSERT INTO bom VALUES (?,?,?)", bom)

# ------------------------------------------------------------------ yesterday: exact actuals that reconcile with the brief
# per line: shift-level (planned_good, good, rejected, scrap, rework, run, unplanned, planned CO, actual CO)
Y = {
    1: [dict(sku=["G-HON12"], plan=[15000], good=15506, rej=205, scrap=205, rework=0, unpl=10, pco=0, aco=0),
        dict(sku=["G-ALM12"], plan=[13000], good=13094, rej=175, scrap=175, rework=0, unpl=15, pco=80, aco=82)],
    2: [dict(sku=["S-BBQ8"], plan=[17000], good=16883, rej=210, scrap=180, rework=30, unpl=38, pco=0, aco=0),
        dict(sku=["S-CHD8", "S-PTY10"], plan=[8500, 6500], good=8717, rej=410, scrap=347, rework=63, unpl=110, pco=40, aco=71)],
    3: [dict(sku=["T-CLS10"], plan=[13000], good=12780, rej=197, scrap=197, rework=0, unpl=20, pco=0, aco=0),
        dict(sku=["T-TRP10"], plan=[11000], good=10620, rej=163, scrap=163, rework=0, unpl=25, pco=85, aco=88)],
    4: [dict(sku=["P-PRZ6"], plan=[10000], good=9313, rej=1010, scrap=880, rework=130, unpl=32, pco=0, aco=0),
        dict(sku=["P-CRK6"], plan=[10000], good=7887, rej=1170, scrap=1000, rework=170, unpl=28, pco=70, aco=70)],
}
# shift-level performance: gross = rate * run * P ; set so line totals hit the brief exactly
for l, shifts in Y.items():
    for s in shifts:
        s["run"] = PPT_SHIFT - s["unpl"] - s["aco"]; s["gross"] = s["good"] + s["rej"]

# labor (line x shift): planned hours, actual hours, OT, temp hours, absences, qualified present
LY = {1: [(140, 141, 2, 0, 0, 2), (140, 141, 4, 0, 1, 2)], 2: [(180, 186, 14, 0, 0, 3), (180, 248, 48, 40, 3, 1)],
      3: [(140, 140, 3, 0, 0, 2), (140, 144, 5, 0, 0, 2)], 4: [(160, 176, 16, 0, 1, 3), (160, 192, 24, 0, 0, 3)]}

def put_shift(day, l, sh, s, planned_ot=5.0, labor=None, history=False):
    mes.execute("INSERT INTO shift_runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (day.isoformat(), l, sh, PPT_SHIFT, s["run"], s["pco"], s["aco"], s["unpl"], SANITATION_MIN, s["gross"], s["good"], s["rej"], sum(s["plan"])))
    # split shift output across its work orders in proportion to plan
    tot = sum(s["plan"]); acc = [0, 0, 0, 0]
    for k, (sku, pq) in enumerate(zip(s["sku"], s["plan"])):
        last = k == len(s["sku"]) - 1
        g = s["good"] - acc[0] if last else round(s["good"] * pq / tot)
        r = s["rej"] - acc[1] if last else round(s["rej"] * pq / tot)
        rm = s["run"] - acc[2] if last else round(s["run"] * pq / tot)
        acc[0] += g; acc[1] += r; acc[2] += rm
        mes.execute("INSERT INTO work_orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (f"WO-{day:%m%d}-{l}{sh}{k}", day.isoformat(), l, sh, sku, pq, g + r, g, r, round(PPT_SHIFT * pq / tot), rm, "closed"))
    if labor:
        ph, ah, ot, temp, absn, qp = labor
        heads = CREW[l]
        lms.execute("INSERT INTO shift_labor VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (day.isoformat(), l, sh, heads, heads - absn + (4 if temp else 0), ph, ah, ah - ot, ot, planned_ot, temp, absn, QUAL_REQ[l], qp))

for l, shifts in Y.items():
    for sh, s in enumerate(shifts, 1):
        put_shift(YDAY, l, sh, s, labor=LY[l][sh - 1])

# yesterday downtime events (MES) -- L2 packaging bagger stoppages concentrated on 2nd shift
ev = []
def add_ev(day, l, sh, start_min, minutes, cat, code, mach, note):
    ev.append((day.isoformat(), l, sh, hhmm(day, start_min), minutes, cat, code, mach, note))
ys = lambda sh, h, m=0: (SHIFT_START[sh] + h) * 60 + m
add_ev(YDAY, 1, 1, ys(1, 3, 10), 10, "unplanned", "MDT-VERIFY", "L1-MDT-01", "Metal detector reject verification")
add_ev(YDAY, 1, 2, ys(2, 5, 40), 15, "unplanned", "CONV-JAM", "L1-VFFS-01", "Infeed conveyor jam")
add_ev(YDAY, 1, 2, ys(2, 0, 0), 82, "changeover", "CO-ALLERGEN-IN", "L1-VFFS-01", "Honey Oat -> Almond Crunch (tree nut added)")
l2_s1 = [(ys(1, 4, 5), 21, "PKG-FILM-TRACK"), (ys(1, 7, 30), 17, "PKG-FILM-TRACK")]
l2_s2 = [(ys(2, 1, 50), 14, "PKG-FILM-TRACK"), (ys(2, 2, 40), 19, "PKG-SEAL-JAW"), (ys(2, 3, 35), 16, "PKG-FILM-TRACK"), (ys(2, 4, 20), 22, "PKG-FILM-TRACK"),
         (ys(2, 5, 30), 12, "FEED-STARVE"), (ys(2, 6, 15), 15, "PKG-SEAL-JAW"), (ys(2, 7, 25), 12, "PKG-FILM-TRACK")]
for st, m, code in l2_s1: add_ev(YDAY, 2, 1, st, m, "unplanned", code, "L2-VFFS-01", "Bagger stopped: film off-track" if "TRACK" in code else "Bagger stopped: seal jaw fault")
for st, m, code in l2_s2:
    mach = "L2-FDR-01" if code == "FEED-STARVE" else "L2-VFFS-01"
    add_ev(YDAY, 2, 2, st, m, "unplanned", code, mach, {"PKG-FILM-TRACK": "Bagger stopped: film off-track", "PKG-SEAL-JAW": "Bagger stopped: seal jaw fault", "FEED-STARVE": "Product feeder starved"}[code])
add_ev(YDAY, 2, 2, ys(2, 0, 0), 46, "changeover", "CO-ALLERGEN-IN", "L2-VFFS-01", "BBQ -> Cheddar (milk added); planned 20 min; film change and jaw setup by temp crew")
add_ev(YDAY, 2, 2, ys(2, 4, 50), 25, "changeover", "CO-SKU", "L2-VFFS-01", "Cheddar -> Party Mix; planned 20 min")
add_ev(YDAY, 3, 1, ys(1, 5, 0), 20, "unplanned", "WGH-ERR", "L3-WGH-01", "Weigher bucket fault")
add_ev(YDAY, 3, 2, ys(2, 0, 0), 88, "changeover", "CO-ALLERGEN-WASH", "L3-SUP-01", "Peanut -> tree nut: full allergen washdown, swab verified")
add_ev(YDAY, 3, 2, ys(2, 6, 10), 25, "unplanned", "LBL-FAULT", "L3-LBL-01", "Labeler misfeed")
add_ev(YDAY, 4, 1, ys(1, 5, 30), 18, "unplanned", "SEAL-REJ-CLEAR", "L4-HFFS-01", "Clearing seal-reject jams")
add_ev(YDAY, 4, 1, ys(1, 8, 5), 14, "unplanned", "SEAL-REJ-CLEAR", "L4-HFFS-01", "Clearing seal-reject jams")
add_ev(YDAY, 4, 2, ys(2, 0, 0), 70, "changeover", "CO-ALLERGEN-IN", "L4-HFFS-01", "Pretzel -> Cheese crackers (milk added)")
add_ev(YDAY, 4, 2, ys(2, 3, 0), 16, "unplanned", "SEAL-REJ-CLEAR", "L4-HFFS-01", "Clearing seal-reject jams")
add_ev(YDAY, 4, 2, ys(2, 6, 40), 12, "unplanned", "CASE-JAM", "L4-CPK-01", "Case packer jam")

# hourly output yesterday (L2 shows the 2nd-shift rate drop)
def hourly(day, l, shifts):
    rows = []
    for sh, s in enumerate(shifts, 1):
        hrs = 10; base = np.ones(hrs)
        if l == 2 and sh == 2: base = np.array([0.35, 1.05, 0.95, 0.75, 0.70, 0.75, 0.70, 0.80, 0.85, 0.75])
        if l == 2 and sh == 1: base = np.array([1.0, 1.02, 1.0, 1.0, 0.8, 1.02, 1.0, 0.85, 1.0, 0.9])
        if l == 4 and sh == 1: base = np.array([1.0, 1.0, 1.0, 1.0, 0.95, 0.9, 0.9, 0.95, 0.85, 0.9])
        w = base / base.sum(); g = np.floor(w * s["gross"]).astype(int); g[-1] += s["gross"] - g.sum()
        for k in range(hrs):
            rows.append((day.isoformat(), l, SHIFT_START[sh] + k, int(g[k]), int(round(STD_RATE[l] * 60 * (0.95 if k < 9 else 0.5)))))
    return rows
for l, shifts in Y.items():
    mes.executemany("INSERT INTO hourly_output VALUES (?,?,?,?,?)", hourly(YDAY, l, shifts))

# equipment settings: L4 seal temperature unchanged since November despite yesterday's film lot change
mes.executemany("INSERT INTO equipment_settings VALUES (?,?,?,?,?,?,?)", [
    (4, "L4-HFFS-01", "seal_jaw_temp", 168, "C", "2026-11-03 06:10", "Maintenance"), (4, "L4-HFFS-01", "seal_dwell", 0.42, "s", "2026-11-03 06:10", "Maintenance"),
    (4, "L4-HFFS-01", "seal_pressure", 3.2, "bar", "2026-11-03 06:10", "Maintenance"),
    (2, "L2-VFFS-01", "film_tension", 14.5, "N", "2026-12-10 05:40", "Maintenance"), (2, "L2-VFFS-01", "seal_jaw_temp", 152, "C", "2026-11-20 06:00", "Maintenance")])

# ------------------------------------------------------------------ 90-day history
base_oee = {1: 0.865, 2: 0.80, 3: 0.85, 4: 0.875}
base_q = {1: 0.987, 2: 0.984, 3: 0.985, 4: 0.986}
# L2 bagger: recurring film-tracking failures and the interventions that did not hold
l2_fail_days = [D(2026, 9, 22), D(2026, 9, 29), D(2026, 10, 6), D(2026, 10, 13), D(2026, 10, 20), D(2026, 10, 29), D(2026, 11, 9),
                D(2026, 11, 16), D(2026, 11, 20), D(2026, 12, 1), D(2026, 12, 3), D(2026, 12, 8), D(2026, 12, 10)]
interventions = {D(2026, 10, 6): "Adjusted film tension and re-centered film roll", D(2026, 10, 20): "Replaced film drive belt",
                 D(2026, 11, 20): "Replaced seal jaw heater cartridge", D(2026, 12, 10): "Cleaned film-edge sensor; re-tensioned film"}
mwo_n = 4100
schedule_skus = {1: [["G-HON12"], ["G-ALM12"]], 2: [["S-BBQ8"], ["S-CHD8", "S-PTY10"]], 3: [["T-CLS10"], ["T-TRP10"]], 4: [["P-PRZ6"], ["P-CRK6"]]}
alt_skus = {1: [["G-PL16"], ["G-HON12"]], 2: [["S-PTY10"], ["S-BBQ8"]], 3: [["T-PL14"], ["T-CLS10"]], 4: [["P-PL6"], ["P-PRZ6"]]}
for day in PROD_DAYS:
    if day == YDAY: continue
    for l in LINES:
        fail = l == 2 and day in l2_fail_days
        skus = schedule_skus[l] if day.toordinal() % 2 == 0 else alt_skus[l]
        for sh in (1, 2):
            ideal = STD_RATE[l] * PPT_SHIFT
            plan_good = int(round(ideal * TARGET_OEE[l] * rng.uniform(0.98, 1.02) / 100) * 100)
            q = min(0.995, base_q[l] + rng.normal(0, 0.003))
            pco = {1: 40, 2: 20, 3: 42, 4: 35}[l] if sh == 2 else 0
            aco = pco + (int(rng.randint(0, 9)) if pco else 0)
            unpl = int(max(0, rng.normal({1: 14, 2: 22, 3: 20, 4: 18}[l], 6)))
            events = []
            if fail:
                n = int(rng.randint(2, 4)); mins = [int(rng.randint(12, 26)) for _ in range(n)]
                unpl += sum(mins); events = mins
            run = PPT_SHIFT - unpl - aco
            target_oee = base_oee[l] * rng.uniform(0.97, 1.03) * (0.86 if fail else 1.0)
            perf = min(0.98, target_oee / ((run / PPT_SHIFT) * q))
            gross = int(STD_RATE[l] * run * perf); good = int(gross * q); rej = gross - good
            rework = int(rej * (0.12 if l in (2, 4) else 0)); scrap = rej - rework
            s = dict(sku=skus[sh - 1], plan=[plan_good // len(skus[sh - 1])] * len(skus[sh - 1]), good=good, rej=rej, unpl=unpl, pco=pco, aco=aco, run=run, gross=gross,
                     scrap=scrap, rework=rework)
            s["plan"][-1] = plan_good - sum(s["plan"][:-1])
            planned_hrs = CREW[l] * 10
            ot = round(max(0, rng.normal(5, 2) + (8 if fail else 0)), 1)
            absn = int(rng.rand() < 0.18)
            put_shift(day, l, sh, s, labor=(planned_hrs, planned_hrs + ot - (5 if absn else 0) + (5 if absn and rng.rand() < .5 else 0), ot, 0, absn,
                                           QUAL_REQ[l] - (1 if absn and rng.rand() < 0.3 else 0)))
            # minor events
            rest = unpl - sum(events); t0 = ys(sh, 1)
            if rest > 0:
                add_ev(day, l, sh, t0 + int(rng.randint(0, 400)), rest, "unplanned", ["CONV-JAM", "WGH-ERR", "LBL-FAULT", "CASE-JAM"][l - 1],
                       {1: "L1-VFFS-01", 2: "L2-WGH-01", 3: "L3-WGH-01", 4: "L4-CPK-01"}[l], "Minor stoppage")
            for m in events:
                add_ev(day, l, sh, t0 + int(rng.randint(0, 500)), m, "unplanned", "PKG-FILM-TRACK", "L2-VFFS-01", "Bagger stopped: film off-track")
            if pco: add_ev(day, l, sh, ys(sh, 0), aco, "changeover", "CO-SKU", f"L{l}-VFFS-01", "Scheduled changeover")
            # QMS batches (one per shift in history)
            qms.execute("INSERT INTO batches VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (f"B{day:%m%d}{l}{sh}0", day.isoformat(), l, sh, s["sku"][0], hhmm(day, ys(sh, 0)), gross, rej, scrap, rework,
                         int(rej * 0.3), int(rej * 0.4), rej - int(rej * 0.3) - int(rej * 0.4), f"ING-{day:%m%d}{l}",
                         "FL-26-1142" if l == 4 else f"PK-{day:%m}{l}", 0, "released"))
        if fail:
            mwo_n += 1
            tot = sum(r[4] for r in ev if r[0] == day.isoformat() and r[1] == 2 and r[6] == "PKG-FILM-TRACK")
            mnt.execute("INSERT INTO work_orders VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (f"MWO-{mwo_n}", "L2-VFFS-01", day.isoformat(), "corrective", "PKG-FILM-TRACK", "Film tracking fault; bagger stops", tot, 30,
                         interventions.get(day, "Reset film and restarted"), int(day in interventions), day.isoformat()))
    # PM work orders (routine)
    if day.weekday() == 4:
        for m in ("L1-VFFS-01", "L3-SUP-01", "L4-HFFS-01"):
            mwo_n += 1
            mnt.execute("INSERT INTO work_orders VALUES (?,?,?,?,?,?,?,?,?,?,?)", (f"MWO-{mwo_n}", m, day.isoformat(), "preventive", None, "Weekly PM", 0, 60, "Completed", 0, day.isoformat()))
# yesterday's L2 corrective work order
mwo_n += 1
mnt.execute("INSERT INTO work_orders VALUES (?,?,?,?,?,?,?,?,?,?,?)", (f"MWO-{mwo_n}", "L2-VFFS-01", YDAY.isoformat(), "corrective", "PKG-FILM-TRACK",
            "Repeated film tracking and seal jaw stops; open pending root cause", 136, 90, "Temporary reset each stop; root cause not identified", 0, None))
mnt.executemany("INSERT INTO pm_schedule VALUES (?,?,?,?,?)", [
    ("L2-VFFS-01", "Inspect film drive rollers, edge sensor alignment and dancer arm; replace worn rollers", TODAY.isoformat(), 75, "Before first shift (04:30-05:45)"),
    ("L3-WGH-01", "Weigher bucket inspection", D(2026, 12, 17).isoformat(), 45, "Sanitation window")])
mes.executemany("INSERT INTO downtime_events VALUES (?,?,?,?,?,?,?,?,?)", ev)

# yesterday QMS batches: hourly batches, L4 film lot change at 10:40 on shift 1
def ybatches(l, shifts):
    rows, insp = [], []
    for sh, s in enumerate(shifts, 1):
        sku_list = s["sku"]
        n = 5
        gw = np.full(n, s["gross"] // n); gw[-1] += s["gross"] - gw.sum()
        if l == 4:
            # batch order: S1 batches 1-2 before 10:40 (old lot), rest new lot
            rate = np.array([0.010, 0.011, 0.150, 0.155, 0.160]) if sh == 1 else np.array([0.118, 0.120, 0.122, 0.121, 0.122])
        else:
            rate = np.full(n, s["rej"] / s["gross"])
        rj = np.floor(gw * rate).astype(int); rj[-1] += s["rej"] - rj.sum()
        sc = np.floor(rj * s["scrap"] / s["rej"]).astype(int); sc[-1] += s["scrap"] - sc.sum()
        for k in range(n):
            bid = f"B1214{l}{sh}{k}"
            sku = sku_list[0] if (len(sku_list) == 1 or k < 3) else sku_list[1]
            start = ys(sh, k * 2)
            new_lot = l == 4 and (sh == 2 or k >= 2)
            seal = int(rj[k] * (0.78 if new_lot else 0.25)); pkg = int(rj[k] * (0.15 if new_lot else 0.35))
            hold = int(new_lot)
            rows.append((bid, YDAY.isoformat(), l, sh, sku, hhmm(YDAY, start), int(gw[k]), int(rj[k]), int(sc[k]), int(rj[k] - sc[k]), seal, pkg, int(rj[k]) - seal - pkg,
                         f"ING-1214{l}", ("FL-26-1187" if new_lot else "FL-26-1142") if l == 4 else f"PK-12{l}", hold, "on hold" if hold else "released"))
            insp.append((bid, "seal_integrity", 60, int(round(60 * (0.11 if new_lot else 0.01))), "fail" if new_lot else "pass"))
    return rows, insp
for l, shifts in Y.items():
    rows, insp = ybatches(l, shifts)
    qms.executemany("INSERT INTO batches VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    qms.executemany("INSERT INTO inspections VALUES (?,?,?,?,?)", insp)
held = qms.execute("SELECT sku, SUM(gross_qty - rejected_qty) FROM batches WHERE date=? AND hold=1 GROUP BY sku", (YDAY.isoformat(),)).fetchall()
for k, (sku, q) in enumerate(held):
    qms.execute("INSERT INTO holds VALUES (?,?,?,?,?,?,?)", (f"QH-{771 + k}", YDAY.isoformat(), 4, sku, q,
                "Seal integrity failures after film lot FL-26-1187; pending investigation and release testing", "open"))

# ------------------------------------------------------------------ labor roster and qualifications
ops, oid = [], 0
for l in LINES:
    for sh in (1, 2):
        for k in range(CREW[l]):
            oid += 1
            cert = int(k < QUAL_REQ[l] + (1 if l in (1, 3) else 0))
            ops.append((f"OP-{oid:03d}", l, sh, cert, "certified" if cert else ("in training" if k == QUAL_REQ[l] + 1 else "line operator"), "employee"))
lms.executemany("INSERT INTO operators VALUES (?,?,?,?,?,?)", ops)
# today's roster: L2 shift 2 again short two certified bagger operators (one on leave, one absent); L1 and L3 shift 1 have a spare certified operator
roster = []
for o in ops:
    status = "scheduled"
    if o[1] == 2 and o[2] == 2 and o[3] == 1 and o[0] in ("OP-047", "OP-048"): status = "absent"
    roster.append((o[0], o[1], o[2], status))
lms.executemany("INSERT INTO roster_today VALUES (?,?,?,?)", roster)

# ------------------------------------------------------------------ today's schedule (112,000 good units) and tomorrow's
sched = [(1, 1, 1, "G-HON12", 15000, 0, "none"), (1, 2, 1, "G-ALM12", 14000, 80, "allergen in"),
         (2, 1, 1, "S-BBQ8", 8000, 0, "none"), (2, 1, 2, "S-PTY10", 9500, 20, "allergen in"), (2, 2, 1, "S-CHD8", 9500, 20, "sku"), (2, 2, 2, "S-BBQ8", 6000, 45, "allergen out (washdown)"),
         (3, 1, 1, "T-CLS10", 13000, 0, "none"), (3, 2, 1, "T-TRP10", 13000, 85, "allergen washdown"),
         (4, 1, 1, "P-PRZ6", 12000, 0, "none"), (4, 2, 1, "P-CRK6", 8000, 70, "allergen in"), (4, 2, 2, "P-PL6", 4000, 25, "sku")]
assert sum(r[4] for r in sched) == 112000
mes.executemany("INSERT INTO schedule VALUES (?,?,?,?,?,?,?,?)", [(TODAY.isoformat(), *r) for r in sched])
sched_tm = [(1, 1, 1, "G-ALM12", 14000, 0, "none"), (1, 2, 1, "G-HON12", 14000, 60, "allergen out (washdown)"),
            (2, 1, 1, "S-BBQ8", 16000, 0, "none"), (2, 2, 1, "S-CHD8", 15000, 20, "allergen in"),
            (3, 1, 1, "T-TRP10", 12000, 0, "none"), (3, 2, 1, "T-CLS10", 12000, 85, "allergen washdown"),
            (4, 1, 1, "P-PRZ6", 10000, 0, "none"), (4, 2, 1, "P-CRK6", 10000, 70, "allergen in")]
mes.executemany("INSERT INTO schedule VALUES (?,?,?,?,?,?,?,?)", [(TMRW.isoformat(), *r) for r in sched_tm])

# ------------------------------------------------------------------ inventory: on hand, consumption, receipts, finished goods
onhand = {"RM-OAT": 26000, "RM-ALM": 7100, "RM-PNT": 14000, "RM-PRZ": 16000, "RM-CRK": 12500, "RM-SEA": 2400, "RM-FRT": 5200,
          "PK-BAG12": 61000, "PK-BAG8": 70000, "PK-SUP10": 52000, "PK-POUCH6": 18500, "PK-CASE": 9000}
for it, q in onhand.items():
    inv.execute("INSERT INTO on_hand VALUES (?,?,?,?)", (it, f"{it}-L1", q, "available"))
inv.execute("INSERT INTO on_hand VALUES (?,?,?,?)", ("PK-POUCH6", "FL-26-1187", 31000, "available - under investigation"))
inv.execute("INSERT INTO on_hand VALUES (?,?,?,?)", ("PK-POUCH6", "FL-26-1142", 7200, "available"))
inv.executemany("INSERT INTO expected_receipts VALUES (?,?,?,?,?,?,?,?)", [
    ("PO-77812", "RM-ALM", "Delmarva Nut Co.", 9000, TMRW.isoformat(), "2026-12-18", "delayed", "Supplier advised 2026-12-14 17:20: roasting line outage; ship date moved to Friday"),
    ("PO-77820", "PK-SUP10", "Bayline Pouch", 40000, "2026-12-17", "2026-12-17", "confirmed", ""),
    ("PO-77826", "RM-OAT", "Shenandoah Mills", 30000, TMRW.isoformat(), TMRW.isoformat(), "confirmed", ""),
    ("PO-77831", "PK-POUCH6", "Atlantic Flexpack", 60000, "2026-12-18", "2026-12-18", "confirmed", "Lot to be confirmed")])
# standard vs actual consumption yesterday (actual includes scrapped product and film)
bomd = {}
for s, it, q in bom: bomd.setdefault(s, []).append((it, q))
wo = mes.execute("SELECT line, sku, gross_qty, good_qty FROM work_orders WHERE date=?", (YDAY.isoformat(),)).fetchall()
for l, sku, gross, good in wo:
    for it, q in bomd[sku]:
        inv.execute("INSERT INTO consumption VALUES (?,?,?,?,?)", (YDAY.isoformat(), l, it, round(good * q, 1), round(gross * q * (1.01 if l == 4 and it == 'PK-POUCH6' else 1.0), 1)))
fg = {"G-HON12": 9200, "G-ALM12": 6100, "G-PL16": 4400, "S-BBQ8": 8800, "S-CHD8": 2100, "S-PTY10": 1900, "T-CLS10": 7400, "T-TRP10": 3100,
      "T-PL14": 5200, "P-PRZ6": 4100, "P-CRK6": 3300, "P-PL6": 5600}
holdq = dict(held)
inv.executemany("INSERT INTO fg_inventory VALUES (?,?,?)", [(s, q + holdq.get(s, 0), holdq.get(s, 0)) for s, q in fg.items()])

# ------------------------------------------------------------------ ERP orders
ol = []
po_n = 5200
# yesterday's due orders: 43 lines, 40 completed on time
for k in range(43):
    po_n += 1; sku = list(SKUS)[k % 12]; cust = customers[k % 5][0]
    ok = k not in (5, 17, 29)
    ol.append((f"PO-{po_n}", cust, sku, int(rng.randint(8, 40)) * 100, SKUS[sku][3], (YDAY + dt.timedelta(days=2)).isoformat(), YDAY.isoformat(),
               "A" if k % 4 == 0 else "B", "complete" if ok else "late", YDAY.isoformat() if ok else None))
# open orders: today and tomorrow production due; four are exposed by yesterday's shortfall and the L4 hold
open_orders = [
    ("PO-88412", "C200", "S-PTY10", 16000, TODAY, TMRW, "A"), ("PO-88437", "C300", "S-CHD8", 12000, TODAY, TMRW, "A"),
    ("PO-88455", "C100", "P-CRK6", 11000, TODAY, TMRW, "A"), ("PO-88461", "C400", "T-TRP10", 12000, TMRW, D(2026, 12, 17), "A"),
    ("PO-88470", "C500", "S-BBQ8", 9000, TODAY, D(2026, 12, 17), "B"), ("PO-88471", "C100", "G-HON12", 18000, TODAY, D(2026, 12, 17), "B"),
    ("PO-88476", "C200", "G-ALM12", 15000, TODAY, D(2026, 12, 17), "B"), ("PO-88480", "C400", "T-CLS10", 14000, TODAY, D(2026, 12, 17), "B"),
    ("PO-88483", "C300", "P-PRZ6", 9000, TODAY, D(2026, 12, 17), "B"), ("PO-88490", "C500", "P-PL6", 6000, TODAY, D(2026, 12, 18), "C"),
    ("PO-88492", "C100", "S-BBQ8", 4500, TODAY, D(2026, 12, 18), "C"), ("PO-88495", "C200", "G-ALM12", 9000, TMRW, D(2026, 12, 18), "B"),
    ("PO-88498", "C400", "G-HON12", 6000, D(2026, 12, 17), D(2026, 12, 19), "C")]
for po, c, sku, q, due, deliv, pri in open_orders:
    ol.append((po, c, sku, q, SKUS[sku][3], deliv.isoformat(), due.isoformat(), pri, "open", None))
erp.executemany("INSERT INTO order_lines VALUES (?,?,?,?,?,?,?,?,?,?)", ol)

# ------------------------------------------------------------------ finance: budgets
for day in PROD_DAYS + [TODAY]:
    fin.execute("INSERT INTO daily_budget VALUES (?,?,?,?,?,?,?,?,?)", (day.isoformat(), 1240, 40, 1200 * REG_RATE + 40 * OT_RATE, 0.018, 120, 0.98, 0.98, 61500))

for c in (mes, lms, qms, inv, fin, mnt, erp): c.commit(); c.close()
print("seeded", OUT, len(PROD_DAYS), "production days")
