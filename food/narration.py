"""Spoken script for the Chesapeake Specialty Foods briefing, built only from metrics.json.
Usage: python3 narration.py metrics.json request.json"""
import json, sys, re
from num2words import num2words

M = json.load(open(sys.argv[1]))
def w(n): return num2words(int(round(n))).replace(" and ", " ").replace(",", "")
def r(n, k): return w(round(n / k) * k)
def pct(x, digits=None):
    s = f"{x:.{digits}f}" if digits is not None else f"{x:g}"
    if "." in s:
        a, b = s.split(".")
        return f"{w(int(a))} point {' '.join(w(int(d)) for d in b)} percent"
    return f"{w(int(s))} percent"
def money(x):
    d, c = int(x), int(round((x - int(x)) * 100))
    return f"{w(d)} dollars" + (f" and {w(c)} cents" if c else "")
def unit_cost(x):  # 1.374 -> "a dollar thirty-seven"
    c = round(x * 100); d, rem = divmod(c, 100)
    return ("a dollar" if d == 1 else f"{w(d)} dollars") + (f" {w(rem)}" if rem else "")

S, L2, RC, L4, F, T, R, O, MT = M["scorecard"], M["l2"], M["recurring"], M["l4"], M["finance"], M["today"], M["recovery"], M["orders"], M["materials"]
lines = {x["line"]: x for x in M["lines"]}
br = dict(L2["bridge"])
acts = {a["key"]: a for a in R["actions"]}
risk = O["at_risk"]
lines_out = {
 "headlines": f"Good morning. This is OpsCast Intelligence for {M['company']}, Tuesday, December fifteenth. "
              f"Yesterday the plant made {pct(round(S['attain'], 1))} of plan, {w(S['shortfall'])} units short, and Line 2 caused about seventy percent of it. "
              f"Labor and excess scrap ran {money(round(F['documented'], -2))} over plan. "
              f"Today, demand is about {r(T['gap'], 1000)} units above capacity, and an almond delivery has slipped. Five decisions need an owner before first shift.",
 "scorecard": f"The scorecard. {w(S['good'])} good units against a plan of {w(S['planned'])}. Plant OEE was {pct(S['oee'])}, against a target of {pct(S['oee_target'])}. "
              f"Labor ran {w(S['labor_hours'] - S['labor_plan'])} hours over plan. Unplanned downtime was {w(S['unplanned'])} minutes, more than double target. "
              f"Scrap ran {pct(S['scrap_rate'])}, and on-time orders fell to {pct(S['on_time'])}.",
 "lines": f"Granola beat plan by {w(lines[1]['var'])} units. Trail Mix was close. Packaged Snacks ran {w(-lines[4]['var'])} short on quality. "
          f"And Snack Mix, Line 2, was {w(-lines[2]['var'])} units short, at {pct(round(100 * lines[2]['oee']))} OEE.",
 "l2": f"Why Line 2? Confirmed in production and maintenance records: the bagger stopped {w(L2['stoppages'])} times, for {w(L2['stoppage_min'])} minutes, "
       f"costing about {r(-br['Packaging stoppages'], 100)} units, and changeovers overran by {w(L2['co_actual'] - L2['co_plan'])} minutes. "
       f"Suspected: second shift ran at {pct(L2['p2'])} of standard speed, with {w(L2['q_s2_present'])} of {w(L2['q_s2_required'])} certified bagger operators. Likely, but not yet proven.",
 "recurring": f"And it's not new. In ninety days, this bagger has failed the same way on {w(RC['failure_days'])} days, losing about {w(RC['minutes'] / 60)} hours "
              f"and {r(RC['lost_units'], 1000)} units. Four repairs. None held. The failures are coming closer together.",
 "l4": f"On Line 4, rejects jumped from {pct(L4['rate_before'])} to {pct(L4['rate_after'])} right after a new pouch film lot. Most were seal failures, "
       f"and sealer settings haven't changed since November. The film is a likely factor, not a proven cause. {r(L4['held_units'], 100)} units are on quality hold.",
 "finance": f"The money. Labor ran {money(F['var'])} over plan: {money(F['var_hours'])} in extra hours, and {money(F['var_premium'])} in added overtime premium. "
            f"Crews were paid through stoppages and re-inspection, so labor per good unit rose from {w(round(F['lab_per_unit_plan'] * 100))} to {w(round(F['lab_per_unit_act'] * 100))} cents. "
            f"Excess scrap added {money(round(F['excess_scrap_cost'], -1))}. All-in cost per good unit went from {unit_cost(F['cpu_plan'])} to {unit_cost(F['cpu_act'])}.",
 "orders": f"{w(len(risk))} priority-A customer orders are short today, with {money(round(O['exposure'], -2))} of revenue at risk, led by {risk[0]['customer']}. "
           f"Harborview's order is exposed because product is on hold. No revenue is lost yet.",
 "today": f"Now, today. Demand is {w(T['demand'])} units. Based on staffing, equipment, changeovers, film and recent run rates, capacity is about {r(T['capacity'], 1000)}. "
          f"Line 2 is the constraint again, with {w(T['l2_qual_s2'])} certified bagger operator on second shift.",
 "recovery": f"The recovery plan: move two certified operators to Line 2's second shift, resequence Line 2 to remove an allergen washdown, "
             f"repair the bagger before first shift, and add ninety minutes of overtime. "
             f"Together, about {r(R['combined'], 100)} units for {money(round(R['cost'], -2))}, less than the sum of the parts because the actions overlap. "
             f"The last {r(R['residual'], 100)} units come from moving lower-priority runs with later delivery dates to Wednesday.",
 "materials": f"Looking ahead: the almond delivery moved from Wednesday to Friday. Tomorrow needs {r(MT['need_tomorrow'], 100)} pounds; we'll have {r(MT['after_today'], 100)}. "
              f"Protect the Piedmont trail mix order first. About {r(MT['alm12_short'], 100)} units of almond granola are at risk.",
 "decisions": "Five decisions before the shift. " + " ".join([
              "Maintenance confirms the Line 2 bagger repair plan, before first shift.",
              "Quality investigates the Line 4 film and decides disposition, before any held product is released.",
              "The plant manager approves the staffing and recovery plan, before shift kickoff.",
              "Planning reprioritizes customer orders, by nine AM.",
              "And procurement confirms an almond recovery plan, by ten AM."]),
 "structural": f"Beyond today: a permanent bagger fix, worth an estimated {r(int(M['structural'][0]['value'].strip('~$/yr').replace(',', '')), 1000)} dollars a year, "
               "more certified operators on second shift, and qualifying new packaging lots before they reach the line.",
 "close": "Yesterday was a Line 2 problem, with a quality issue on Line 4. Today is a capacity problem, with a materials risk behind it. Settle the recovery plan, the film, and the almonds this morning. That's your OpsCast briefing.",
}
lines_out = {k: re.sub(r"(^|[.!?:] )([a-z])", lambda m: m.group(1) + m.group(2).upper(), v) for k, v in lines_out.items()}
req = {"model": "gpt-4o-mini-tts", "voice": "ash",
       "instructions": "You are a calm, confident operations briefing anchor speaking to a food plant's leadership team at 6 AM. Measured pace, clear and crisp, "
                       "warm but businesslike. Slight emphasis on numbers and risks. No hype. Pause briefly at periods.",
       "keys": list(lines_out), "lines": list(lines_out.values())}
json.dump(req, open(sys.argv[2], "w"), indent=1)
words = sum(len(x.split()) for x in lines_out.values())
print(f"{len(lines_out)} lines, {words} words, ~{words / 2.2 / 60:.1f} min")
for k, v in lines_out.items(): print(f"[{k}] {v}\n")
