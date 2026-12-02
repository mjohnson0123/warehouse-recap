"""Seeded mock data for the Warehouse Recap demo (fictional brand: Northpeak Outfitters, Hagerstown DC).

Builds northpeak.db (SQLite) shaped like the tables a WMS, labor system, multi-carrier parcel system,
carrier invoice feed and dock scheduler would expose. Deterministic: same seed, same data, every run.
All rates, surcharges, caps and carrier names below are MOCK contract values for the demo.
"""
import sqlite3, os, sys, datetime as dt
import numpy as np

SEED = 20261203
rng = np.random.RandomState(SEED)
D = dt.date
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "northpeak.db")

LOOKBACK = D(2026, 12, 2)          # Wednesday reviewed in the briefing
TODAY = D(2026, 12, 3)             # briefing day
BASELINE = [D(2026, 11, 4), D(2026, 11, 11), D(2026, 11, 18), D(2026, 11, 25)]
INVOICE_WEEK = [D(2026, 11, 22) + dt.timedelta(days=i) for i in range(7)]
SCAN_GAP_DAYS = [D(2026, 11, 30), D(2026, 12, 1)]

# ---------------------------------------------------------------- mock contract
# service: (carrier, base $, $/lb, zone factor, transit days, tier)
SERVICES = {
    "UPS Ground":        ("UPS",   4.90, 0.30, 0.060, 4, "ground"),
    "UPS Ground Saver":  ("UPS",   4.30, 0.70, 0.055, 4, "ground"),
    "UPS 2nd Day Air":   ("UPS",  11.40, 0.62, 0.070, 2, "2day"),
    "UPS Next Day Air":  ("UPS",  19.80, 0.95, 0.080, 1, "1day"),
    "FedEx Home Delivery": ("FedEx", 5.15, 0.29, 0.045, 4, "ground"),
    "FedEx 2Day":        ("FedEx", 11.60, 0.60, 0.060, 2, "2day"),
    "USPS Ground Advantage": ("USPS", 4.20, 1.35, 0.070, 4, "ground"),
    "USPS Priority Mail":    ("USPS", 7.10, 0.85, 0.070, 2, "2day"),
}
RESI = {"UPS Ground": 2.40, "UPS 2nd Day Air": 2.40, "UPS Next Day Air": 2.40, "FedEx Home Delivery": 2.30, "FedEx 2Day": 2.30}
# peak demand surcharge per package: (Oct 25 - Nov 21, Nov 22 - Dec 26)
PEAK = {"UPS Ground": (0.60, 2.05), "UPS Ground Saver": (0.60, 2.05), "UPS 2nd Day Air": (1.40, 4.10),
        "UPS Next Day Air": (1.40, 4.10), "FedEx Home Delivery": (0.55, 1.95), "FedEx 2Day": (1.30, 3.90),
        "USPS Ground Advantage": (0.35, 0.85), "USPS Priority Mail": (0.60, 1.20)}
DIM_DIVISOR = 139
CARTONS = {"MAILER": (0, 0, 0), "S12x10x4": (12, 10, 4), "M13x8x5": (13, 8, 5), "L16x12x6": (16, 12, 6), "XL22x14x10": (22, 14, 10)}
ALLOCATION = {"UPS": 28000, "FedEx": 18000}       # mock peak daily allocation caps
LOADED_WAGE = 24.50                                 # mock loaded labor $/hr
STD_UPH = 155

def peak_period(d): return 1 if d >= D(2026, 11, 22) else 0

def rate(svc, zone, wt):
    _, base, per_lb, zf, _, _ = SERVICES[svc]
    return np.round((base + per_lb * wt) * (1 + zf * (zone - 2)), 2)

def ts(d, hours):  # hours float -> ISO strings
    base = dt.datetime.combine(d, dt.time())
    return [(base + dt.timedelta(seconds=float(h) * 3600)).strftime("%Y-%m-%d %H:%M:%S") for h in hours]

