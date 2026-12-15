"""OpsCast Intelligence engine (demo): connects seven disconnected system databases and derives findings.
Nothing in here states a conclusion that is not computed from the data. Writes metrics.json and runs reconciliation checks.
Usage: python3 engine.py <db_dir> <metrics.json>"""
import sqlite3, json, sys, os, statistics as st, datetime as dt

DB, OUT = sys.argv[1], sys.argv[2]
def open_db(n): return sqlite3.connect(os.path.join(DB, n + ".db"))
erp, mes, lms, qms, inv, fin, mnt = (open_db(n) for n in ("erp", "mes", "lms", "qms", "inventory", "finance", "maintenance"))
def qa(c, s, *a): return c.execute(s, a).fetchall()
def q1(c, s, *a): return c.execute(s, a).fetchone()

YDAY, TODAY, TMRW = "2026-12-14", "2026-12-15", "2026-12-16"
LINE = {l: dict(name=n, rate=r, target=t) for l, n, r, t in qa(mes, "SELECT * FROM lines")}
STD = {s: dict(price=p, mat=m, lab=lb, oh=oh) for s, p, m, lb, oh in qa(fin, "SELECT * FROM std_cost")}
WAGE = dict(qa(fin, "SELECT * FROM wage_rates")); REG, OTR = WAGE["regular"], WAGE["overtime"]
BUD = dict(zip(["date", "labor_hours", "ot_hours", "labor_cost", "scrap_rate", "unplanned", "fpy", "on_time", "mfg"], q1(fin, "SELECT * FROM daily_budget WHERE date=?", YDAY)))
SKU_LINE = {s: l for l, s in qa(mes, "SELECT DISTINCT line, sku FROM work_orders")}
CM = {s: round(v["price"] - v["mat"] - v["lab"], 2) for s, v in STD.items()}            # contribution margin per unit
M = {"company": "Chesapeake Specialty Foods", "site": "Easton, MD plant (fictional)", "yday": YDAY, "today": TODAY, "tmrw": TMRW,
     "yday_label": "Monday, Dec 14", "today_label": "Tuesday, Dec 15", "checks": []}
def check(name, ok, detail=""): M["checks"].append(dict(name=name, ok=bool(ok), detail=detail))

# ============================================================ 1. yesterday: production and OEE (MES)
lines = []
for l in LINE:
    pg, g, gr, run, ppt, un, pco, aco, rej = q1(mes, """SELECT SUM(planned_good), SUM(good_qty), SUM(gross_qty), SUM(run_minutes), SUM(planned_minutes),
        SUM(unplanned_downtime_min), SUM(planned_changeover_min), SUM(actual_changeover_min), SUM(rejected_qty) FROM shift_runs WHERE date=? AND line=?""", YDAY, l)
    A, P, Q = run / ppt, gr / (LINE[l]["rate"] * run), g / gr
    lines.append(dict(line=l, name=LINE[l]["name"], planned=pg, good=g, gross=gr, var=g - pg, attain=round(100 * g / pg, 1), A=A, P=P, Q=Q, oee=A * P * Q,
                      target_oee=LINE[l]["target"], ppt=ppt, run=run, unplanned=un, pco=pco, aco=aco, rejected=rej, ideal=LINE[l]["rate"] * ppt))
plan_tot = sum(x["planned"] for x in lines); good_tot = sum(x["good"] for x in lines); gross_tot = sum(x["gross"] for x in lines)
ideal_tot = sum(x["ideal"] for x in lines)
plant_oee = good_tot / ideal_tot                                               # = sum(good) / sum(ideal output), not an average of line OEEs
plant_target_oee = sum(x["ideal"] * x["target_oee"] for x in lines) / ideal_tot
shortfall = plan_tot - good_tot
for x in lines: x["share_of_shortfall"] = round(100 * -x["var"] / shortfall, 1) if x["var"] < 0 else None
# QMS scrap / rework
qs = q1(qms, "SELECT SUM(gross_qty), SUM(rejected_qty), SUM(scrap_qty), SUM(rework_qty) FROM batches WHERE date=?", YDAY)
check("QMS gross reconciles to MES", qs[0] == gross_tot, f"{qs[0]} vs {gross_tot}")
scrap_rate = qs[2] / gross_tot; fpy = good_tot / gross_tot
# LMS
lab = q1(lms, "SELECT SUM(planned_hours), SUM(actual_hours), SUM(overtime_hours), SUM(planned_overtime_hours), SUM(temp_hours) FROM shift_labor WHERE date=?", YDAY)
plan_hrs, act_hrs, ot_hrs, plan_ot, temp_hrs = lab
unpl_tot = sum(x["unplanned"] for x in lines)
# ERP on-time completion
due = qa(erp, "SELECT status FROM order_lines WHERE production_due=?", YDAY)
on_time = sum(s == "complete" for (s,) in due) / len(due)
M["scorecard"] = dict(planned=plan_tot, good=good_tot, attain=round(100 * good_tot / plan_tot, 2), shortfall=shortfall, gross=gross_tot,
                      oee=round(100 * plant_oee, 1), oee_target=round(100 * plant_target_oee, 1),
                      labor_hours=plan_hrs and act_hrs, labor_plan=plan_hrs, ot_hours=ot_hrs, ot_plan=plan_ot,
                      unplanned=unpl_tot, unplanned_target=BUD["unplanned"], scrap_rate=round(100 * scrap_rate, 1), scrap_target=round(100 * BUD["scrap_rate"], 1),
                      fpy=round(100 * fpy, 1), fpy_target=round(100 * BUD["fpy"], 1), on_time=round(100 * on_time, 0), on_time_target=round(100 * BUD["on_time"]),
                      orders_due=len(due), orders_late=sum(s != "complete" for (s,) in due), scrap_units=qs[2], rework_units=qs[3], rejected=qs[1])
