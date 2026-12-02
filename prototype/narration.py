"""Builds the spoken script from metrics.json. Every number is pulled from the metrics and spelled out for the voice.
Usage: python3 narration.py metrics.json narration.json"""
import json, sys
from num2words import num2words

M = json.load(open(sys.argv[1]))

def w(n):          # 46180 -> "forty-six thousand one hundred eighty"
    return num2words(int(round(n))).replace(" and ", " ").replace(",", "")
def r(n, k):       # round to nearest k, spoken
    return w(round(n / k) * k)
def pct(x):        # 96.4 -> "ninety-six point four percent"
    s = f"{x:g}"
    if "." in s:
        a, b = s.split(".")
        return f"{w(int(a))} point {' '.join(w(int(d)) for d in b)} percent"
    return f"{w(int(s))} percent"
def money(x):      # 12.09 -> "twelve dollars and nine cents"; 4940 -> "four thousand nine hundred forty dollars"
    d, c = int(x), int(round((x - int(x)) * 100))
    return f"{w(d)} dollars" + (f" and {w(c)} cents" if c else "")
def cents(x):
    c = round(x * 100)
    if c < 100: return f"{w(c)} cents"
    d, rem = divmod(c, 100)
    return ("a dollar" if d == 1 else f"{w(d)} dollars") + (f" {w(rem)}" if rem else "")
def clock(hhmm):   # "20:30" -> "eight-thirty PM"
    h, m = map(int, hhmm.split(":"))
    ap = "AM" if h < 12 else "PM"; h12 = (h - 1) % 12 + 1
    return f"{w(h12)}{'-' + w(m) if m else ''} {ap}"

S, L, C, Q, T, CP, D, I, LK = M["scorecard"], M["labor"], M["carriers"], M["quality"], M["today"], M["carrier_plan"], M["dock"], M["invoice"], M["leakage"]
z = {x["zone"]: x for x in L["zones"]}
cost = dict(M["cost"]["parts"])
ups_row = next(x for x in CP["rows"] if x["carrier"] == "UPS"); fx = next(x for x in CP["rows"] if x["carrier"] == "FedEx")
ups_share = next(x for x in C["rows"] if x["carrier"] == "UPS")["share"]
po_num = D["priority_po"].split()[-1]
w3 = max(M["waves"], key=lambda x: x["orders"])

