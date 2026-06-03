# VisionRetail IQ — AI Retail Operating System

> **VisionRetail IQ** transforms raw CCTV footage into real-time retail intelligence, enabling store operators to understand customer behavior, optimize operations, reduce revenue leakage, and improve in-store conversion.
> 
> The platform combines Computer Vision, Event Streaming, Real-Time Analytics, Predictive Intelligence, and AI-powered decision support into a unified operational intelligence layer.

<img width="1536" height="1024" alt="0bdfd5c4-f22c-4b53-aa60-aa5a4f1b2ddb" src="https://github.com/user-attachments/assets/7d4491a2-2560-4f79-a992-8159ac790e7c" />

## 🚀 Core Capabilities

* **Visitor Detection & Tracking**: Integrates YOLOv8n and ByteTrack to track visitors in real-time.
* **Cross-Camera Identity Resolution**: Re-identifies visitors across cameras using bounding box height signatures within temporal constraints (rejects facial recognition to preserve privacy and face-blur compliance).
* **Advanced Staff Exclusion Engine**: Classifies store associates dynamically using HSV torso color-uniform matching and behavioral duration analysis.
* **Retail Digital Twin**: Renders interactive SVG store layout overlays highlighting customer walking trails, zone hotspots, dead zones, and queue congestion alerts.
* **AI Retail Executive Copilot**: Provides Llama-based natural language insights, daily performance reviews, and ranks operational revenue leakage.
* **Predictive Forecasting**: Computes expected queue depths, checkout times, and daily footfall using regression analytics.
* **Multi-Store Benchmarking**: Side-by-side performance comparison, conversion funnels, and revenue metrics (e.g. comparing Bangalore vs Mumbai store data).

## 🛠️ Technical Stack

| Category | Technologies Used |
|---|---|
| **AI & CV Pipeline** | Python · YOLOv8 · ByteTrack · OpenCV · NumPy |
| **Backend Service** | Python · FastAPI · Async SQLAlchemy · SQLite · Redis |
| **Frontend Web** | Next.js 14 App Router · React · Tailwind CSS · Recharts |
| **Infrastructure** | Docker · Docker Compose · Structured Logging · pytest |


## 📁 System Architecture

```
CCTV Cam Feeds (Entry, Floor, Billing)
    │
    ▼
pipeline/detect.py  ──────► Runs YOLOv8 + ByteTrack
    │                       Extracts HSV torso crops to classify staff
    │                       Calculates Y-crossing tripwires for entries/exits
    │                       Checks temporal BB height signatures for Re-ID
    ▼
events_output.jsonl ──────► Validated JSONL schema flushes (idempotent UUIDs)
    │
    ▼
POST /events/ingest ──────► FastAPI gateway writes to SQLite (aiosqlite)
    │                       Maintains active occupancy caches in Redis
    │
    ├── GET /stores/{id}/metrics   ──────► Live KPIs
    ├── GET /stores/{id}/funnel    ──────► Conversion funnel (excludes staff)
    ├── GET /stores/{id}/heatmap   ──────► Dynamic zone frequencies
    ├── GET /stores/{id}/anomalies ──────► Queue spike / conversion drop warnings
    └── GET /health                ──────► Observability (CCTV FPS & stale status)
    │
    ▼
Next.js Client Dashboard    ──────► Polls frontend API proxy routes (5s/15s)
```


## ⚡ Quick Start

### Option A: Complete Docker Deployment (Recommended)
Launch the database, API server, Redis cache, and Next.js client UI in a single step:
```bash
# Clone the repository
git clone https://github.com/UjjwalSaini07/VisionRetail-IQ.git
cd VisionRetail-IQ

# Configure environment variables
cp .env.example .env

# Build and start containers
docker compose up --build
```
* **Interactive Live Dashboard**: [http://localhost:3000](http://localhost:3000)
* **Backend Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)


### Option B: Local Developer Installation

#### 1. Setup Backend API Server
```bash
# Create and activate a python environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Unix/macOS:
source .venv/bin/activate

# Install required packages
pip install -r requirements.txt
pip install opencv-python ultralytics

# Copy and edit settings
cp .env.example .env

# Run FastAPI server
python app/main.py
```

#### 2. Run the CCTV Video Pipeline
Verify that MP4 clips are located under `resources/clips/Store 1` and `resources/clips/Store 2`.
```bash
# Run YOLO pipeline (detects events, handles fallbacks, and writes JSONL logs)
python pipeline/detect.py --store STORE_MUM_001 --output resources/events_seed.jsonl

# Ingest the generated event stream into the SQLite database
python pipeline/ingest_jsonl.py resources/events_seed.jsonl
```