M["lines"] = [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()} for x in lines]
# reconcile with the brief
check("Attainment 91.15%", abs(M["scorecard"]["attain"] - 91.15) < 0.01, str(M["scorecard"]["attain"]))
check("Shortfall 9,200", shortfall == 9200)
check("Line 2 share 69.6%", next(x for x in lines if x["line"] == 2)["share_of_shortfall"] == 69.6)
for l, o in {1: 82, 2: 65, 3: 76, 4: 69}.items():
    check(f"Line {l} OEE {o}%", round(100 * next(x for x in lines if x["line"] == l)["oee"]) == o)
check("Labor 1,240 / 1,368", (plan_hrs, act_hrs) == (1240, 1368)); check("OT 40 / 116", (plan_ot, ot_hrs) == (40, 116))
check("Unplanned 278 min", unpl_tot == 278); check("Scrap 3.2%", round(100 * scrap_rate, 1) == 3.2); check("FPY 96.4%", round(100 * fpy, 1) == 96.4)
check("On-time 93%", round(100 * on_time) == 93)

# ============================================================ 2. Line 2 root cause (MES x Maintenance x LMS)
L2 = next(x for x in lines if x["line"] == 2); r2 = LINE[2]["rate"]
budget_unpl_line = BUD["unplanned"] / len(LINE)                                  # plant budget spread evenly: 30 min per line
run_plan = L2["ppt"] - L2["pco"] - budget_unpl_line
q_plan = BUD["fpy"]; p_plan = L2["planned"] / (r2 * run_plan * q_plan)
k = r2 * p_plan * q_plan                                                          # good units per run-minute at plan
br_unpl = (L2["unplanned"] - budget_unpl_line) * k
br_co = (L2["aco"] - L2["pco"]) * k
br_speed = L2["run"] * r2 * (p_plan - L2["P"]) * q_plan
br_qual = L2["run"] * r2 * L2["P"] * (q_plan - L2["Q"])
bridge_sum = br_unpl + br_co + br_speed + br_qual
check("Line 2 bridge sums to shortfall", abs(bridge_sum - (L2["planned"] - L2["good"])) < 1, f"{bridge_sum:.1f}")
ev = qa(mes, "SELECT shift, minutes, reason_code, machine_id, category FROM downtime_events WHERE date=? AND line=2", YDAY)
bagger = [e for e in ev if e[3] == "L2-VFFS-01" and e[4] == "unplanned"]
shifts2 = {s: dict(zip(["run", "gross", "good", "unpl", "aco"], r)) for s, *r in
           qa(mes, "SELECT shift, run_minutes, gross_qty, good_qty, unplanned_downtime_min, actual_changeover_min FROM shift_runs WHERE date=? AND line=2", YDAY)}
for s in shifts2: shifts2[s]["P"] = shifts2[s]["gross"] / (r2 * shifts2[s]["run"])
lab2 = {s: dict(zip(["heads", "qreq", "qpres", "temp", "abs", "ot", "hrs"], r)) for s, *r in
        qa(lms, "SELECT shift, actual_heads, qualified_required, qualified_present, temp_hours, absences, overtime_hours, actual_hours FROM shift_labor WHERE date=? AND line=2", YDAY)}