# ---------------------------------------------------------------- packages
def gen_packages(d, n, expedite=(0.07, 0.03), xl_share=0.18, pinned_share=0.12, ids=None):
    pz = rng.choice(["A", "B", "C"], size=n, p=[0.52, 0.24, 0.24])
    zone = rng.choice([2, 3, 4, 5, 6, 7, 8], size=n, p=[0.06, 0.14, 0.20, 0.22, 0.17, 0.12, 0.09])
    actual = np.where(pz == "A", rng.lognormal(np.log(1.3), 0.35, n),
              np.where(pz == "B", rng.lognormal(np.log(3.5), 0.20, n), rng.lognormal(np.log(8.5), 0.30, n)))
    actual = np.round(actual, 2)
    carton = np.where(pz == "A", np.where(rng.rand(n) < 0.85, "MAILER", "S12x10x4"),
              np.where(pz == "B", "M13x8x5", np.where(rng.rand(n) < xl_share, "XL22x14x10", "L16x12x6")))
    dims = np.array([CARTONS[c] for c in carton])
    dimwt = np.round(dims.prod(axis=1) / DIM_DIVISOR, 2)
    billed = np.ceil(np.maximum(actual, dimwt))
    resi = rng.rand(n) < 0.86
    u = rng.rand(n)
    tier = np.where(u < expedite[1], "1day", np.where(u < expedite[1] + expedite[0], "2day", "ground"))
    p = peak_period(d)
    ground_opts = ["UPS Ground", "UPS Ground Saver", "FedEx Home Delivery", "USPS Ground Advantage"]
    def cost_of(svc, i):
        return rate(svc, zone[i], billed[i]) + (RESI.get(svc, 0) if resi[i] else 0) + PEAK[svc][p]
    svc, cost, alt_svc, alt_cost = [], [], [], []
    for i in range(n):
        if tier[i] == "1day":
            s = "UPS Next Day Air"; opts = [s]
        elif tier[i] == "2day":
            opts = ["UPS 2nd Day Air", "FedEx 2Day", "USPS Priority Mail"] if billed[i] <= 10 else ["UPS 2nd Day Air", "FedEx 2Day"]
            s = min(opts, key=lambda o: cost_of(o, i))
        else:
            opts = [o for o in ground_opts if not (o == "USPS Ground Advantage" and billed[i] > 20)]
            if not resi[i]:
                opts = [o for o in opts if o != "UPS Ground Saver"]
            costs = {o: cost_of(o, i) for o in opts}
            if pz[i] == "A" and rng.rand() < pinned_share:
                s = "UPS Ground"                                   # pinned rate-shop rule (apparel -> UPS Ground)
            else:
                # rate shop with carrier balancing: cheapest, but cap USPS share for heavy parcels
                s = min(costs, key=costs.get)
        c = cost_of(s, i)
        best = min(opts, key=lambda o: cost_of(o, i))
        svc.append(s); cost.append(round(float(c), 2)); alt_svc.append(best); alt_cost.append(round(float(cost_of(best, i)), 2))
    svc = np.array(svc)
    carrier = np.array([SERVICES[s][0] for s in svc])
    peak = np.array([PEAK[s][p] for s in svc])
    resi_fee = np.array([RESI.get(s, 0) if resi[i] else 0 for i, s in enumerate(svc)])
    label_h = np.sort(rng.uniform(5.0, 21.5, n))
    return dict(pkg_id=ids if ids is not None else [f"{d:%m%d}-{i:06d}" for i in range(n)], ship_date=[d.isoformat()] * n,
                prod_zone=pz, carrier=carrier, service=svc, dest_zone=zone, actual_wt=actual, carton=carton,
                dim_wt=dimwt, billed_wt=billed, residential=resi.astype(int), base_cost=np.round(np.array(cost) - peak - resi_fee, 2),
                resi_fee=resi_fee, peak_fee=peak, label_cost=np.array(cost), alt_service=np.array(alt_svc),
                alt_cost=np.array(alt_cost), label_h=label_h)

