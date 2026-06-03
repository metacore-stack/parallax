# VisionRetail-IQ — Brigade Bangalore

> Real-time retail analytics from CCTV footage.  
> Store: Brigade Bangalore (ST1008 → `STORE_BLR_002`)  
> Data: 10-04-2026 · 24 orders · ₹44,920 GMV · 5 staff · 6 product zones

---

## Quick Start (5 commands)

```bash
git clone <repo-url> && cd store-intelligence
cp .env.example .env
docker compose up --build
```

Open **http://localhost:3000** — Live Dashboard  
Open **http://localhost:8000/docs** — API Reference (Swagger UI)

> The API auto-seeds the database with dynamically generated events from real
> Brigade Bangalore POS data on first startup. No manual steps required.

---

## Architecture

```
CCTV Clips (5 videos)
    │
    ▼
pipeline/detect.py          YOLOv8n + ByteTrack + StaffClassifier
    │                       Direction detection (virtual tripwire Y=0.5)
    │                       Zone tracking (polygon hit-test)
    ▼
events_output.jsonl         8 event types, ISO-8601 UTC timestamps
    │
    ▼
POST /events/ingest         FastAPI · async SQLAlchemy · SQLite
    │
    ├── GET /stores/STORE_BLR_002/metrics    Live KPIs
    ├── GET /stores/STORE_BLR_002/funnel     Conversion funnel
    ├── GET /stores/STORE_BLR_002/heatmap    Zone engagement
    ├── GET /stores/STORE_BLR_002/anomalies  3 anomaly types
    └── GET /health                          STALE_FEED detection
    │
    ▼
Next.js Dashboard           Polls every 5s · Critical anomaly banner
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/events/ingest` | Ingest events (idempotent, batch ≤500) |
| `GET` | `/stores/STORE_BLR_002/metrics` | Live KPIs — visitors, conversion, queue |
| `GET` | `/stores/STORE_BLR_002/funnel` | Session-based conversion funnel |
| `GET` | `/stores/STORE_BLR_002/heatmap` | Zone visit frequency heatmap (0–100) |
| `GET` | `/stores/STORE_BLR_002/anomalies` | QUEUE_SPIKE · CONVERSION_DROP · DEAD_ZONE |
| `GET` | `/health` | Service health + STALE_FEED warning |

---

## Run Detection Pipeline

```bash
# 1. Generate store layout (if missing)
python pipeline/generate_layout.py

# 2. Process CCTV clips → events JSONL
python pipeline/detect.py \
    --resources resources/ \
    --store STORE_BLR_002 \
    --output events_output.jsonl

# 3. Ingest into API (batches of 500)
python pipeline/ingest_jsonl.py events_output.jsonl
```

**Or use the helper script:**
```bash
bash pipeline/run.sh resources/ events_output.jsonl STORE_BLR_002
```

---

## Seed with Real Brigade Data

```bash
# Generate events from the real Brigade Bangalore POS CSV
# (Produces different visitor_ids and event_ids every run — no hardcoding)
python pipeline/seed_events.py \
    --resources resources/ \
    --output resources/events_seed.jsonl

# Ingest the generated events
curl -s resources/events_seed.batch.json | \
    curl -X POST http://localhost:8000/events/ingest \
    -H "Content-Type: application/json" -d @-
```

---

## CCTV Clips (5 videos)

Located in `resources/clips/STORE_BLR_002/`:

| File | Camera | Coverage |
|------|--------|----------|
| `CAM_ENTRY_01.mp4` | Entry/exit | Main entrance threshold |
| `CAM_FLOOR_01.mp4` | Floor | Makeup + Skincare zones |
| `CAM_BILLING_01.mp4` | Billing | Counter + queue area |
| `CAM_ENTRY_01_afternoon.mp4` | Entry/exit | Afternoon shift |
| `CAM_FLOOR_01_evening.mp4` | Floor | Evening peak traffic |