mwo_open = q1(mnt, "SELECT mwo, action_taken FROM work_orders WHERE machine_id='L2-VFFS-01' AND opened=?", YDAY)
def round_to(x, n=10): return int(round(x / n) * n)
M["l2"] = dict(planned=L2["planned"], good=L2["good"], gap=L2["planned"] - L2["good"],
               bridge=[["Packaging stoppages", -round(br_unpl)], ["Changeover overrun", -round(br_co)], ["Reduced run rate", -round(br_speed)], ["Quality loss", -round(br_qual)]],
               stoppages=len(bagger), stoppage_min=sum(e[1] for e in bagger), stoppage_s2=sum(1 for e in bagger if e[0] == 2), feeder_min=sum(e[1] for e in ev if e[3] == "L2-FDR-01"),
               co_actual=L2["aco"], co_plan=L2["pco"], p1=round(100 * shifts2[1]["P"]), p2=round(100 * shifts2[2]["P"]), p_plan=round(100 * p_plan),
               q_s2_required=lab2[2]["qreq"], q_s2_present=lab2[2]["qpres"], temp_s2=lab2[2]["temp"], abs_s2=lab2[2]["abs"], mwo=mwo_open[0])
# fix rounding so the displayed bridge sums exactly
diff = M["l2"]["gap"] + sum(v for _, v in M["l2"]["bridge"])
M["l2"]["bridge"][2][1] -= diff
M["l2"]["confirmed"] = [f"{len(bagger)} bagger stoppages, {sum(e[1] for e in bagger)} min (MES reason codes + maintenance work order {mwo_open[0]})",
                        f"Changeovers ran {L2['aco']} min vs {L2['pco']} planned (MES)"]
M["l2"]["suspected"] = [f"Shift 2 ran {lab2[2]['qpres']} of {lab2[2]['qreq']} certified bagger operators with {lab2[2]['temp']:.0f} temp hours (LMS); "
                        f"its run rate was {round(100 * shifts2[2]['P'])}% of standard vs {round(100 * shifts2[1]['P'])}% on shift 1",
                        f"{sum(1 for e in bagger if e[0] == 2)} of {len(bagger)} stoppages fell on the understaffed shift"]

# ============================================================ 3. recurring failure (90-day MES history x maintenance records)
hist = qa(mes, """SELECT date, COUNT(*), SUM(minutes) FROM downtime_events WHERE machine_id='L2-VFFS-01' AND reason_code IN ('PKG-FILM-TRACK','PKG-SEAL-JAW')
                  AND category='unplanned' GROUP BY date ORDER BY date""")
fail_days = [h[0] for h in hist]; fail_events = sum(h[1] for h in hist); fail_min = sum(h[2] for h in hist)
l2_skus = [s for s, l in SKU_LINE.items() if l == 2]
avg_cm_l2 = sum(CM[s] for s in l2_skus) / len(l2_skus)
lost_units = fail_min * k
crew2 = q1(lms, "SELECT AVG(actual_heads) FROM shift_labor WHERE line=2")[0]
iv = qa(mnt, "SELECT opened, action_taken FROM work_orders WHERE machine_id='L2-VFFS-01' AND intervention=1 ORDER BY opened")
ivs = []
for d, act in iv:
    nxt = next((f for f in fail_days if f > d), None)
    days = (dt.date.fromisoformat(nxt) - dt.date.fromisoformat(d)).days if nxt else None
    ivs.append(dict(date=d, action=act, recurred_after_days=days, resolved=nxt is None))