PULLS = {"UPS": [13.0, 17.0, 20.5], "FedEx": [15.5, 19.5], "USPS": [18.0]}

def scans(pk, d, missed=None):
    """first carrier scan = next scheduled pull after label + travel to hub."""
    first = []
    for car, h in zip(pk["carrier"], pk["label_h"]):
        pulls = [x for x in PULLS[car] if x >= h + 0.75] or [PULLS[car][-1] + 24]
        first.append(pulls[0] + 1.2)
    first = np.array(first)
    return first

def main():
    if os.path.exists(OUT): os.remove(OUT)
    db = sqlite3.connect(OUT); c = db.cursor()
    c.executescript(open(os.path.join(os.path.dirname(__file__), "schema.sql")).read())

    # ---------------- reference
    c.executemany("INSERT INTO targets VALUES (?,?,?)", [
        ("on_time_ship_pct", 98.0, "Ship-by-promise target"), ("std_uph", STD_UPH, "Site standard units per direct labor hour"),
        ("mis_ship_pct_max", 0.25, "Mis-ship ceiling"), ("dock_to_stock_hrs", 24, "Receipt to putaway"),
        ("loaded_wage", LOADED_WAGE, "Mock loaded labor $/hr"), ("rate_shop_leak_alert", 1000, "Daily $ that triggers a rate-shop review"),
        ("stockout_alert", 100, "Daily zone stockouts that trigger a replenishment review"),
        ("order_cutoff_hour", 14, "Orders before this hour ship same day")])
    c.executemany("INSERT INTO carrier_allocations VALUES (?,?,?,?)",
                  [(k, v, "2026-11-22", "2026-12-26") for k, v in ALLOCATION.items()])
    c.executemany("INSERT INTO rate_card VALUES (?,?,?,?,?,?,?)",
                  [(s, *v) for s, v in SERVICES.items()])

    # ---------------- packages (history + look-back day)
    volumes = {D(2026, 11, 4): 34800, D(2026, 11, 11): 36900, D(2026, 11, 18): 39400, D(2026, 11, 25): 44100,
               D(2026, 11, 22): 21500, D(2026, 11, 23): 41200, D(2026, 11, 24): 42600, D(2026, 11, 26): 18400,
               D(2026, 11, 27): 39800, D(2026, 11, 28): 33700, D(2026, 11, 30): 51000, D(2026, 12, 1): 47500}
    cols = ["pkg_id", "ship_date", "prod_zone", "carrier", "service", "dest_zone", "actual_wt", "carton", "dim_wt", "billed_wt",
            "residential", "base_cost", "resi_fee", "peak_fee", "label_cost", "alt_service", "alt_cost", "label_created_at", "first_scan_at", "order_id"]

    def insert(pk, d, first, order_ids=None):
        n = len(pk["pkg_id"])
        lab = ts(d, pk["label_h"]); fs = [None if np.isnan(f) else s for f, s in zip(first, ts(d, np.nan_to_num(first)))]
        rows = zip(pk["pkg_id"], pk["ship_date"], pk["prod_zone"], pk["carrier"], pk["service"], pk["dest_zone"].tolist(),
                   pk["actual_wt"].tolist(), pk["carton"], pk["dim_wt"].tolist(), pk["billed_wt"].tolist(), pk["residential"].tolist(),
                   pk["base_cost"].tolist(), pk["resi_fee"].tolist(), pk["peak_fee"].tolist(), pk["label_cost"].tolist(),
                   pk["alt_service"], pk["alt_cost"].tolist(), lab, fs, order_ids or [None] * n)
        c.executemany(f"INSERT INTO packages ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", rows)

    for d, n in sorted(volumes.items()):
        pk = gen_packages(d, n)
        first = scans(pk, d)
        if d in SCAN_GAP_DAYS:   # USPS packages labeled but never scanned by the carrier
            idx = np.where(pk["carrier"] == "USPS")[0]
            k = {D(2026, 11, 30): 131, D(2026, 12, 1): 81}[d]
            first[rng.choice(idx, k, replace=False)] = np.nan
        insert(pk, d, first)
        print(d, n, "packages")

    # ---------------- orders for the look-back day and today
    # open at Dec 2 00:00: 5,508 (created Dec 1 after cutoff, due Dec 2)
    # created Dec 2: 48,612 (30,120 before the 2 PM cutoff -> due Dec 2; 18,492 after -> due Dec 3)
    n_open, n_pre, n_post = 5508, 30120, 18492
    def orders_block(prefix, n, d, h0, h1, ship_by):
        hrs = np.sort(rng.uniform(h0, h1, n))
        z = rng.choice(["A", "B", "C"], size=n, p=[0.52, 0.24, 0.24])
        units = 1 + rng.poisson(1.43, n)
        return [f"{prefix}{i:06d}" for i in range(n)], ts(d, hrs), z, units, [ship_by.isoformat()] * n
    blocks = [orders_block("N01", n_open, D(2026, 12, 1), 14, 24, LOOKBACK),
              orders_block("N02P", n_pre, LOOKBACK, 0, 14, LOOKBACK),
              orders_block("N02L", n_post, LOOKBACK, 14, 24, TODAY)]
    ids = sum([b[0] for b in blocks], []); created = sum([b[1] for b in blocks], [])
    zones = np.concatenate([b[2] for b in blocks]); units = np.concatenate([b[3] for b in blocks]); due = sum([b[4] for b in blocks], [])
    due_today = np.array([x == LOOKBACK.isoformat() for x in due])
    # 1,283 due orders miss (skewed to Zone C); 11,835 next-day orders ship early
    due_idx = np.where(due_today)[0]
    wC = np.where(zones[due_idx] == "C", 6.0, 1.0); wC /= wC.sum()
    missed = set(rng.choice(due_idx, 1283, replace=False, p=wC).tolist())
    post_idx = np.where(~due_today)[0]
    early = set(post_idx[:11835].tolist())
    shipped_mask = np.array([(i in early) or (due_today[i] and i not in missed) for i in range(len(ids))])
    ship_ids = [ids[i] for i in np.where(shipped_mask)[0]]
    n_ship = len(ship_ids)
    pk = gen_packages(LOOKBACK, n_ship, expedite=(0.085, 0.038), xl_share=0.30, ids=[f"P{i:07d}" for i in range(n_ship)])
    pk["prod_zone"] = zones[shipped_mask]
    first = scans(pk, LOOKBACK)
    ups_last = np.where((pk["carrier"] == "UPS") & (pk["label_h"] >= 16.25))[0][-1850:]  # third UPS pull no-show
    first[ups_last] = np.nan
    insert(pk, LOOKBACK, first, ship_ids)
    ship_time = dict(zip(ship_ids, ts(LOOKBACK, pk["label_h"])))
    c.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?)",
                  [(ids[i], created[i], due[i], zones[i], int(units[i]), ship_time.get(ids[i]), "shipped" if ids[i] in ship_time else "open")
                   for i in range(len(ids))])
    # today's overnight drop (midnight - 5 AM), all due today
    o_ids, o_cr, o_z, o_u, o_due = orders_block("N03", 6410, TODAY, 0, 5, TODAY)
    c.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?)",
                  [(o_ids[i], o_cr[i], o_due[i], o_z[i], int(o_u[i]), None, "open") for i in range(len(o_ids))])
    print("orders done", len(ids) + 6410)

    # ---------------- pickups
    rows = []
    for d in [LOOKBACK]:
        for car, pulls in PULLS.items():
            for k, h in enumerate(pulls):
                missed_pull = car == "UPS" and k == 2
                rows.append((d.isoformat(), car, k + 1, f"{int(h):02d}:{int((h % 1) * 60):02d}", None if missed_pull else f"{int(h):02d}:{int((h % 1) * 60) + 6:02d}",
                             "missed" if missed_pull else "on_time"))
    for car, pulls in PULLS.items():   # today's scheduled pulls
        for k, h in enumerate(pulls):
            rows.append((TODAY.isoformat(), car, k + 1, f"{int(h):02d}:{int((h % 1) * 60):02d}", None, "scheduled"))
    c.executemany("INSERT INTO carrier_pickups VALUES (?,?,?,?,?,?)", rows)

    # ---------------- labor (LMS) from shipped units
    zu = dict(c.execute("SELECT zone, SUM(units) FROM orders WHERE substr(shipped_at,1,10)=? GROUP BY zone", (LOOKBACK.isoformat(),)).fetchall())
    uph = {"A": 158, "B": 151, "C": 118}
    lab = [(LOOKBACK.isoformat(), "Pick & pack", z, round(zu[z] / STD_UPH, 1), round(zu[z] / uph[z], 1), zu[z]) for z in "ABC"]
    lab += [(LOOKBACK.isoformat(), "Replenishment", "All", 64.0, 48.0, None),
            (LOOKBACK.isoformat(), "Receiving", "All", 96.0, 104.0, None),
            (LOOKBACK.isoformat(), "Shipping & load", "All", 72.0, 75.0, None)]
    c.executemany("INSERT INTO labor_hours VALUES (?,?,?,?,?,?)", lab)
    c.executemany("INSERT INTO labor_plan VALUES (?,?,?)", [(TODAY.isoformat(), "Pick & pack", 820.0), (TODAY.isoformat(), "Replenishment", 64.0),
                                                           (TODAY.isoformat(), "Receiving", 96.0), (TODAY.isoformat(), "Shipping & load", 76.0)])

    # ---------------- pick-face stockouts (Zone C replenishment falls behind in the afternoon)
    per_hour = {"C": [1, 2, 3, 4, 5, 6, 9, 38, 52, 61, 47, 12, 6, 4, 3, 2], "A": [0, 1, 1, 2, 2, 2, 3, 4, 3, 3, 2, 2, 1, 1, 0, 0],
                "B": [0, 0, 1, 1, 1, 2, 2, 3, 3, 2, 2, 1, 1, 0, 0, 0]}
    so = []
    for z, counts in per_hour.items():
        for k, n in enumerate(counts):
            for _ in range(n):
                so.append((LOOKBACK.isoformat(), 6 + k, z, f"{z}-{rng.randint(1000, 9999)}", int(rng.randint(12, 75))))
    c.executemany("INSERT INTO pick_face_stockouts VALUES (?,?,?,?,?)", so)
    c.executemany("INSERT INTO quality_events VALUES (?,?,?,?)", [
        (LOOKBACK.isoformat(), "A", "short_pick", 71), (LOOKBACK.isoformat(), "B", "short_pick", 43), (LOOKBACK.isoformat(), "C", "short_pick", 198),
        (LOOKBACK.isoformat(), "A", "mis_ship", 44), (LOOKBACK.isoformat(), "B", "mis_ship", 21), (LOOKBACK.isoformat(), "C", "mis_ship", 32)])

    # ---------------- inbound (ASNs)
    vendors = ["Alpine Textile Co.", "Ridgeway Footwear", "Cascade Gear Works", "Summit Thread Mills", "Bluefield Packaging"]
    asn = []
    for k in range(16):
        arrived = k < 14
        d2s = float(np.round(rng.normal(31, 4.5), 1)) if arrived else None
        asn.append((f"ASN-{8800 + k}", f"PO {4300 + k * 7}", vendors[k % 5], LOOKBACK.isoformat(),
                    f"{LOOKBACK.isoformat()} {7 + k // 2:02d}:{(k % 2) * 30:02d}:00" if arrived else None,
                    int(rng.randint(800, 6000)), d2s, 0, 0, None, None))
    asn.append(("ASN-8831", "PO 4471", "Summit Thread Mills", TODAY.isoformat(), None, 4200, None, 1, 3100, "07:00", 7))
    for k in range(10):
        asn.append((f"ASN-{8840 + k}", f"PO {4480 + k * 5}", vendors[(k + 2) % 5], TODAY.isoformat(), None, int(rng.randint(800, 5000)), None, 0, 0,
                    f"{8 + k:02d}:00", 1 + k % 6))
    c.executemany("INSERT INTO asn_receipts VALUES (?,?,?,?,?,?,?,?,?,?,?)", asn)

    # ---------------- dock appointments (LTL / TL)
    appts = [(LOOKBACK.isoformat(), "outbound", "TL" if k in (2, 6) else "LTL", ["Ridgeline Freight", "Keystone LTL", "Bay Corridor Lines"][k % 3],
              "Summit Sports DC" if k == 6 else f"Retail DC {k + 1}", f"{8 + k:02d}:00", 1, 180 if k == 6 else 0) for k in range(9)]
    appts += [(TODAY.isoformat(), "outbound", "TL" if k in (3, 9) else "LTL", ["Ridgeline Freight", "Keystone LTL", "Bay Corridor Lines"][k % 3],
               f"Retail DC {k + 1}", f"{7 + k:02d}:30", 0 if k in (4, 7) else 1, None) for k in range(12)]
    c.executemany("INSERT INTO dock_appointments (date, direction, mode, carrier, destination, scheduled, confirmed, minutes_late) VALUES (?,?,?,?,?,?,?,?)", appts)

    # ---------------- waves and forecast for today
    c.executemany("INSERT INTO waves VALUES (?,?,?,?)", [(TODAY.isoformat(), "W1", "06:00", 9000), (TODAY.isoformat(), "W2", "10:00", 12500),
                                                        (TODAY.isoformat(), "W3", "14:00", 18000), (TODAY.isoformat(), "W4", "18:00", 12800)])
    shape = np.array([0.6, 1.0, 1.6, 2.3, 2.9, 3.3, 3.5, 3.6, 3.6, 3.5, 3.3, 3.2, 3.2, 3.4, 3.6, 3.5, 2.9, 2.0, 1.2])  # 5 AM - midnight
    fc = np.floor(shape / shape.sum() * 45590).astype(int); fc[-1] += 45590 - fc.sum()
    c.executemany("INSERT INTO forecast VALUES (?,?,?)", [(TODAY.isoformat(), 5 + h, int(v)) for h, v in enumerate(fc)])

    # ---------------- UPS invoice for ship week Nov 22-28 (quoted = label cost; billed adds adjustments)
    inv = c.execute("SELECT pkg_id, label_cost, billed_wt, dest_zone, service FROM packages WHERE carrier='UPS' AND ship_date BETWEEN ? AND ?",
                    (INVOICE_WEEK[0].isoformat(), INVOICE_WEEK[-1].isoformat())).fetchall()
    rows = []
    for pid, lc, bw, z, s in inv:
        rows.append(("UPS-INV-2648", "UPS", "2026-11-30", pid, "transportation", lc, 0))
    pick = lambda k: [inv[i] for i in rng.choice(len(inv), k, replace=False)]
    for pid, lc, bw, z, s in pick(418):
        rows.append(("UPS-INV-2648", "UPS", "2026-11-30", pid, "address_correction", 23.10, int(rng.rand() < 0.61)))
    for pid, lc, bw, z, s in pick(1264):
        rows.append(("UPS-INV-2648", "UPS", "2026-11-30", pid, "residential_on_commercial", 4.85, 1))
    for pid, lc, bw, z, s in pick(2930):
        extra = int(rng.choice([1, 2, 3], p=[0.6, 0.3, 0.1]))
        amt = round(float(rate(s, z, bw + extra) - rate(s, z, bw)), 2)
        rows.append(("UPS-INV-2648", "UPS", "2026-11-30", pid, "dim_adjustment", amt, int(rng.rand() < 0.40)))
    c.executemany("INSERT INTO invoice_lines VALUES (?,?,?,?,?,?,?)", rows)

    db.commit()
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        print(f"{t:22s}", c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    db.close()

if __name__ == "__main__":
    main()