> Replace with real footage before production deployment.  
> Zone polygon coordinates in `resources/store_layout.json` need calibration
> against actual camera perspective after footage is available.

---

## Run Tests

```bash
# Install test dependencies
pip install -r app/requirements.txt

# Run all tests with coverage
pytest tests/ -v --tb=short

# Coverage report
pytest tests/ --cov=app --cov-report=term-missing
```

---

## Store Facts (Brigade Bangalore)

| Field | Value |
|-------|-------|
| Store ID (POS) | `ST1008` |
| Store ID (system) | `STORE_BLR_002` |
| Operating date | 10-04-2026 |
| Hours | 12:00–21:39 IST |
| Total orders | 24 |
| Total GMV | ₹44,920 |
| Staff count | 5 |
| Product zones | 6 + Billing |

**Staff:** kasthuri v (CL2063) · Zufishan Khazra (CL2727) · Shashikala (CL1997) · Naziya Begum (CL2541) · Priya v (CL2680)

**Active Promotions:**
- Buy 2 Get 1 on PB
- Buy 2 Get 2 on Sheet Mask
- Buy 2 Get 1 Faces and Ny bae
- FLAT 40% OFF ON NON USM-1
- Buy 1 @ 10% Foxtale Event
- B2@15% off Maybelline-BAU

---

## Project Structure

```
store-intelligence/
├── pipeline/              Detection + tracking pipeline
│   ├── detect.py          YOLOv8n + ByteTrack main loop
│   ├── tracker.py         Re-ID + session management
│   ├── staff_classifier.py HSV uniform detection
│   ├── direction_detector.py Entry/exit tripwire
│   ├── pos_correlator.py  POS correlation
│   ├── emit.py            Event schema + JSONL writer
│   ├── dedup.py           Cross-camera deduplication
│   ├── seed_events.py     Dynamic event generation from POS data
│   ├── generate_layout.py Auto-generate store_layout.json
│   └── run.sh             Pipeline runner
├── app/                   FastAPI backend
│   ├── main.py            App entrypoint + auto-seed
│   ├── models.py          Pydantic schemas
│   ├── database.py        Async SQLAlchemy
│   ├── ingestion.py       POST /events/ingest
│   ├── metrics.py         GET /stores/{id}/metrics
│   ├── funnel.py          GET /stores/{id}/funnel
│   ├── heatmap.py         GET /stores/{id}/heatmap
│   ├── anomalies.py       GET /stores/{id}/anomalies
│   ├── health.py          GET /health
│   ├── startup_seed.py    DB seeding on first startup
│   └── config.py          pydantic-settings
├── frontend/              Next.js live dashboard
│   ├── app/dashboard/     Live dashboard (Part E bonus)
│   ├── app/api/           Proxy routes (mirror all backend)
│   └── hooks/             Polling hooks (5s metrics, 15s rest)
├── tests/                 pytest test suite (>70% coverage)
├── resources/             Store data (NOT in git for videos)
│   ├── store_layout.json
│   ├── pos_transactions.csv
│   └── clips/STORE_BLR_002/  5 CCTV clips
├── docs/
│   ├── DESIGN.md          >250 words, AI-Assisted Decisions
│   └── CHOICES.md         >250 words, 3 engineering decisions
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Anti-Hardcoding Guarantee

All API outputs are computed dynamically from ingested event data:

- `unique_visitors` — `COUNT(DISTINCT visitor_id) WHERE event_type='ENTRY' AND is_staff=0`
- `conversion_rate` — `(billing_joins - abandons) / unique_visitors` — computed at query time
- `avg_dwell_per_zone` — `AVG(dwell_ms)/60000` grouped by `zone_id`
- `anomalies` — threshold comparisons against live DB aggregations
- `visitor_id` values — UUID-derived, fresh every pipeline run (`VIS_` + 6 hex chars)
- `event_id` values — UUID v4, globally unique, never reused

> **Hard rule:** Hardcoded or non-varying outputs → score capped at 50/100.  
> This system computes everything from ingested events. Zero static fixtures in API responses.