lines = {
 "open": f"Good morning. This is Warehouse Recap for {M['brand']}, {M['site'].replace(' DC', '')}, {M['today_label'].replace('Dec 3', 'December third')}. "
         f"Three things matter today. We're about {r(T['gap'], 100)} orders short of capacity. "
         f"UPS is projected {r(CP['over_cap'], 100)} packages over its peak cap. And cost per package is up {pct(M['cost']['delta_pct'])} against baseline.",
 "scorecard": f"Yesterday, the building took in {w(S['received'])} orders and shipped {w(S['shipped'])}. "
              f"On-time ship was {pct(S['on_time_pct'])}, against a {pct(S['on_time_target'])} target. {w(S['missed'])} orders missed their ship-by date, "
              f"{w(S['missed_zone_c'])} of them from Zone C. Backlog grew by {w(S['backlog_change'])}, to {w(S['open_end'])} orders.",
 "labor": f"Productivity tells the same story. Zone A beat the standard at {w(z['A']['uph'])} units per hour. Zone B ran close, at {w(z['B']['uph'])}. "
          f"Zone C fell to {w(z['C']['uph'])}. Across pick and pack, we used {w(L['direct_over_hrs'])} more hours than standard, "
          f"about {money(L['direct_over_dollars'])} in labor.",
 "rootcause": f"The cause was replenishment. Replen ran {w(M['stockouts']['replen_short'])} hours short of plan, "
              f"and Zone C pick faces went empty {w(M['stockouts']['zone_c_1to5'])} times between one and five PM. {w(M['stockouts']['zone_c_total'])} for the day.",
 "carriers": f"On the carrier side, UPS handled {pct(round(ups_share))} of packages. FedEx and USPS made every pull. "
             f"UPS missed its {clock(C['missed_time'])} pull, so {w(C['rolled'])} packages show as shipped to customers, but have no carrier scan. "
             f"And {w(C['unscanned_24h'])} {C['unscanned_carrier']} packages labeled since Monday still have no scan at all.",
 "cost": f"Shipping cost averaged {money(M['cost']['cpp'])} a package. That's up {cents(M['cost']['delta'])}, or {pct(M['cost']['delta_pct'])}, against the last four Wednesdays. "
         f"Peak surcharges are {cents(cost['Peak surcharges'])} of that. A shift to faster services added {cents(cost['Service mix'])}, "
         f"and bigger Zone C cartons added {cents(cost['Box size (DIM)'])} through box-size billing. "
         f"For the day, that's about {money(round(M['cost']['extra_spend'], -3))} over baseline.",
 "money": f"There are two places we're leaving money on the table. First, a rate-shop rule pins some orders to {LK['top_from']}, even when {LK['top_to'].replace('UPS ', '')} meets the promise date. "
          f"That cost {money(LK['dollars'])} yesterday. Second, last week's UPS invoice billed {money(round(I['extra_billed'], -2))} in extra charges. "
          f"{money(round(I['recoverable'], -2))} of it is disputable, mostly residential fees on business addresses, and address corrections.",
 "quality": f"Accuracy held. Mis-ships ran {pct(Q['mis_ship_pct'])}, under the {pct(Q['mis_ship_max'])} ceiling. Inbound is slipping. "
            f"{w(Q['asn_arrived'])} of {w(Q['asn_scheduled'])} POs arrived, and dock-to-stock averaged {w(round(Q['dock_to_stock']))} hours, against a {w(Q['dock_to_stock_target'])} hour target.",
 "inbuilding": f"Now, today. As of five AM, {w(T['in_building'])} orders are already in the building: {w(T['open_midnight'])} carried over, and {w(T['overnight'])} that dropped overnight. "
               f"Another {w(T['forecast_rest'])} are forecast through midnight. Everything that must ship today fits inside the plan. "
               f"But total demand is about {r(T['demand'], 100)} orders, against planned capacity of {r(T['capacity'], 100)}. That's a gap of about {r(T['gap'], 100)} orders that rolls into Friday.",
 "carrierplan": f"At planned capacity, UPS is projected at {r(ups_row['projected'], 100)} packages, including the {w(CP['rolled'])} rolled from last night. "
                f"That's {r(CP['over_cap'], 100)} over its {w(ups_row['cap'])} peak cap. FedEx has room, at {r(fx['projected'], 100)} against {w(fx['cap'])}. "
                f"Moving the overflow to FedEx and USPS costs about {money(round(CP['reroute_cost'], -1))} at yesterday's rates.",
 "dock": f"On the dock, {w(D['asn_count'])} inbound POs are due today. The priority is PO {w(int(po_num[:2]))} {w(int(po_num[2:]))}: {w(D['priority_units'])} units at {clock(D['priority_time'])}, "
         f"releasing {w(D['priority_backorders'])} backordered orders. Outbound, there are {w(D['loads'])} LTL and truckload appointments, and {w(len(D['unconfirmed']))} {D['unconfirmed'][0]['carrier']} loads are still unconfirmed.",
 "timeline": f"Watch the clock today. The priority PO at {clock(M['timeline'][0]['time'])}. The first unconfirmed load at {clock(M['timeline'][1]['time'])}. "
             f"Wave {w(int(w3['wave'][1:]))}, the largest at {w(w3['orders'])} orders, at {clock(w3['time'])}. And the last UPS pull at {clock(M['timeline'][-1]['time'])}.",
 "tactical": "Four calls to make before nine. " + " ".join([
             f"Approve about {w(T['ot_hours'])} hours of second-shift overtime.",
             f"Re-route about {r(CP['over_cap'], 100)} UPS packages to FedEx and USPS.",
             "Confirm a UPS recovery trailer for the rolled packages.",
             f"And fast-track PO {w(int(po_num[:2]))} {w(int(po_num[2:]))} to Door {w(D['priority_door'])}."]),
 "strategic": f"And for this week. Fix the rate-shop rule. At yesterday's rate, it's worth about {money(LK['monthly'])} a month. "
              f"Dispute {money(round(I['recoverable'], -2))} on the UPS invoice. And protect Zone C replenishment in the afternoon.",
 "close": f"That's Warehouse Recap. Your next briefing is {M.get('next_briefing_spoken', 'Friday at five-thirty')}.",
}
cfg = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
import re
lines = {k: re.sub(r"(^|[.!?:] )([a-z])", lambda m: m.group(1) + m.group(2).upper(), v) for k, v in lines.items()}
out = {"model": cfg.get("model", "gpt-4o-mini-tts"), "voice": cfg.get("voice", "ash"), "instructions": cfg.get("instructions", ""),
       "keys": list(lines), "lines": list(lines.values())}
json.dump(out, open(sys.argv[2], "w"), indent=1)
words = sum(len(x.split()) for x in lines.values())
print(f"{len(lines)} lines, {words} words, ~{words / 2.25 / 60:.1f} min at the voice's pace")
for k, v in lines.items(): print(f"[{k}] {v}\n")