#### 3. Launch Frontend Client
```bash
cd frontend
npm install
npm run dev
```


## 📁 Repository Directory Structure

```
VisionRetail-IQ/
├── pipeline/              # Computer Vision Video Pipeline
│   ├── detect.py          # Main loop (YOLOv8 + ByteTrack + Fallbacks)
│   ├── tracker.py         # Visitor height-profile Re-ID & Dwell math
│   ├── staff_classifier.py# HSV Torso Color uniform matchers
│   ├── direction_detector.py # Tripwire directional crossing triggers
│   ├── pos_correlator.py  # Attributes cash transactions to CV shoppers
│   ├── emit.py            # Event validator & JSONL stream flusher
│   ├── dedup.py           # Multi-camera overlapping event suppressors
│   ├── seed_events.py     # POS seeder script generating simulated paths
│   └── run.sh             # Video pipeline automation script
├── app/                   # FastAPI Backend Application
│   ├── main.py            # API Gateway entrypoint & database lifespan seeds
│   ├── database.py        # SQLite async connection session configuration
│   ├── models.py          # Pydantic schemas and database models
│   ├── ingestion.py       # Event batch ingestion handlers
│   ├── metrics.py         # Footfalls & conversion calculator
│   ├── funnel.py          # Non-buyer/buyer session trackers
│   ├── heatmap.py         # Zone visit densities
│   ├── anomalies.py       # Alert warnings & recommendations engine
│   ├── health.py          # CCTV camera observability telemetry
│   ├── startup_seed.py    # Startup SQLite data seeder
│   └── config.py          # Environment settings loader
├── frontend/              # Next.js Web Dashboard
│   ├── app/               # Page routing proxy segments
│   │   ├── dashboard/     # Retail Analytics digital twin client
│   │   └── api/           # Node API Proxy forwarders
│   ├── public/            # Logo images & static assets
│   └── package.json
├── docs/                  # Production-Grade Documentation Guides
│   ├── DESIGN.md          # Visual compliance design choices
│   ├── CHOICES.md         # Architecture trade-offs
│   ├── ARCHITECTURE.md    # Database schemas & component flow diagram
│   ├── API_REFERENCE.md   # Complete endpoints schema references
│   ├── SETUP_GUIDE.md     # Installation & configuration manual
│   ├── PIPELINE_UNDERSTANDING.md # CV detectors & tripwires logic
│   ├── FRONTEND_GUIDE.md  # Client layouts & proxy routes
│   ├── SIMULATOR_SPEC.md  # Shopper simulation and override specs
│   ├── TROUBLESHOOTING.md # Error resolutions & port locks
│   └── AUTHOR_AND_VISION.md # Author profile & Vision statements
├── tests/                 # pytest unit test files (>70% coverage)
├── resources/             # Store database resources (CSV/Clips/Layout)
│   ├── store_layout.json  # Store cameras & zones coordinates definitions
│   └── pos_transactions.csv # Real raw POS transaction ledger
├── docker-compose.yml
├── .env.example
└── README.md
```


## 🧪 Running Unit Tests

VisionRetail IQ features a test suite with **over 70% code coverage** covering pipeline algorithms, API routers, database schemas, and edge case parameters:

```bash
# Activate virtual environment and run tests
pytest tests/ -v --tb=short

# Run tests with code coverage summary
pytest tests/ --cov=app --cov-report=term-missing
```


## 👨‍💻 Author & Lead Architect

### Ujjwal Saini
* **Portfolio**: [ujjwalsaini.vercel.app](https://ujjwalsaini.vercel.app/)
* **GitHub**: [@UjjwalSaini07](https://github.com/UjjwalSaini07)
* **LinkedIn**: [@ujjwalsaini07](https://linkedin.com/in/ujjwalsaini07)
* **Twitter/X**: [@UjjwalSx007](https://x.com/UjjwalSx007)
* **Email**: [ujjwalsaini0007+rnp@gmail.com](mailto:ujjwalsaini0007+rnp@gmail.com)


## 📜 Vision

VisionRetail IQ is built around a simple idea:

**Transform every retail store from a data blind spot into an intelligent, measurable, and optimizable business environment.**

By combining computer vision, behavioral analytics, and AI-powered operational intelligence, VisionRetail IQ enables retailers to move beyond surveillance and into real-time decision-making.
