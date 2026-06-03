# DESIGN.md — VisionRetail-IQ

## Business Context

VisionRetail-IQ's Brigade Bangalore store (ST1008, Brigade Road) operates in a competitive
offline retail environment where analytics has historically been a blind spot. This system
bridges that gap — converting raw CCTV footage from three cameras into actionable store
metrics including conversion rate, zone dwell, queue depth, and anomaly detection.

Real data processed on 10-04-2026: 24 orders, Rs 44,920 GMV, 5 identified staff, 6 product
zones (MAKEUP, SKINCARE, BATH_BODY, HAIR, FRAGRANCE, PERSONAL_CARE). Store ID in POS data
is ST1008 which maps to STORE_BLR_002 in our event schema.

## Architecture Overview

The system has three layers: a Python detection pipeline, a FastAPI analytics backend,
and a Next.js live dashboard.

**Detection Pipeline:** Raw CCTV clips (CAM_ENTRY_01, CAM_FLOOR_01, CAM_BILLING_01) are
processed by `pipeline/detect.py` using YOLOv8n + ByteTrack. Each detected person is
assigned a stable `visitor_id` (format: `VIS_{6hex}`) for their session duration. Direction
detection at CAM_ENTRY_01 uses a virtual tripwire at Y=0.5 in normalised frame coordinates —
downward crossing = ENTRY, upward = EXIT. Staff classification uses HSV colour matching
against VisionRetail-IQ's purple/navy uniform palette. Events are emitted as JSONL conforming to
the exact schema with ISO-8601 UTC timestamps derived from `clip_start_time + frame_offset/fps`.

**Analytics Backend:** FastAPI with async SQLAlchemy on SQLite. Six endpoints: POST /events/ingest
(idempotent by event_id, partial-success batch up to 500), GET /stores/{id}/metrics (unique
visitors, conversion rate, zone dwell, queue depth, abandonment rate), GET /stores/{id}/funnel
(session-based, REENTRY never double-counted), GET /stores/{id}/heatmap (normalised 0–100),
GET /stores/{id}/anomalies (QUEUE_SPIKE, CONVERSION_DROP, DEAD_ZONE with Brigade-specific
suggested actions), and GET /health (STALE_FEED warning when last event >10 minutes ago).

**Frontend:** Next.js App Router with Next.js API proxy routes mirroring every backend
endpoint. Dashboard polls at 5-second intervals for metrics and 15 seconds for anomalies,
funnel, and heatmap. Critical anomalies render as a red alert banner. Zone heatmap shows
all 6 real Brigade zones with purple intensity proportional to normalised visit frequency.

## Component Diagram

```
CCTV Clips
    |
    v
[YOLOv8n + ByteTrack] --> [StaffClassifier (HSV)]
    |                          |
    |                    [DirectionDetector]
    |                          |
    v                          v
[VisitorTracker + Re-ID] --> [CrossCameraDeduplicator]
    |
    v
[EventEmitter] --> events_output.jsonl
    |
    v
POST /events/ingest --> SQLite (async SQLAlchemy)
    |
    +-- GET /stores/{id}/metrics
    +-- GET /stores/{id}/funnel
    +-- GET /stores/{id}/heatmap
    +-- GET /stores/{id}/anomalies
    +-- GET /health
    |
    v
Next.js Dashboard (polls 5s/15s) --> Live KPIs, Heatmap, Funnel, Anomaly Banner
```

## AI-Assisted Decisions

### 1. Staff Classifier Design

I asked Claude to compare three approaches for identifying the 5 known Brigade staff:
(a) trained re-identification classifier (OSNet/torchreid), (b) HSV colour-based uniform
detection, (c) movement-based heuristic (staff tend to stay in assigned zones longer).

Claude recommended (a) for highest accuracy but acknowledged the zero labelled training
data constraint. I chose (b) because: zero labels needed, VisionRetail-IQ staff wear identifiable
purple/navy uniforms, and inference takes <1ms per crop vs 40ms+ for a trained model.
Movement heuristic (c) was rejected because staff must be classified at the entry camera
where they've just entered — not enough dwell history to classify accurately.

**Where I disagreed with Claude:** Claude suggested using face recognition as a fallback
for the 5 named staff members. I rejected this entirely — face blur is a legal requirement
in CCTV deployments in India, making face-based recognition unreliable and legally
questionable. HSV uniform detection is both faster and more compliant.

### 2. Re-ID Strategy

Claude suggested OSNet torchreid for appearance-based person Re-ID across camera views.
I evaluated this and rejected it for three reasons: (1) face blur destroys the most
discriminative features OSNet relies on, (2) OSNet adds ~400ms per frame even on GPU —
unacceptable for near-real-time processing, (3) the use case is same-day re-entry within
30 minutes, where bounding-box height similarity is sufficient because the same person
will appear at the same camera position with similar apparent size.

I chose bounding-box height similarity within a 30-minute window. This approach costs
~0.01ms per check and handles the Brigade store's re-entry use case accurately. The
30-minute window was chosen to match typical retail browse-and-return behaviour (check
other stores on Brigade Road, return for purchase decision).

### 3. Timestamp Derivation

Claude initially suggested using `datetime.utcnow()` as the event timestamp. I corrected
this: wall clock time creates timestamp drift when video is processed offline or replayed.
The correct approach is `clip_start_time + frame_offset/fps`, where `clip_start_time` is
read from `store_layout.json` (2026-04-10T06:30:00Z = 12:00 IST for Brigade Bangalore)
and `frame_offset` uses `cv2.CAP_PROP_POS_MSEC`. This gives accurate ISO-8601 UTC
timestamps anchored to the actual store operating time on 10-04-2026.

## Schema Design Rationale

**zone_id null for ENTRY/EXIT:** A visitor's location is undefined at the moment of
crossing the entry threshold — they are neither inside a zone nor outside. Setting null
prevents false attribution of entry events to whichever zone polygon happens to overlap
the entrance.

**confidence never suppressed:** Low-confidence detections are flagged but always emitted.
Downstream consumers (API aggregations, anomaly detectors) can filter by confidence
threshold for their specific use case. Suppressing at the pipeline level permanently
discards information that might be relevant to detecting edge cases like partially-occluded
staff or group entries.

**REENTRY event type:** Using a dedicated REENTRY type (not a second ENTRY) ensures the
funnel endpoint can accurately count unique sessions without double-counting re-entries.
SQL queries simply filter `event_type = 'ENTRY'` for the Entry funnel stage.

## Known Limitations

1. HSV staff classification ranges are calibrated to typical Purplle uniform colours — they
   require visual inspection of actual Brigade Bangalore footage to fine-tune. Incorrect
   ranges could misclassify customers as staff.

2. Bounding-box height Re-ID has a height ambiguity edge case: two different customers of
   similar height entering within the 30-minute window could cause visitor_id confusion.
   In practice this is rare and the 0.05 height tolerance is conservative.

3. Zone polygon coordinates in store_layout.json are approximate (derived from store
   layout schematic, not from actual camera calibration). Accurate zone attribution
   requires running the footage and manually aligning polygons to camera perspective.

4. Cross-camera deduplication uses a 3-second window — this assumes CAM_ENTRY_01 and
   CAM_FLOOR_01 are synchronised. Timestamp drift between cameras would require a larger
   window or time-sync step.
