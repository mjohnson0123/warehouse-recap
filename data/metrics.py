"""Computes every figure, insight and recommendation in the briefing from the seeded database.
Usage: python3 metrics.py northpeak.db metrics.json"""
import sqlite3, json, sys, math, datetime as dt

DB, OUT = sys.argv[1], sys.argv[2]
db = sqlite3.connect(DB)
q1 = lambda s, *a: db.execute(s, a).fetchone()
qa = lambda s, *a: db.execute(s, a).fetchall()

LB, TD = "2026-12-02", "2026-12-03"
BASE = ("2026-11-04", "2026-11-11", "2026-11-18", "2026-11-25")
T = {k: v for k, v in qa("SELECT key, value FROM targets")}
RC = {r[0]: r[1:] for r in qa("SELECT * FROM rate_card")}   # carrier, base, per_lb, zf, transit, tier

def rate(svc, zone, wt):
    _, base, per_lb, zf, _, _ = RC[svc]
    return round((base + per_lb * wt) * (1 + zf * (zone - 2)), 2)

M = {"brand": "Northpeak Outfitters", "site": "Hagerstown DC", "lookback_date": LB, "today": TD,
     "lookback_label": "Wednesday, Dec 2", "today_label": "Thursday, Dec 3", "source": "Seeded demo data (fictional brand)"}

# ---------------------------------------------------------------- look back: scorecard
recv = q1("SELECT COUNT(*) FROM orders WHERE substr(created_at,1,10)=?", LB)[0]
shipped = q1("SELECT COUNT(*) FROM orders WHERE substr(shipped_at,1,10)=?", LB)[0]
open_start = q1("SELECT COUNT(*) FROM orders WHERE created_at<? AND (shipped_at IS NULL OR shipped_at>=?)", LB, LB)[0]
open_end = q1("SELECT COUNT(*) FROM orders WHERE created_at<? AND shipped_at IS NULL", TD)[0]
due = q1("SELECT COUNT(*) FROM orders WHERE ship_by<=? AND created_at<? AND (shipped_at IS NULL OR shipped_at>=?)", LB, TD, LB)[0]
due_on_time = q1("SELECT COUNT(*) FROM orders WHERE ship_by<=? AND substr(shipped_at,1,10)=?", LB, LB)[0]
units = q1("SELECT SUM(units) FROM orders WHERE substr(shipped_at,1,10)=?", LB)[0]
missed_by_zone = dict(qa("SELECT zone, COUNT(*) FROM orders WHERE ship_by<=? AND shipped_at IS NULL AND created_at<? GROUP BY zone", LB, TD))
M["scorecard"] = dict(received=recv, shipped=shipped, open_start=open_start, open_end=open_end, backlog_change=open_end - open_start,
                      due=due, due_on_time=due_on_time, on_time_pct=round(100 * due_on_time / due, 1), on_time_target=T["on_time_ship_pct"],
                      missed=due - due_on_time, missed_zone_c=missed_by_zone.get("C", 0), units=units, units_per_order=round(units / shipped, 2))

# ---------------------------------------------------------------- labor
lab = qa("SELECT function, zone, planned_hrs, actual_hrs, units FROM labor_hours WHERE date=?", LB)
zones = [dict(zone=z, units=u, planned=p, actual=a, uph=round(u / a)) for f, z, p, a, u in lab if f == "Pick & pack"]
direct_planned = sum(z["planned"] for z in zones); direct_actual = sum(z["actual"] for z in zones)
funcs = [dict(function=f, planned=p, actual=a, variance=round(a - p, 1)) for f, z, p, a, u in lab if f != "Pick & pack"]
funcs.insert(0, dict(function="Pick & pack", planned=round(direct_planned, 1), actual=round(direct_actual, 1), variance=round(direct_actual - direct_planned, 1)))
over_hrs = direct_actual - direct_planned
M["labor"] = dict(zones=zones, functions=funcs, std_uph=T["std_uph"], site_uph=round(units / direct_actual),
                  direct_over_hrs=round(over_hrs), direct_over_dollars=round(over_hrs * T["loaded_wage"], -1), wage=T["loaded_wage"],
                  worst_zone=min(zones, key=lambda z: z["uph"]))