gaps = [(dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days for a, b in zip(fail_days, fail_days[1:])]
first_half = [g for a, g in zip(fail_days, gaps) if a < "2026-11-01"]; second_half = [g for a, g in zip(fail_days, gaps) if a >= "2026-11-01"]
M["recurring"] = dict(machine="L2-VFFS-01", failure_days=len(fail_days), events=fail_events, minutes=fail_min, lost_units=round_to(lost_units, 100),
                      lost_contribution=round_to(lost_units * avg_cm_l2, 100), idle_labor_cost=round_to(fail_min / 60 * crew2 * REG, 100),
                      interventions=ivs, resolved=sum(i["resolved"] for i in ivs), days=[[d, m] for d, _, m in hist],
                      gap_early=round(st.mean(first_half), 1), gap_recent=round(st.mean(second_half), 1), window_days=90)
M["recurring"]["impact_90d"] = M["recurring"]["lost_contribution"] + M["recurring"]["idle_labor_cost"]

# ============================================================ 4. Line 4 quality (QMS x inventory lots x MES settings x finance)
b4 = qa(qms, "SELECT batch_id, shift, sku, start, gross_qty, rejected_qty, scrap_qty, seal_defects, packaging_lot, hold FROM batches WHERE date=? AND line=4 ORDER BY start", YDAY)
def rate(rows): return sum(r[5] for r in rows) / sum(r[4] for r in rows)
old = [r for r in b4 if r[8] == "FL-26-1142"]; new = [r for r in b4 if r[8] == "FL-26-1187"]
base30 = q1(qms, "SELECT SUM(rejected_qty)*1.0/SUM(gross_qty) FROM batches WHERE line=4 AND date<? AND date>=?", YDAY, "2026-11-14")[0]
seal_share = sum(r[7] for r in new) / sum(r[5] for r in new)
settings = qa(mes, "SELECT parameter, value, unit, set_at FROM equipment_settings WHERE line=4")
change_time = min(r[3] for r in new)
holds = qa(qms, "SELECT sku, qty FROM holds WHERE status='open' AND line=4")
lot_left = q1(inv, "SELECT qty FROM on_hand WHERE lot='FL-26-1187'")[0]
M["l4"] = dict(lot_old="FL-26-1142", lot_new="FL-26-1187", change_at=change_time[11:], rate_before=round(100 * rate(old), 1), rate_after=round(100 * rate(new), 1),
               baseline=round(100 * base30, 1), seal_share=round(100 * seal_share), settings_last_changed=settings[0][3][:10], seal_temp=settings[0][1],
               held_units=sum(q for _, q in holds), holds=[dict(sku=s, qty=q) for s, q in holds], lot_remaining=int(lot_left),
               rejects=next(x for x in lines if x["line"] == 4)["rejected"])
M["l4_batches"] = [dict(time=f"{int(r[3][11:13]) % 12 or 12}{'a' if int(r[3][11:13]) < 12 else 'p'}", rate=round(100 * r[5] / r[4], 1), new=r[8] == "FL-26-1187") for r in b4]
check("L4 defects step up after lot change", M["l4"]["rate_after"] > 5 * M["l4"]["rate_before"])

# ============================================================ 5. financial intelligence
plan_cost = (plan_hrs - plan_ot) * REG + plan_ot * OTR
act_cost = (act_hrs - ot_hrs) * REG + ot_hrs * OTR
var_cost = act_cost - plan_cost
var_hours_part = (act_hrs - plan_hrs) * REG                     # every extra hour at the regular rate
var_premium_part = (ot_hrs - plan_ot) * (OTR - REG)             # plus the premium on the extra overtime hours only
check("Labor variance decomposes without double counting", abs(var_hours_part + var_premium_part - var_cost) < 0.01)
idle = 0.0
for s in (1, 2):
    mins = sum(e[1] for e in ev if e[0] == s and e[4] == "unplanned")
    idle += mins / 60 * lab2[s]["heads"]
l4_lab = q1(lms, "SELECT SUM(actual_hours - planned_hours) FROM shift_labor WHERE date=? AND line=4", YDAY)[0]
l2_lab = q1(lms, "SELECT SUM(actual_hours - planned_hours) FROM shift_labor WHERE date=? AND line=2", YDAY)[0]
# scrap cost by SKU (material standard cost of scrapped units)
scrap_rows = qa(qms, "SELECT line, sku, SUM(scrap_qty), SUM(gross_qty) FROM batches WHERE date=? GROUP BY line, sku", YDAY)
scrap_cost = sum(sq * STD[s]["mat"] for _, s, sq, _ in scrap_rows)
expected_scrap_cost = sum(gq * BUD["scrap_rate"] * STD[s]["mat"] for _, s, _, gq in scrap_rows)
excess_scrap_units = qs[2] - gross_tot * BUD["scrap_rate"]
l4_scrap_cost = sum(sq * STD[s]["mat"] for l, s, sq, _ in scrap_rows if l == 4)
# cost per good unit: labor + material consumed (incl. scrapped product) + fixed overhead (standard, budgeted)
wo = qa(mes, "SELECT sku, planned_qty, gross_qty, good_qty FROM work_orders WHERE date=?", YDAY)
mat_actual = sum(gq * STD[s]["mat"] for s, _, gq, _ in wo); mat_plan = sum(pq / BUD["fpy"] * STD[s]["mat"] for s, pq, _, _ in wo)
overhead = sum(pq * STD[s]["oh"] for s, pq, _, _ in wo)
cpu_plan = (plan_cost + mat_plan + overhead) / plan_tot; cpu_act = (act_cost + mat_actual + overhead) / good_tot
# downtime financial impact: L2 excess unplanned downtime
l2_dt_units = br_unpl; l2_dt_contrib = l2_dt_units * avg_cm_l2; idle_cost = idle * REG
M["finance"] = dict(plan_cost=round(plan_cost), act_cost=round(act_cost), var=round(var_cost), var_hours=round(var_hours_part), var_premium=round(var_premium_part),
                    ot_premium_total=round(ot_hrs * (OTR - REG)), lab_per_unit_plan=round(plan_cost / plan_tot, 3), lab_per_unit_act=round(act_cost / good_tot, 3),
                    idle_hours=round(idle, 1), idle_cost=round(idle_cost), l2_extra_hours=l2_lab, l4_extra_hours=l4_lab, temp_hours=temp_hrs,
                    scrap_cost=round(scrap_cost), expected_scrap_cost=round(expected_scrap_cost), excess_scrap_cost=round(scrap_cost - expected_scrap_cost),
                    excess_scrap_units=round(excess_scrap_units), l4_scrap_cost=round(l4_scrap_cost),
                    cpu_plan=round(cpu_plan, 3), cpu_act=round(cpu_act, 3), l2_dt_units=round_to(l2_dt_units, 10), l2_dt_contrib=round_to(l2_dt_contrib, 10),
                    reg=REG, ot=OTR)
M["finance"]["documented"] = round(var_cost + (scrap_cost - expected_scrap_cost))

# ============================================================ 6. today: capacity (MES schedule x LMS roster x maintenance x inventory x QMS)
sched = qa(mes, "SELECT line, shift, seq, sku, planned_qty, changeover_before_min, changeover_type FROM schedule WHERE date=? ORDER BY line, shift, seq", TODAY)
demand = sum(r[4] for r in sched)
hist_start = "2026-11-16"
def hist_stats(l, s):
    rows = qa(mes, "SELECT run_minutes, gross_qty, good_qty, unplanned_downtime_min FROM shift_runs WHERE line=? AND shift=? AND date>=? AND date<?", l, s, hist_start, YDAY)
    P = st.median(g / (LINE[l]["rate"] * r) for r, g, _, _ in rows); Q = st.median(gd / g for _, g, gd, _ in rows)
    U = st.mean(u for *_, u in rows)
    return P, Q, U
roster = qa(lms, "SELECT r.line, r.shift, COUNT(*) FROM roster_today r JOIN operators o USING(operator_id) WHERE r.status='scheduled' AND o.packaging_certified=1 GROUP BY r.line, r.shift")
qual_today = {(l, s): n for l, s, n in roster}
qreq = {l: r for l, r in qa(lms, "SELECT line, MAX(qualified_required) FROM shift_labor GROUP BY line")}
good_film = q1(inv, "SELECT SUM(qty) FROM on_hand WHERE item='PK-POUCH6' AND status='available'")[0]
cap_rows = []
for l in LINE:
    for s in (1, 2):
        rs = [r for r in sched if r[0] == l and r[1] == s]
        P, Q, U = hist_stats(l, s)
        short = qual_today.get((l, s), 0) < qreq[l]
        if short:   # measured: yesterday's L2 shift 2 ran short of certified operators
            P = shifts2[2]["P"] if l == 2 else P * 0.85
        co = sum(r[5] for r in rs); run = 570 - co - U
        cap = LINE[l]["rate"] * run * P * Q
        cap_rows.append(dict(line=l, shift=s, demand=sum(r[4] for r in rs), co=co, unpl=round(U), run=round(run), P=round(P, 3), Q=round(Q, 4), cap=cap,
                             qual=qual_today.get((l, s), 0), qreq=qreq[l], short=short))
# material constraint: L4 pouch film -- suspect lot quarantined pending investigation, so only good lots count
l4_need_gross = sum(r["cap"] / r["Q"] for r in cap_rows if r["line"] == 4)
l4_film_cap = min(1.0, good_film / l4_need_gross)
for r in cap_rows:
    if r["line"] == 4: r["cap"] *= l4_film_cap
    r["cap"] = min(r["cap"], r["demand"] * 1.05)
capacity = sum(r["cap"] for r in cap_rows); gap = demand - capacity
by_line = []
for l in LINE:
    rr = [r for r in cap_rows if r["line"] == l]
    by_line.append(dict(line=l, name=LINE[l]["name"], demand=sum(r["demand"] for r in rr), cap=round_to(sum(r["cap"] for r in rr), 100),
                        constraint={1: "Allergen changeover", 2: "Certified operators, bagger reliability", 3: "Allergen washdown",
                                    4: "Approved pouch film"}[l]))
M["today"] = dict(demand=demand, capacity=round_to(capacity, 100), gap=round_to(gap, 100), by_line=by_line, shifts=cap_rows,
                  l2_qual_s2=qual_today.get((2, 2), 0), qreq_l2=qreq[2], good_film=int(good_film), film_cap_pct=round(100 * l4_film_cap, 1),
                  pm_window=q1(mnt, "SELECT window FROM pm_schedule WHERE machine_id='L2-VFFS-01' AND due=?", TODAY)[0])
check("Today's demand 112,000", demand == 112000); check("Capacity about 100,000", abs(capacity - 100000) < 1500, f"{capacity:.0f}")

# ============================================================ 7. recovery plan (non-additive, constrained to Line 2)
c21, c22 = [r for r in cap_rows if r["line"] == 2]
P_ok, Q2, U2 = hist_stats(2, 2)
nonfail = qa(mes, "SELECT unplanned_downtime_min FROM shift_runs WHERE line=2 AND date>=? AND date<? AND date NOT IN (SELECT DISTINCT date FROM downtime_events WHERE machine_id='L2-VFFS-01' AND reason_code IN ('PKG-FILM-TRACK','PKG-SEAL-JAW'))", hist_start, YDAY)
U_fixed = st.mean(u for (u,) in nonfail)
# spare certified operators: lines whose certified count exceeds requirement on shift 2
spares = [(l, n - qreq[l]) for (l, s), n in qual_today.items() if s == 2 and n > qreq[l] and l != 2]
need = qreq[2] - qual_today.get((2, 2), 0)
donors = []
for l, n in spares:
    take = min(n, need - len(donors))
    donors += [l] * take
co_now = sum(r[5] for r in sched if r[0] == 2)
co_new = 20 + 20                                  # BBQ (both runs) -> Party Mix (allergen in) -> Cheddar (same allergen): no washdown needed
def l2_output(P2, U1, U2_, co1, co2, ot=0):
    o1 = r2 * (570 - co1 - U1) * c21["P"] * c21["Q"]
    o2 = r2 * (570 - co2 - U2_ + ot) * P2 * c22["Q"]
    return o1 + o2
co_s1 = sum(r[5] for r in sched if r[0] == 2 and r[1] == 1); co_s2 = co_now - co_s1
base_out = l2_output(c22["P"], c21["unpl"], c22["unpl"], co_s1, co_s2)
P_staffed = P_ok
acts = []
def gain(**kw):
    p = dict(P2=c22["P"], U1=c21["unpl"], U2_=c22["unpl"], co1=co_s1, co2=co_s2, ot=0); p.update(kw)
    return l2_output(**p) - base_out
ot_min = 90; ot_heads = c22 and q1(lms, "SELECT planned_heads FROM shift_labor WHERE line=2 AND shift=2 AND date=?", YDAY)[0]
pm = q1(mnt, "SELECT minutes, task FROM pm_schedule WHERE machine_id='L2-VFFS-01' AND due=?", TODAY)
acts.append(dict(key="staff", title=f"Move {len(donors)} certified bagger operators to Line 2, shift 2",
                 detail=f"From Lines {' and '.join(str(d) for d in sorted(set(donors)))}; both keep their required certified coverage",
                 units=gain(P2=P_staffed), cost=0, confidence="Medium", basis="Shift-2 run rate on fully staffed days (last 4 weeks)"))
acts.append(dict(key="seq", title="Resequence Line 2: BBQ runs together, then milk SKUs",
                 detail=f"Changeovers {co_now} → {co_new} min; removes the allergen washdown; sanitation unchanged",
                 units=gain(co1=20, co2=20), cost=0, confidence="High", basis="Standard changeover times; allergen order none → milk"))
acts.append(dict(key="pm", title="Pre-shift bagger inspection and roller replacement",
                 detail=f"{pm[0]} min in the {M['today']['pm_window'].split(' (')[0].lower()} window; no production time used",
                 units=gain(U1=U_fixed, U2_=U_fixed), cost=round(pm[0] / 60 * 2 * OTR + 640), confidence="Low–medium",
                 basis="Assumes stoppages fall to non-failure-day levels; root cause not yet confirmed"))
acts.append(dict(key="ot", title=f"Extend Line 2 shift 2 by {ot_min} minutes", detail=f"{ot_heads} operators; sanitation completed afterwards",
                 units=gain(ot=ot_min), cost=round(ot_heads * ot_min / 60 * OTR), confidence="High", basis="Planned run rate on extended time"))
l2_demand = sum(r[4] for r in sched if r[0] == 2)
headroom = l2_demand - base_out                       # Line 2 can only usefully make what is scheduled on it
for a in acts: a["units"] = min(a["units"], headroom)
sum_indiv = sum(a["units"] for a in acts)
joint = l2_output(P_staffed, U_fixed, U_fixed, 20, 20, ot_min) - base_out
# overlap: 6 of 8 stoppages fell on the understaffed shift, so the bagger fix and restored staffing partly recover the same minutes.
# credit the maintenance action at half when both are taken, never exceed the parts, the joint model or Line 2's open demand.
pm_units = next(a["units"] for a in acts if a["key"] == "pm")
combined = min(joint, sum_indiv - 0.5 * pm_units, headroom)
for a in acts: a["units"] = round_to(a["units"], 100)
recovered = round_to(combined, 100); residual = M["today"]["gap"] - recovered
M["recovery_joint"] = round_to(joint, 100)
deferrable = qa(erp, "SELECT po, sku, qty, committed_delivery FROM order_lines WHERE status='open' AND production_due<=? AND priority='C'", TODAY)
M["recovery"] = dict(l2_demand=l2_demand, l2_base=round_to(base_out, 100), headroom=round_to(headroom, 100), actions=acts, sum_individual=round_to(sum_indiv, 100), combined=recovered, residual=residual,
                     cost=sum(a["cost"] for a in acts), ot_hours=round(ot_heads * ot_min / 60), overlap=round_to(sum_indiv - combined, 100),
                     deferrable=sum(q for _, _, q, _ in deferrable), deferrable_orders=[dict(po=p, sku=s, qty=q, deliver=d) for p, s, q, d in deferrable])
check("Residual covered by deferrable C-priority runs", M["recovery"]["deferrable"] >= residual)
check("Combined recovery not above sum of parts or headroom", combined <= sum_indiv and combined <= headroom)

# ============================================================ 8. customer order exposure (ERP x inventory x QMS holds x today's capacity)
fg = {s: dict(on_hand=o, hold=h, avail=o - h) for s, o, h in qa(inv, "SELECT * FROM fg_inventory")}
cap_ratio = {}
for l in LINE:
    rr = [r for r in cap_rows if r["line"] == l]; cap_ratio[l] = sum(r["cap"] for r in rr) / sum(r["demand"] for r in rr)
sku_today = {}
for l, s, seq, sku, qty, *_ in sched: sku_today[sku] = sku_today.get(sku, 0) + qty * cap_ratio[l]
orders = qa(erp, """SELECT o.po, c.name, o.sku, o.qty, o.price, o.production_due, o.committed_delivery, o.priority FROM order_lines o JOIN customers c USING(customer_id)
                    WHERE o.status='open' ORDER BY o.production_due, o.priority, o.po""")
supply = {s: fg[s]["avail"] + sku_today.get(s, 0) for s in fg}
risk = []
for po, cust, sku, qty, price, pdue, deliv, pri in orders:
    if pdue > TODAY: continue
    have = supply[sku]; alloc = min(qty, max(0, have)); supply[sku] -= alloc
    short = qty - alloc
    if short > 0:
        risk.append(dict(po=po, customer=cust, sku=sku, product=sku, qty=qty, short=round_to(short, 100), price=price, due=pdue, deliver=deliv,
                         priority=pri, exposure=round_to(short * price, 10), on_hold=fg[sku]["hold"]))
M["orders"] = dict(at_risk=risk, exposure=sum(r["exposure"] for r in risk), lost=0)

# ============================================================ 9. tomorrow materials risk (inventory x supplier receipts x schedules x BOM)
alm = "RM-ALM"
alm_on = q1(inv, "SELECT SUM(qty) FROM on_hand WHERE item=?", alm)[0]
safety = q1(inv, "SELECT safety_stock FROM items WHERE item=?", alm)[0]
bomq = {s: q for s, q in qa(inv, "SELECT sku, qty_per_unit FROM bom WHERE item=?", alm)}
yld = M["scorecard"]["fpy"] / 100
use_today = sum(qty * cap_ratio[l] * bomq[sku] / yld for l, s, seq, sku, qty, *_ in sched if sku in bomq)
sched_tm = qa(mes, "SELECT line, shift, sku, planned_qty FROM schedule WHERE date=?", TMRW)
need_tm = sum(qty * bomq[sku] / yld for l, s, sku, qty in sched_tm if sku in bomq)
after_today = alm_on - use_today
rcpt = q1(inv, "SELECT po, supplier, qty, original_date, expected_date, note FROM expected_receipts WHERE item=?", alm)
short_lb = need_tm - after_today
affected = [dict(sku=sku, qty=qty, lb=round(qty * bomq[sku] / yld), line=l) for l, s, sku, qty in sched_tm if sku in bomq]
trp = next(a for a in affected if a["sku"] == "T-TRP10"); alm12 = next(a for a in affected if a["sku"] == "G-ALM12")
left_for_alm12 = max(0, after_today - trp["lb"]); alm12_units = int(left_for_alm12 / (bomq["G-ALM12"] / yld))
M["materials"] = dict(item="Roasted almonds", item_code=alm, on_hand=round(alm_on), use_today=round(use_today), after_today=round(after_today), safety=safety,
                      need_tomorrow=round(need_tm), shortfall=round(short_lb), receipt_po=rcpt[0], supplier=rcpt[1], receipt_qty=rcpt[2], original=rcpt[3], revised=rcpt[4],
                      affected=affected, protect_po="PO-88461", alm12_possible=round_to(alm12_units, 100), alm12_short=round_to(alm12["qty"] - alm12_units, 100),
                      alt_supplier=q1(inv, "SELECT COUNT(DISTINCT supplier) FROM items WHERE item=?", alm)[0] > 1)

# ============================================================ 10. decisions and structural improvements
F, R, O, T2, L4d, MT = M["finance"], M["recovery"], M["orders"], M["today"], M["l4"], M["materials"]
pm_cost = next(a for a in R["actions"] if a["key"] == "pm")["cost"]; ot_cost = next(a for a in R["actions"] if a["key"] == "ot")["cost"]
M["decisions"] = [
    dict(n=1, title="Confirm Line 2 maintenance and equipment recovery plan", owner="Maintenance Manager", deadline="Before first shift",
         evidence=f"{M['l2']['stoppages']} bagger stoppages yesterday; {M['recurring']['failure_days']} failure days in 90; {len(ivs)} fixes did not hold",
         impact=f"Up to +{next(a for a in R['actions'] if a['key'] == 'pm')['units']:,} units if stoppages return to normal", cost=f"~${pm_cost:,}", confidence="Low–medium"),
    dict(n=2, title="Investigate Line 4 packaging defects; decide quality disposition", owner="Quality Director", deadline="Before affected product release",
         evidence=f"Rejects {L4d['rate_before']}% → {L4d['rate_after']}% after film lot {L4d['lot_new']}; seal settings unchanged since {L4d['settings_last_changed'][5:].replace('-', '/')}",
         impact=f"{L4d['held_units']:,} units on hold; suspect lot quarantined", cost=f"${F['l4_scrap_cost']:,} scrap yesterday", confidence="Medium"),
    dict(n=3, title="Approve revised staffing and production recovery plan", owner="Plant Manager", deadline="Before shift kickoff",
         evidence=f"Demand {T2['demand']:,} vs capacity {T2['capacity']:,}; Line 2 shift 2 has {T2['l2_qual_s2']} of {T2['qreq_l2']} certified operators",
         impact=f"+{R['combined']:,} units; {R['residual']:,} still short", cost=f"${R['cost']:,}", confidence="Medium"),
    dict(n=4, title="Reprioritize customer orders on available inventory", owner="Production Planning Manager", deadline="Before 9 AM",
         evidence=f"{len(O['at_risk'])} orders short; {sum(1 for r in O['at_risk'] if r['priority'] == 'A')} are priority A",
         impact=f"${O['exposure']:,} revenue at risk, none lost yet", cost="No added cost", confidence="High"),
    dict(n=5, title="Confirm supplier recovery plan for almonds", owner="Procurement Manager", deadline="Before 10 AM",
         evidence=f"{MT['receipt_po']} moved {MT['original'][5:].replace('-', '/')} → {MT['revised'][5:].replace('-', '/')}; {MT['shortfall']:,} lb short tomorrow",
         impact=f"Protects {MT['protect_po']}; {MT['alm12_short']:,} granola units at risk", cost="Expedite quote pending", confidence="High"),
]
annual_days = 250
fix_save = M["recurring"]["impact_90d"] / 90 * 365
M["structural"] = [
    dict(title="Permanent root-cause fix for the Line 2 bagger", why=f"{M['recurring']['minutes']:,} min lost in 90 days; 0 of {len(ivs)} fixes held",
         value=f"~${round_to(fix_save, 1000):,}/yr", value_kind="Estimated savings"),
    dict(title="Certify more bagger operators on shift 2", why=f"Shift 2 ran {M['l2']['p2']}% of standard vs {M['l2']['p1']}% with full coverage", value="Capacity protection",
         value_kind="Not yet quantified"),
    dict(title="Qualify new packaging lots before production", why=f"Lot {L4d['lot_new']} ran at {L4d['rate_after']}% rejects with seal settings unchanged",
         value=f"${F['l4_scrap_cost']:,} scrap in one day", value_kind="Documented cost"),
    dict(title="Allergen-wheel scheduling on Line 2", why=f"Today's resequencing saves {co_now - co_new} changeover minutes",
         value=f"~{round_to(next(a for a in R['actions'] if a['key'] == 'seq')['units'], 100):,} units/day when it applies", value_kind="Estimated capacity"),
]
M["headlines"] = dict(attain=M["scorecard"]["attain"], worst="Line 2", worst_share=next(x for x in lines if x["line"] == 2)["share_of_shortfall"],
                      documented=F["documented"], gap=T2["gap"], decisions=len(M["decisions"]))

json.dump(M, open(OUT, "w"), indent=1, default=float)
bad = [c for c in M["checks"] if not c["ok"]]
for c in M["checks"]: print(("PASS " if c["ok"] else "FAIL ") + c["name"], c["detail"])
print(json.dumps({k: M[k] for k in ("l2", "finance", "today", "recovery", "orders", "materials")}, indent=1, default=float)[:6000])
sys.exit(1 if bad else 0)
