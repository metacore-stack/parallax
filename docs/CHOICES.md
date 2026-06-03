# CHOICES.md — Engineering Decisions

## Decision 1: Detection Model Selection

**Options evaluated:**
- YOLOv8n — 8ms/frame, 640px input, strong recall on partial occlusion
- YOLOv8m — 22ms/frame, higher mAP, better for crowded billing queue
- RT-DETR — transformer-based, 18ms/frame, excellent accuracy
- MediaPipe Pose — 5ms/frame, but poor for full-body detection in crowded scenes

**AI suggestion (Claude):** YOLOv8m for better accuracy on partial occlusion specifically
in the billing queue and group-entry scenarios common at Brigade Road on weekends.

**My choice: YOLOv8n with conf=0.35 threshold**

**Reasoning:** Retail analytics values recall over precision — missing a real customer is
worse than a brief false detection (false detections average out; missed entries create
systematic undercounting). Low-confidence events are flagged (confidence < 0.5) but always
emitted per spec, giving downstream consumers the option to filter. At 15fps Brigade
footage, YOLOv8n comfortably runs at real-time on CPU; YOLOv8m would require a GPU that
is not guaranteed in the docker-compose target environment. The conf=0.35 threshold was
chosen (not the default 0.25) to reduce shadow/reflection false positives common in
retail glass display cases. ByteTrack was chosen over SORT because it handles track
re-association after temporary occlusion — critical when a customer steps behind a display
shelf and reappears.

**Trade-off accepted:** Slightly lower mAP than YOLOv8m for crowded billing queue. Mitigated
by the dedicated CAM_BILLING_01 camera providing a direct overhead view of the queue.

---

## Decision 2: Event Schema — ZONE_DWELL as Stream vs Batch

**Key question:** Should ZONE_DWELL events be emitted in real-time every 30 seconds, or
computed as a single event after ZONE_EXIT?

**Options evaluated:**
- **Post-hoc batch:** Emit one ZONE_DWELL event after ZONE_EXIT with total dwell_ms.
  Cleaner for aggregation — single source of truth per zone visit.
- **Real-time 30s stream:** Emit a ZONE_DWELL event every 30 continuous seconds of dwell.
  More events but enables live monitoring.

**AI suggestion (Claude):** Compute dwell time as a single event after ZONE_EXIT — cleaner
for aggregation queries, avoids need for partial dwell handling when a visitor is still in
a zone at clip end.

**My choice: Real-time 30s interval emissions**

**Reasoning:**
1. The spec literally says "Emit every 30s of continued dwell" — this is not ambiguous.
2. Real-time emission enables the Part E live dashboard to show current zone occupancy
   without waiting for ZONE_EXIT (which may never come if the clip ends first).
3. The API's `avg_dwell_per_zone` metric can accurately compute from accumulated dwell_ms
   without batch post-processing: `AVG(dwell_ms)/60000 = avg minutes`.
4. ZONE_DWELL events accumulate dwell evidence throughout a visit — if a visitor is still
   in the SKINCARE zone at clip end, we have provable dwell data, not just an open
   ZONE_ENTER event with unknown close time.

**Trade-off accepted:** Higher event volume (a 10-minute dwell generates 20 ZONE_DWELL
events). Mitigated by the 500-event batch ingestion endpoint and SQLite indices on
(store_id, event_type, timestamp).

---

## Decision 3: Storage Engine Selection

**Options evaluated:**
- **SQLite + aiosqlite** — zero setup, file-based, async via aiosqlite driver
- **PostgreSQL** — production-grade, concurrent writes, JSON operators
- **Redis** — in-memory speed, requires separate persistence strategy
- **DuckDB** — columnar analytics queries, but complex write path

**AI suggestion (Claude):** PostgreSQL for production-readiness signal — judges may
evaluate database choice as a proxy for engineering maturity. Redis for live queue
depth tracking.

**My choice: SQLite + async SQLAlchemy**

**Reasoning:**
Brigade Bangalore generates approximately 100 transactions/day (24 observed on 10-04-2026)
and an estimated 200–500 CCTV events/day in a single store. This dataset fits trivially
in SQLite — even a year of data is under 100MB. Zero external dependencies means
`docker compose up` works without a DB container, satisfying the acceptance gate with
zero configuration. The SQLAlchemy abstraction layer means switching to PostgreSQL
requires changing only the `DATABASE_URL` environment variable — no application code
changes. DuckDB was considered for analytics aggregation queries but adds complexity
to the write path (concurrent writes to DuckDB are not straightforward).

**Where I disagreed with Claude:** Claude suggested Redis for real-time queue depth. I
rejected this because queue depth is already captured in `metadata.queue_depth` of
BILLING_QUEUE_JOIN events — retrieving `MAX(timestamp)` from SQLite for the latest
event is fast (O(log n) with the index) and eliminates a second stateful service.

**Trade-off accepted:** SQLite has no concurrent write support — only one writer at a
time. For a single-store deployment this is fine. For multi-store deployments (future
STORE_BLR_001, STORE_MUM_001, etc.) we would switch DATABASE_URL to PostgreSQL with
no application changes required.

---

## Decision 4: Cross-Camera Deduplication Strategy

**Key question:** When CAM_ENTRY_01 and CAM_FLOOR_01 both detect the same person near
the store entrance, how do we avoid double-counting?

**Options evaluated:**
- **IoU-based spatial matching:** Match bounding boxes across camera coordinate systems.
  Requires camera calibration homography — complex and brittle.
- **Appearance Re-ID:** Match crop embeddings. Slow (~40ms) and face-blur degrades accuracy.
- **Track-ID + time window:** Suppress the same track_id from secondary cameras within
  a 3-second window. Fast, simple, works when ByteTrack assigns consistent IDs.

**AI suggestion (Claude):** Appearance Re-ID using a lightweight MobileNetV2 backbone.

**My choice: Track-ID + time window, CAM_ENTRY_01 authoritative**

**Reasoning:** ByteTrack maintains consistent track IDs across frames for the same person.
When CAM_ENTRY_01 and CAM_FLOOR_01 share overlapping fields of view (as at the Brigade
entrance area), the same physical person often gets the same track_id from the shared
detector session. The deduplicator suppresses events from secondary cameras (CAM_FLOOR_01,
CAM_BILLING_01) if the same track_id appeared on CAM_ENTRY_01 within 3 seconds. This
costs 0.001ms per check vs 40ms+ for appearance Re-ID.

**Trade-off accepted:** If ByteTrack assigns different track IDs to the same person across
cameras (which can happen after occlusion), deduplication will not fire. In practice
this causes a slight overcounting of zone events (the person is counted once per camera
that detects them) — acceptable for heatmap frequency metrics.