# ---------------------------------------------------------------- root cause: stockouts
so = qa("SELECT zone, hour, COUNT(*) FROM pick_face_stockouts WHERE date=? GROUP BY zone, hour", LB)
by_zone = {}
for z, h, n in so: by_zone[z] = by_zone.get(z, 0) + n
c_hours = {h: n for z, h, n in so if z == "C"}
peak_win = sum(c_hours.get(h, 0) for h in (13, 14, 15, 16))
replen = next(f for f in funcs if f["function"] == "Replenishment")
M["stockouts"] = dict(by_zone=by_zone, zone_c_by_hour=[[h, c_hours.get(h, 0)] for h in range(6, 22)], zone_c_1to5=peak_win,
                      zone_c_total=by_zone["C"], replen_planned=replen["planned"], replen_actual=replen["actual"],
                      replen_short=round(replen["planned"] - replen["actual"]), alert=T["stockout_alert"])

# ---------------------------------------------------------------- carriers
car = qa("SELECT carrier, COUNT(*) FROM packages WHERE ship_date=? GROUP BY carrier ORDER BY 2 DESC", LB)
pk_total = sum(n for _, n in car)
pulls = qa("SELECT carrier, pull, scheduled, status FROM carrier_pickups WHERE date=?", LB)
rows = []
for c, n in car:
    ps = [p for p in pulls if p[0] == c]
    rows.append(dict(carrier=c, packages=n, share=round(100 * n / pk_total, 1), pulls=len(ps), pulls_ok=sum(p[3] == "on_time" for p in ps),
                     status="Missed pull" if any(p[3] == "missed" for p in ps) else "On time"))
missed = [p for p in pulls if p[3] == "missed"][0]
rolled = q1("SELECT COUNT(*) FROM packages WHERE ship_date=? AND carrier=? AND first_scan_at IS NULL", LB, missed[0])[0]
stale = qa("SELECT carrier, COUNT(*), MIN(ship_date) FROM packages WHERE ship_date<? AND first_scan_at IS NULL GROUP BY carrier", LB)
M["carriers"] = dict(rows=rows, total=pk_total, missed_carrier=missed[0], missed_pull=missed[1], missed_time=missed[2], rolled=rolled,
                     unscanned_24h=sum(r[1] for r in stale), unscanned_carrier=stale[0][0], unscanned_since=stale[0][2])

# ---------------------------------------------------------------- parcel cost vs baseline (exact decomposition)
def pk_rows(dates):
    ph = ",".join("?" * len(dates))
    return qa(f"SELECT service, dest_zone, actual_wt, billed_wt, base_cost, resi_fee, peak_fee, label_cost FROM packages WHERE ship_date IN ({ph})", *dates)
def summarize(rows):
    n = len(rows); tot = sum(r[7] for r in rows); peak = sum(r[6] for r in rows)
    dim = sum(r[4] - rate(r[0], r[1], math.ceil(r[2])) for r in rows)              # cost of billing on box size vs actual weight
    seg = {}
    for r in rows:
        s = seg.setdefault(r[0], [0, 0.0]); s[0] += 1; s[1] += r[4] + r[5] - (r[4] - rate(r[0], r[1], math.ceil(r[2])))
    return dict(n=n, cpp=tot / n, peak=peak / n, dim=dim / n, seg={k: (v[0] / n, v[1] / v[0]) for k, v in seg.items()})
b, t = summarize(pk_rows(BASE)), summarize(pk_rows([LB]))
d_peak = t["peak"] - b["peak"]; d_dim = t["dim"] - b["dim"]
d_mix = sum((t["seg"].get(k, (0, 0))[0] - b["seg"].get(k, (0, 0))[0]) * b["seg"].get(k, t["seg"].get(k))[1] for k in set(b["seg"]) | set(t["seg"]))
d_total = t["cpp"] - b["cpp"]; d_other = d_total - d_peak - d_dim - d_mix
trend = [[d, round(c, 2)] for d, c in qa(f"SELECT ship_date, AVG(label_cost) FROM packages WHERE ship_date IN (?,?,?,?,?) GROUP BY ship_date", *BASE, LB)]
xl = qa("SELECT ship_date IN (?,?,?,?), ROUND(100.0*SUM(carton LIKE 'XL%')/SUM(prod_zone='C'),0) FROM packages WHERE ship_date IN (?,?,?,?,?) GROUP BY 1", *BASE, *BASE, LB)
xl = {bool(k): v for k, v in xl}
exp = qa("SELECT ship_date=?, ROUND(100.0*SUM(service IN ('UPS Next Day Air','UPS 2nd Day Air','FedEx 2Day','USPS Priority Mail'))/COUNT(*),1) FROM packages WHERE ship_date IN (?,?,?,?,?) GROUP BY 1", LB, *BASE, LB)
exp = {bool(k): v for k, v in exp}
M["cost"] = dict(baseline_cpp=round(b["cpp"], 2), cpp=round(t["cpp"], 2), delta=round(d_total, 2), delta_pct=round(100 * d_total / b["cpp"], 1),
                 parts=[["Peak surcharges", round(d_peak, 2)], ["Service mix", round(d_mix, 2)], ["Box size (DIM)", round(d_dim, 2)], ["Zone & weight", round(d_other, 2)]],
                 daily_spend=round(t["cpp"] * t["n"], -2), extra_spend=round(d_total * t["n"], -2), trend=trend,
                 xl_share_c=xl[False], xl_share_c_base=xl[True], expedite_pct=exp[True], expedite_pct_base=exp[False])

