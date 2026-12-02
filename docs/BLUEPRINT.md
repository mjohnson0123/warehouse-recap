# Warehouse Recap: demo blueprint

A 5–7 minute morning video briefing for e-commerce DC leaders. It covers what happened yesterday, what's already in the building for today, where it's going, and what it costs, so the team knows where to focus before the first wave drops.

**Demo rule:** every number, insight and recommendation in the video is computed from a seeded mock database. Nothing is typed into the script by hand. A recommendation appears only if a rule in this document fires on the seeded data.

## 1. Who watches, and what they decide

| Viewer | Decisions they make before 9 AM | What they need from the briefing |
|---|---|---|
| COO / VP Ops | Spend overtime? Escalate a carrier? Push back on a cost trend? | Service, cost and risk in money terms; one or two strategic calls |
| DC General Manager | Labor plan, wave plan, which zone gets help | Workload vs. capacity, bottlenecks, root cause |
| Transportation / Parcel manager | Carrier load split, extra trailers, rate-shop rules, invoice disputes | Carrier load vs. capacity, cost per package vs. baseline, billing leakage |

## 2. Where the data lives

| System | Tables the briefing reads (mock schema) | Typical source in real life |
|---|---|---|
| WMS | `orders`, `waves`, `pick_face_stockouts`, `asn_receipts`, `skus` | Manhattan, Blue Yonder, Körber, Deposco, NetSuite WMS |
| LMS (labor) | `labor_hours` (date × shift × zone × function: planned hrs, actual hrs, units) | WMS labor module or standalone LMS |
| Multi-carrier parcel system | `packages` (carrier, service, zone, actual/DIM/billed weight, residential flag, label cost, cheapest compliant rate, label time, first carrier scan) , `carrier_pickups`, `carrier_allocations` | ProShip, ShipHawk, EasyPost, Shipium, ShipStation |
| Carrier invoices | `invoice_lines` (billed amount, accessorial type and amount) | UPS/FedEx EDI invoices, parcel audit tools |
| Yard / dock / TMS | `dock_appointments` (LTL/TL, inbound/outbound, scheduled vs. actual) | Yard management, TMS, dock scheduling |
| Plan | `forecast` (orders by hour), `labor_plan`, `targets` | Demand planning, site scorecard |

### What execs rarely get to see (the demo's differentiators)

These all come from data that already sits in WMS and parcel systems, but it's rarely pulled into a daily executive view:

1. **Cost per package vs. baseline, with the reason.** The variance is split into carrier/service mix, zone mix, peak demand surcharges and DIM weight, so leaders see *why* cost moved, not just that it moved.
2. **Rate-shop leakage.** This counts packages that shipped on a more expensive service than the cheapest option that still met the promise date, plus the dollars involved.
3. **Quoted vs. invoiced cost.** These are dollars that showed up on the carrier invoice beyond the label quote (address corrections, residential on commercial addresses, DIM adjustments), plus late deliveries eligible for refund.
4. **Label-to-first-scan gap.** This counts packages that are labeled but never scanned by the carrier. Customers see "shipped," but the box is still on the dock.
5. **Peak carrier allocation headroom.** This compares today's projected packages by carrier against the volume caps carriers set during peak.
6. **Labor standard variance by function.** Hours over standard in pick, pack, replenishment and receiving, turned into dollars.
7. **Promise-date risk.** These are orders already in the building that must ship today and aren't yet assigned to a wave.

## 3. Seeded scenario

- Brand: **Northpeak Outfitters** (fictional), outdoor apparel and gear, DTC e-commerce
- Site: **Hagerstown, MD DC**, two shifts, zones A (apparel), B (footwear), C (equipment)
- Carriers: UPS (primary, peak allocation cap), FedEx, USPS parcel; LTL and TL for retail replenishment
- Briefing date: **Thursday, Dec 3, 2026**; look back = Wed, Dec 2; baseline = previous 4 Wednesdays
- The generator is deterministic (fixed random seed), so the same data comes out every run

