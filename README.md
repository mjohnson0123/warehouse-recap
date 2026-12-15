# Warehouse Recap

A 6–7 minute broadcast-style morning briefing for e-commerce DC leaders. It covers yesterday's performance, what's already in the building, where today's volume is going, what it costs, and the decisions to make before 9 AM. It's built entirely from WMS, labor, parcel, invoice and dock data.

**Status:** demo. Every number comes from a seeded mock database for a fictional brand (Northpeak Outfitters, Hagerstown DC). See [docs/BLUEPRINT.md](docs/BLUEPRINT.md) for the data model, show rundown and decision rules.

## How it fits together

```
data/seed.py        -> northpeak.db   mock WMS, LMS, parcel, invoice and dock tables (deterministic)
data/metrics.py     -> metrics.json   every on-screen figure and every rule-fired decision
prototype/narration.py -> request     script spelled out for the voice, from metrics.json
GitHub Action (voice.yml)             OpenAI gpt-4o-mini-tts -> one WAV per segment
prototype/show.py   -> scene MP4s     broadcast graphics, timed to each narration clip
prototype/mix.py    -> final MP4      narration + theme music (intro and outro)
```

## Run it

Requires Python 3 with Pillow, numpy and num2words, plus ffmpeg, Inter and Roboto fonts.

```bash
python3 data/seed.py northpeak.db
python3 data/metrics.py northpeak.db metrics.json
python3 prototype/narration.py metrics.json voice/requests/<id>.json prototype/narration.json

# Voice: push the request file to the voice-jobs branch. The Action reads the
# OPENAI_API_KEY repository secret and pushes clips to voice/out/<id>/.
# Build timings.json from voice/out/<id>/manifest.json: {segment key: seconds}.

python3 prototype/show.py plan metrics.json timings.json                  # running order
python3 prototype/show.py still metrics.json cost 7 cost.png               # preview a frame
python3 prototype/show.py render metrics.json out timings.json 0 1 2 ... 15
for i in $(seq -w 0 15); do echo "file 's$i.mp4'"; done > out/list.txt
ffmpeg -f concat -safe 0 -i out/list.txt -c copy out/video.mp4
python3 prototype/mix.py metrics.json timings.json voice/out/<id> theme.mp3 out/video.mp4 briefing.mp4
```

The theme music isn't in the repo; pass your own file to `mix.py`.

## Show rundown

Intro · top three · scorecard · labor · root cause · carriers · parcel cost · money left on the table · accuracy and inbound · in the building · carrier load plan · dock and freight · day ahead · decisions before 9 AM · this week · close

`prototype/render.py` is the first 77-second prototype, kept for reference.

## OpsCast food production demo (`food/`)

A second configuration: Chesapeake Specialty Foods, a fictional contract snack manufacturer (4 lines, 2 shifts). Warehouse Recap files are untouched.

```bash
python3 food/seed.py db                         # 7 separate system DBs: erp, mes, lms, qms, inventory, finance, maintenance
python3 food/engine.py db food_metrics.json     # cross-system findings + reconciliation checks (exits 1 if any fail)
python3 food/narration.py food_metrics.json voice/requests/<id>.json
python3 food/show.py render food_metrics.json out timings.json 0 1 ... 14
python3 food/mix.py food_metrics.json timings.json voice/out/<id> theme.mp3 out/video.mp4 briefing.mp4
```

Published at `/food/` on the Pages site.