# ---------------------------------------------------------------- rate-shop leakage
lk = qa("SELECT service, alt_service, COUNT(*), SUM(label_cost-alt_cost) FROM packages WHERE ship_date=? AND label_cost>alt_cost+0.005 GROUP BY 1,2 ORDER BY 4 DESC", LB)
leak_total = sum(r[3] for r in lk); leak_n = sum(r[2] for r in lk)
M["leakage"] = dict(dollars=round(leak_total), packages=leak_n, per_pkg=round(leak_total / leak_n, 2), monthly=round(leak_total * 30, -3),
                    top_from=lk[0][0], top_to=lk[0][1], top_n=lk[0][2], top_dollars=round(lk[0][3]), alert=T["rate_shop_leak_alert"])

# ---------------------------------------------------------------- invoice check
inv = qa("SELECT invoice_id, invoice_date, charge_type, COUNT(*), SUM(amount), SUM(amount*disputable), SUM(disputable) FROM invoice_lines WHERE charge_type!='transportation' GROUP BY 1,2,3")
inv_pk = q1("SELECT COUNT(DISTINCT pkg_id), SUM(amount) FROM invoice_lines WHERE charge_type='transportation'")
names = {"address_correction": "Address corrections", "residential_on_commercial": "Residential fee on business addresses", "dim_adjustment": "Box-size (DIM) adjustments"}
cats = [dict(type=names[r[2]], count=r[3], billed=round(r[4]), disputable=round(r[5]), disputable_n=r[6]) for r in inv]
cats.sort(key=lambda x: -x["disputable"])
M["invoice"] = dict(id=inv[0][0], date=inv[0][1], carrier="UPS", week="Nov 22 – 28", packages=inv_pk[0], transport=round(inv_pk[1], -2),
                    categories=cats, extra_billed=round(sum(c["billed"] for c in cats)), recoverable=round(sum(c["disputable"] for c in cats)))

# ---------------------------------------------------------------- accuracy and inbound
qe = {(z, t): n for _, z, t, n in qa("SELECT * FROM quality_events WHERE date=?", LB)}
mis = sum(n for (z, t), n in qe.items() if t == "mis_ship"); short = sum(n for (z, t), n in qe.items() if t == "short_pick")
asn = qa("SELECT arrived_at, dock_to_stock_hrs FROM asn_receipts WHERE scheduled_date=?", LB)
arrived = [a for a in asn if a[0]]
M["quality"] = dict(mis_ships=mis, mis_ship_pct=round(100 * mis / shipped, 2), mis_ship_max=T["mis_ship_pct_max"], short_picks=short,
                    short_picks_c=qe[("C", "short_pick")], asn_scheduled=len(asn), asn_arrived=len(arrived),
                    dock_to_stock=round(sum(a[1] for a in arrived) / len(arrived), 1), dock_to_stock_target=T["dock_to_stock_hrs"])
fr = qa("SELECT mode, destination, minutes_late FROM dock_appointments WHERE date=? AND direction='outbound'", LB)
late = [f for f in fr if f[2] > 0]
M["freight_lb"] = dict(loads=len(fr), on_time=len(fr) - len(late), late_dest=late[0][1], late_mode=late[0][0], late_hrs=round(late[0][2] / 60, 1))