The seeded story deliberately builds in: a Zone C replenishment problem, a missed UPS pickup, a cost-per-package jump driven by mix and peak surcharges, rate-shop leakage, an invoice with recoverable charges, an inbound backlog, and a UPS allocation cap that today's volume exceeds.

## 4. Show rundown (target ≈ 6:00)

| # | Segment | Time | Question it answers | Key metrics |
|---|---|---|---|---|
| 1 | Cold open | 0:20 | What are the three things that matter today? | Top three insights (rule-ranked) |
| **Look back: Wednesday** | | | | |
| 2 | Scorecard | 0:30 | Did we keep up? | Orders in vs. shipped, on-time ship %, backlog change |
| 3 | Labor and throughput | 0:40 | Where did productivity go? | UPH by zone vs. standard, hours vs. plan by function, labor $ over standard |
| 4 | Root cause | 0:25 | Why? | Pick-face stockouts by hour in Zone C, replenishment hours short |
| 5 | Carriers | 0:35 | Did carriers hold up their end? | Pickups on time, missed pull, label-to-first-scan gap |
| 6 | Parcel cost | 0:45 | What did shipping cost, and why did it move? | Cost per package vs. baseline, variance split, rate-shop leakage |
| 7 | Invoice check | 0:30 | Are we paying for things we shouldn't? | Last week's invoice: quoted vs. billed, accessorials, refund-eligible late deliveries |
| 8 | Accuracy and inbound | 0:30 | Quality and supply | Mis-ship %, short picks, dock-to-stock, POs received |
| **Today: Thursday** | | | | |
| 9 | What's already in | 0:35 | How much work is in the building? | Orders dropped overnight, forecast rest-of-day, must-ship-today orders, workload vs. capacity |
| 10 | Carrier load plan | 0:40 | Where is it all going? | Projected packages by carrier vs. pickup capacity and allocation cap, re-route options with cost |
| 11 | Dock and freight | 0:25 | What's moving through the doors? | Inbound priority POs, LTL/TL appointments, unconfirmed loads |
| 12 | The day ahead | 0:25 | When do things break? | Timeline: waves, cutoffs, appointments |
| **Decisions** | | | | |
| 13 | Before 9 AM (tactical) | 0:30 | What do I do this morning? | 3 rule-fired actions with owner and impact |
| 14 | This week (strategic) | 0:25 | What should leadership fix? | 2 rule-fired structural actions with dollar impact |
| 15 | Close | 0:10 | | Next briefing time |

## 5. Decision rules (only fire on the seed data)

| Rule | Fires when | Recommendation (numbers computed) |
|---|---|---|
| Overtime | Today's workload > capacity at plan | Approve N labor hours, N = gap ÷ planned UPH × units per order |
| Carrier re-route | Projected UPS packages > UPS allocation cap | Move N packages to the cheapest compliant alternative; show the cost difference |
| Extra trailer | A pickup missed yesterday and rolled packages > 0 | Confirm an extra trailer for the rolled count + today's projection |
| Priority PO | An inbound ASN flagged priority releases backorders | Fast-track to a named door; show backorders released |
| Unscanned labels | Labeled-not-scanned > 24 hrs > 0 | Locate and re-tender; customer comms if over threshold |
| Rate-shop rule | Leakage $ > $1,000 / day | Review the rate-shop rule for the named service; show annualized $ |
| Invoice dispute | Recoverable $ on last invoice > 0 | File disputes by category before the claim window closes |
| Replenishment | Zone stockouts > 100 in a day | Raise min/max or add a replen shift for the named zone |

## 6. Build plan

1. `data/seed.py`: generates `northpeak.db` (SQLite) for 5 weeks of history plus today's overnight orders
2. `data/metrics.py`: SQL + Python that produces `metrics.json` (every on-screen figure and fired rule)
3. `prototype/render.py`: scenes read only from `metrics.json`
4. `prototype/narration.py`: script lines filled from `metrics.json` (numbers spelled out for the voice)
5. GitHub Action: OpenAI text-to-speech (gpt-4o-mini-tts) → clips → timed to scenes → final mix
