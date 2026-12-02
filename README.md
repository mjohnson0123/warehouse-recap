# Warehouse Recap

Daily morning video briefings for warehouse and fulfillment leaders. Each briefing covers yesterday ("look back"), the day ahead ("today"), and the decisions to make before 9 AM. It is built from WMS data.

**Status:** prototype. All numbers are seeded sample data for a fictional brand (Northpeak Outfitters, Hagerstown DC).

## Prototype

`prototype/render.py` draws a 77-second 1080p briefing frame by frame with Pillow and encodes it with ffmpeg. There is no audio yet.

| Section | Scene | Seed data |
|---|---|---|
| Look back | Headline | 46,180 shipped of 48,612 received, 96.4% on-time ship, backlog 7,940 |
| | Zones | UPH: A 158, B 151, C 118 vs. plan 155; 214 Zone C pick-face stockouts |
| | Carriers | UPS 22,410 (missed pull, 1,850 rolled), FedEx 14,920, USPS 8,850; 8 of 9 LTL/TL loads departed on time |
| | Accuracy and inbound | Mis-ship 0.21%, 312 short picks, dock-to-stock 31 hrs, 14 of 16 POs received |
| Today | Capacity | 59,940 orders to ship vs. 52,300 capacity (820 hrs × 155 UPH ÷ 2.43 units/order) |
| | Timeline | Hot PO, LTL appointments, Wave 3, carrier cutoffs |
| Decisions | Three calls | Overtime, extra UPS trailer, fast-track PO 4471 |

### Run

Requires Python 3 with Pillow, ffmpeg, and the Inter font (`/usr/share/fonts/opentype/inter/`).

```bash
cd prototype
# Preview one frame: scene index, seconds into the scene, output file
python3 render.py still 2 8 zones.png

# Render all scenes, then join them
mkdir -p out
python3 render.py scenes out 0 1 2 3 4 5 6 7 8 9
for i in $(seq 0 9); do echo "file 's0$i.mp4'"; done > out/list.txt
ffmpeg -f concat -safe 0 -i out/list.txt -c copy -movflags +faststart briefing.mp4
```

## Next steps

- Replace the hard-coded figures with a data layer (sample WMS schema with seeded tables, then metric queries)
- Add a narrated voiceover and music bed
- Build connectors for real WMS platforms (Manhattan, Blue Yonder, Körber, Deposco)
- Add role-based cuts: COO (multi-site), GM (single building), transportation