# ---------------------------------------------------------------- today: workload vs capacity
past_due = q1("SELECT COUNT(*) FROM orders WHERE shipped_at IS NULL AND ship_by<? AND created_at<?", TD, TD)[0]
due_today_open = q1("SELECT COUNT(*) FROM orders WHERE shipped_at IS NULL AND ship_by=? AND created_at<?", TD, TD)[0]
overnight = q1("SELECT COUNT(*) FROM orders WHERE substr(created_at,1,10)=?", TD)[0]
fc = qa("SELECT hour, orders FROM forecast WHERE date=? ORDER BY hour", TD)
fc_rest = sum(o for h, o in fc); fc_pre_cutoff = sum(o for h, o in fc if h < 14)
plan_direct = q1("SELECT planned_hrs FROM labor_plan WHERE date=? AND function='Pick & pack'", TD)[0]
upo = M["scorecard"]["units_per_order"]
capacity = plan_direct * T["std_uph"] / upo
demand = past_due + due_today_open + overnight + fc_rest
must_ship = past_due + due_today_open + overnight + fc_pre_cutoff
gap = demand - capacity
ot_hrs = gap * upo / T["std_uph"]
M["today"] = dict(open_midnight=past_due + due_today_open, past_due=past_due, due_today_open=due_today_open, overnight=overnight,
                  in_building=past_due + due_today_open + overnight, forecast_rest=fc_rest, forecast_pre_cutoff=fc_pre_cutoff,
                  must_ship=must_ship, demand=demand, plan_hours=plan_direct, capacity=round(capacity, -2), gap=round(gap, -1),
                  ot_hours=round(ot_hrs, -1), upo=upo)

# ---------------------------------------------------------------- today: carrier load plan
caps = dict(qa("SELECT carrier, daily_cap FROM carrier_allocations"))
proj = {}
for r in rows:
    proj[r["carrier"]] = round(capacity * r["share"] / 100) + (rolled if r["carrier"] == M["carriers"]["missed_carrier"] else 0)
over = proj["UPS"] - caps["UPS"]
# cheapest alternative for UPS ground packages, priced on yesterday's mix
# pool: UPS ground packages that were already the cheapest option (pinned-rule packages are handled by the rate-shop fix)
ups = qa("SELECT dest_zone, billed_wt, residential, label_cost, service FROM packages WHERE ship_date=? AND service IN ('UPS Ground','UPS Ground Saver') AND label_cost<=alt_cost+0.005", LB)
PEAK_FEE = dict(qa("SELECT service, AVG(peak_fee) FROM packages WHERE ship_date=? GROUP BY service", LB))
RESI_FEE = dict(qa("SELECT service, MAX(resi_fee) FROM packages WHERE ship_date=? GROUP BY service", LB))
deltas = []
for z, w, resi, lc, s in ups:
    opts = [rate("FedEx Home Delivery", z, w) + (RESI_FEE["FedEx Home Delivery"] if resi else 0) + PEAK_FEE["FedEx Home Delivery"]]
    if w <= 20: opts.append(rate("USPS Ground Advantage", z, w) + PEAK_FEE["USPS Ground Advantage"])
    deltas.append(min(opts) - lc)
deltas.sort()
move = deltas[:max(over, 0)]
M["carrier_plan"] = dict(rows=[dict(carrier=c, projected=proj[c], cap=caps.get(c)) for c in proj], over_cap=over, reroute_cost=round(sum(move), -1),
                         reroute_per_pkg=round(sum(move) / len(move), 2) if move else 0, rolled=rolled)

# ---------------------------------------------------------------- today: dock, freight, timeline
pri = q1("SELECT po, vendor, units, backorders_waiting, appt_time, door FROM asn_receipts WHERE scheduled_date=? AND priority=1", TD)
asn_today = q1("SELECT COUNT(*), SUM(units) FROM asn_receipts WHERE scheduled_date=?", TD)
appts = qa("SELECT mode, carrier, destination, scheduled, confirmed FROM dock_appointments WHERE date=? AND direction='outbound' ORDER BY scheduled", TD)
unconf = [a for a in appts if not a[4]]
waves = qa("SELECT wave, release_time, orders FROM waves WHERE date=? ORDER BY release_time", TD)
biggest = max(waves, key=lambda w: w[2])
M["dock"] = dict(asn_count=asn_today[0], asn_units=asn_today[1], priority_po=pri[0], priority_vendor=pri[1], priority_units=pri[2],
                 priority_backorders=pri[3], priority_time=pri[4], priority_door=pri[5], loads=len(appts), tl=sum(a[0] == "TL" for a in appts),
                 unconfirmed=[dict(mode=a[0], carrier=a[1], dest=a[2], time=a[3]) for a in unconf])
M["appts_today"] = [dict(time=a[3], mode=a[0], carrier=a[1], dest=a[2], confirmed=bool(a[4])) for a in appts]
M["waves"] = [dict(wave=w, time=t, orders=o) for w, t, o in waves]
def hm12(x):
    h, mi = map(int, x.split(":")); return f"{(h - 1) % 12 + 1}:{mi:02d} {'AM' if h < 12 else 'PM'}"
ups_pulls = qa("SELECT scheduled FROM carrier_pickups WHERE date=? AND carrier='UPS' ORDER BY pull", TD)
w4 = waves[-1]
M["ups_pulls_today"] = [p[0] for p in ups_pulls]
M["timeline"] = [
    dict(time=pri[4], label=f"{pri[0]} arrives", sub=f"{pri[2]:,} units · releases {pri[3]:,} backorders", kind="inbound"),
    dict(time=unconf[0][3], label=f"{len(unconf)} LTL loads unconfirmed", sub=f"{unconf[0][1]} · {hm12(unconf[0][3])} and {hm12(unconf[1][3])}", kind="risk"),
    dict(time=biggest[1], label=f"Wave {biggest[0][1:]} release", sub=f"Largest wave · {biggest[2]:,} orders", kind="ops"),
    dict(time=w4[1], label=f"Wave {w4[0][1:]} release", sub=f"{w4[2]:,} orders · last wave", kind="ops"),
    dict(time=ups_pulls[-1][0], label="Last UPS pull", sub=f"{rolled:,} rolled · over cap", kind="risk"),
]

# ---------------------------------------------------------------- rules -> decisions (only fire on the data)
tactical, strategic = [], []
if gap > 0:
    tactical.append(dict(title=f"Approve about {M['today']['ot_hours']:.0f} hours of 2nd-shift overtime",
                         why=f"Closes the {M['today']['gap']:,.0f}-order gap so the backlog doesn't roll into Friday.", owner="GM"))
if over > 0:
    tactical.append(dict(title=f"Re-route about {round(over, -2):,.0f} UPS packages to FedEx and USPS",
                         why=f"Keeps UPS under its {caps['UPS']:,} cap. About ${M['carrier_plan']['reroute_cost']:,.0f} extra at yesterday's rates.", owner="Transportation"))
if rolled > 0:
    tactical.append(dict(title=f"Confirm a UPS recovery trailer for the {rolled:,} rolled packages",
                         why="They show as shipped to customers but have no carrier scan.", owner="Transportation"))
if pri:
    tactical.append(dict(title=f"Fast-track {pri[0]} to Door {pri[5]} at {int(pri[4][:2])} AM",
                         why=f"{pri[2]:,} units release {pri[3]:,} backordered orders.", owner="Inbound"))
if M["leakage"]["dollars"] > T["rate_shop_leak_alert"]:
    strategic.append(dict(title=f"Fix the rate-shop rule pinning orders to {M['leakage']['top_from']}",
                          why=f"${M['leakage']['dollars']:,} left on the table yesterday, about ${M['leakage']['monthly']:,.0f} a month.", owner="Parcel manager"))
if M["invoice"]["recoverable"] > 0:
    strategic.append(dict(title=f"Dispute ${M['invoice']['recoverable']:,} on UPS invoice {M['invoice']['id'][-4:]}",
                          why="Residential fees on business addresses, address corrections, box-size adjustments.", owner="Finance"))
if M["stockouts"]["zone_c_total"] > T["stockout_alert"]:
    strategic.append(dict(title="Protect Zone C replenishment in the afternoon",
                          why=f"{M['stockouts']['zone_c_total']} stockouts yesterday; replen ran {M['stockouts']['replen_short']} hours short.", owner="Operations"))
M["decisions"] = dict(tactical=tactical, strategic=strategic)
M["top3"] = [
    dict(k="Capacity", v=f"{M['today']['gap']:,.0f}-order gap today", c="red"),
    dict(k="Carriers", v=f"UPS {over:,} over its cap", c="amber"),
    dict(k="Cost", v=f"Cost per package up {M['cost']['delta_pct']}%", c="amber"),
]
json.dump(M, open(OUT, "w"), indent=1, default=float)
print(json.dumps({k: M[k] for k in ("scorecard", "today", "cost", "leakage", "carrier_plan")}, indent=1, default=float))
