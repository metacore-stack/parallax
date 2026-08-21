# Parallax

### Store Intelligence Platform for Physical Retail

> **Parallax turns the cameras a store already has into a real-time operating layer for the business.**
>
> It reads ordinary CCTV feeds, converts them into a validated stream of shopper events, and returns them to store teams as live metrics, explainable recommendations, and revenue actions denominated in currency — with no facial recognition, no biometric storage, and no new hardware.

The name is taken from the multi-view geometry the system depends on: one shopper, observed from several angles, resolved into a single truthful session. That idea runs through the whole platform — every number on the dashboard can be traced back through the events, cameras and reasoning steps that produced it.

<img width="1536" height="1024" alt="Parallax product overview — CCTV intelligence, behavioural analytics, revenue impact and actionable insights as a single retail operating system" src="https://github.com/user-attachments/assets/7d4491a2-2560-4f79-a992-8159ac790e7c" />

<sub><b>Product overview.</b> The banner above is the one-slide summary of the platform. On the left, a live camera view with detection boxes and a traced walking path — this is the raw input. On the right, the same store rendered as a digital twin: heat-mapped zones, a highlighted billing queue and a flagged dead zone. Between them sits the product itself — a KPI rail (live visitors, conversion rate, revenue, average dwell, queue depth, abandonment rate), a live digital-twin heatmap, a revenue-leakage breakdown by cause, an AI recommendation carrying expected impact and a confidence score, a store health score with its weighted components, a visitor journey strip from entry to exit, an AI decision timeline, a predictive insights panel, and a copilot answering a plain-language question. The eight capability pillars framing the image — real-time intelligence, digital twin, visitor journey, revenue intelligence, predictive analytics, explainable AI, action centre, executive summary and multi-store view — are each implemented, and each is shown in the product tour further down.</sub>

---

## Contents

| Section | What it covers |
|---|---|
| [The problem](#the-problem-in-business-terms) | Why physical stores are a data blind spot |
| [What Parallax does](#what-parallax-does) | Capability summary for a business reader |
| [Product tour](#product-tour) | Annotated walkthrough of every dashboard surface |
| [Architecture](#platform-architecture) | Runtime topology and data flow |
| [Vision pipeline](#the-computer-vision-pipeline) | Detection, tracking, Re-ID, staff exclusion |
| [Event contract & data model](#event-contract--data-model) | Schema, storage, indexing |
| [Intelligence layer](#intelligence--explainability-layer) | Evidence packages, confidence scoring, LLM strategy |
| [API surface](#api-surface) | ~30 endpoints across ten routers |
| [Reliability](#reliability-observability--performance) | Health, latency, caching, degradation |
| [Privacy](#privacy-by-design) | Why there is no face recognition |
| [Edge cases](#edge-cases-handled) | Real-world failure modes covered |
| [Engineering capability](#engineering-capability-demonstrated) | The skills this build evidences |
| [Quick start](#quick-start) | Docker and local development |
| [Repository layout](#repository-layout) | Where everything lives |
| [Testing](#testing--quality) | Suite composition and coverage |
| [Roadmap](#roadmap) | Where the platform goes next |

---

## The problem, in business terms

E-commerce has known its conversion rate to two decimal places for twenty years. A physical store, running the same brand and the same catalogue, usually knows two things at the end of the day: how much it sold, and roughly how busy it felt.

Everything in between is invisible:

- How many people actually walked in, as opposed to walked past.
- Which fixtures held attention and which were ignored.
- How many customers reached the till, then left the queue without buying.
- Whether today's conversion was normal for this store, on this day, at this hour.
- What a manager should do about it in the next thirty minutes.

The cameras that could answer these questions are already installed in almost every store — but they are wired to a recorder, not to the business. Parallax closes that gap: the same feeds become a measured, queryable, explainable operating layer, and the answers arrive while the shift is still running rather than in a report next month.

---

## What Parallax does

| Capability | What it means on the shop floor |
|---|---|
| **Visitor detection & tracking** | Every person who enters is detected and tracked continuously across frames, with a stable identity for the length of their visit. |
| **Entry / exit direction logic** | A virtual tripwire with directional debounce separates people entering from people leaving, so footfall counts visits — not movements past the door. |
| **Cross-camera identity resolution** | A shopper who walks from entrance coverage into floor and billing coverage is recognised as one session, not three separate visitors. |
| **Staff exclusion** | Associates are identified and removed from customer metrics by uniform colour signature and by behavioural duration, so conversion is measured against real shoppers. |
| **Zone analytics & digital twin** | The store layout is modelled as polygonal zones; occupancy, dwell, traffic density, dead zones and walking trails are rendered on an interactive live map. |
| **Queue intelligence** | Billing queue depth is tracked continuously; joins, waits and abandonments are separate, first-class events. |
| **Conversion funnel** | Entry → zone visit → billing queue → purchase, measured in sessions rather than raw events, with drop-off at each stage. |
| **Revenue leakage attribution** | Lost revenue is decomposed by cause — queue abandonment, dead zones, high-dwell/low-conversion, exit without purchase — and ranked by recoverable value. |
| **Anomaly detection** | Queue spikes, conversion drops against a rolling seven-day baseline, and dead zones are detected and raised with a suggested remedy. |
| **Predictive forecasting** | Next-15/30/60-minute queue depth, next-hour footfall, conversion run-rate and end-of-day revenue projections, each with a confidence score. |
| **Explainable AI throughout** | Every metric and recommendation opens into supporting metrics, a numbered reasoning chain, data provenance and a five-factor confidence breakdown. |
| **Executive action centre** | Recommendations are prioritised, carry an expected lift and a recoverable amount, and are marked executed — with a tracker measuring what those actions actually recovered. |
| **Operations copilot** | A conversational assistant answers plain-language questions about revenue, staffing, queues and alerts against live store state. |
| **Multi-store benchmarking** | Stores are compared side by side on revenue, conversion and health, with rankings across the estate. |
| **Audit trail** | Every API call, staff-detection decision and AI recommendation is written to a searchable, permanent audit log. |

---

## Product tour

The captures below are taken from a running deployment with live data flowing. They are ordered as the dashboard reads, top to bottom, so the sequence doubles as a walkthrough of the system's surfaces.

> *Interface visuals in this README were captured while the platform carried its earlier working title; the wordmark visible in the banner and screenshots predates the current naming.*

### Command bar, executive summary and the KPI rail

<table>
  <tr>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/c8994a6b-127a-48ee-9bb0-bdd5dae2d794" alt="Dashboard header with store selector, health score, ingestion rate and camera status, above the AI executive summary and the six-tile KPI rail" width="1200"/>
      <br/>
      <b>1 · Operations header &amp; executive summary</b>
      <br/>
      <sub>The top bar is the system's vital-signs strip: selected store and city, overall status, store health score, live ingestion rate in events per minute, mean API latency in milliseconds, and one status dot per camera. Beside it sit the mode controls — live CV feed versus historical POS replay, the operator role, the presenter demo trigger and the copilot launcher. Below it, the executive summary states the day in one sentence (footfall, conversion, revenue), then names the top operational risk, the top opportunity, estimated recoverable revenue and the conversion trend, followed by a single recommended action. The KPI rail underneath carries daily revenue, conversion rate, live queue depth, average dwell, abandonment rate and the store health index — each with its own <i>Explain</i> control.</sub>
    </td>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/e51db383-f156-4fa0-b966-969437d36140" alt="AI evidence drawer expanded showing supporting metrics with deltas and a numbered reasoning chain" width="1200"/>
      <br/>
      <b>2 · Evidence drawer — why the system believes it</b>
      <br/>
      <sub>The same summary with its evidence drawer opened. Nothing here is a black box: the supporting metrics are listed with their movement against baseline (conversion rate down, queue wait up, billing abandonment sharply up, daily GMV flat), followed by a numbered reasoning chain that walks from observation to conclusion — conversion measured against a 30% baseline, queue wait against a three-minute threshold, abandonment identified as the mechanism suppressing close rate, revenue confirmed on target within ±5%. The header badge carries the confidence level and the rupee impact attached to the finding.</sub>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/85ea1dac-ad37-452a-aa93-897d656fd1f7" alt="Data provenance panel showing events, sessions and transactions analysed, above the presenter control console and diagnostics engines" width="1200"/>
      <br/>
      <b>3 · Data provenance &amp; the live control console</b>
      <br/>
      <sub>Expanding <i>Data Sources</i> exposes exactly what the conclusion was computed from — events analysed, sessions analysed, transactions analysed and which stores were in scope. Beneath the KPI rail sits the control console used to demonstrate the system under stress: inject a shopper, trigger a queue spike, force a conversion drop, freeze a zone into a dead zone, or reset all overrides. Because these overrides drive the same ingestion path as real detections, every downstream panel — anomalies, forecasts, leakage, copilot — reacts exactly as it would in production.</sub>
    </td>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/96a6c89a-cb9b-48f3-9f8f-b748fcbcbda0" alt="Explainable AI metric analysis modal decomposing the store health score into evidence and reasoning" width="1200"/>
      <br/>
      <b>4 · Explainable metric analysis</b>
      <br/>
      <sub>The <i>Explain</i> control on any KPI opens a full metric analysis. Here the store health index of 96/100 is stated in plain language, then decomposed into the supporting metrics that moved it, a four-step reasoning chain with thresholds and baselines shown inline, the estimated financial impact, and the underlying data sources. This is the same evidence contract used by every AI surface in the product — one builder, one confidence model, one provenance format.</sub>
    </td>
  </tr>
</table>

### Diagnostics, forecasting and leakage attribution

<table>
  <tr>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/d9807814-ba15-44ca-bd8b-7504b73de221" alt="Operations diagnostics console with revenue leakage engine, queue depth forecasting, conversion forecasting and multi-store benchmarks" width="1200"/>
      <br/>
      <b>5 · Retail operations diagnostics console</b>
      <br/>
      <sub>Four engines side by side. <i>Revenue leakage</i> names a specific loss with its remedy, an opportunity audit and a confidence figure. <i>Cashier queue depth forecasting</i> projects checkout depth at 15, 30 and 60 minutes from live shopper itineraries, and shows its drivers — visitor inflow rate, cashier throughput, net queue growth — so the projection can be argued with. <i>Predictive conversion forecasting</i> runs four projections (next-hour footfall, queue growth, conversion probability run-rate, end-of-day revenue), each annotated with the operational reason behind it and its own confidence. <i>Multi-store benchmarks</i> ranks the estate on revenue and conversion.</sub>
    </td>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/0a36efb0-44f2-4b23-abd9-5728a8ae1112" alt="Retail command centre alongside ranked revenue leakage attribution with root cause, impact and suggested action" width="1200"/>
      <br/>
      <b>6 · Command centre &amp; revenue leakage attribution</b>
      <br/>
      <sub>The command centre states the current operating position — cleared checkout sales, conversion run-rate, queue summary — and lists live findings with evidence attached. Beside it, leakage attribution converts behaviour into money: estimated daily and weekly loss, the share considered recoverable, then ranked causes. Each rank carries a category tag, a confidence score, a description of the behaviour, the root cause, the measured impact and a concrete suggested action such as opening a second register during peak hours.</sub>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/2f761635-f575-402d-a971-6b13d6aa8d55" alt="AI decision timeline showing cause and effect, next to the executive action centre with priority grades and execute controls" width="1200"/>
      <br/>
      <b>7 · Decision timeline &amp; executive action centre</b>
      <br/>
      <sub>The timeline reconstructs the shift as a causal chain — a peak traffic arrival at the entrance, an engagement spike in a product zone, checkout clearance returning to nominal — with the impacted metric and confidence recorded at each step. The action centre turns those findings into work: each item is graded by priority, carries its supporting evidence, states the lifting potential and the recoverable amount, and can be marked executed. Nothing is recommended without a number attached to it.</sub>
    </td>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/56a8d750-d561-4311-bd69-840432922ba3" alt="Digital twin occupancy map with live shopper markers and journey trail, beside the explainable store health index breakdown" width="1200"/>
      <br/>
      <b>8 · Digital twin &amp; explainable health index</b>
      <br/>
      <sub>The store rendered as a live 2D occupancy map: zones drawn to the real layout, each labelled with active shopper count, individual shopper markers carrying their session identifier, the billing counter showing live queue depth, and a dashed trail drawing one selected customer's path across the floor. A second tab switches the same view to a simulated CCTV vector stream. On the right, the health index of 96/100 is broken into its weighted components — conversion performance, revenue performance, queue efficiency, customer experience, operational stability and camera health — so a score is never a single opaque number.</sub>
    </td>
  </tr>
</table>

### Zone drill-down, journeys and team performance

<table>
  <tr>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/aca2d926-acf7-435d-8139-77797a93a432" alt="Zone intelligence panel showing visits, dwell, conversion, revenue contribution, assigned associate and recommended action" width="1200"/>
      <br/>
      <b>9 · Zone intelligence on click</b>
      <br/>
      <sub>Clicking any zone on the twin opens its dossier: shoppers currently inside, daily visits, average dwell, zone conversion rate and revenue contribution, the associate assigned to the area, the promotion currently running there, and an AI read of the zone — in this case a cold spot with low footfall relative to the store average, a quantified revenue opportunity, and the recommended intervention. The journey replay on the right is mid-playback, stepping through one shopper's visit frame by frame.</sub>
    </td>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/9d6e4010-b9b6-486a-9f28-3d1cf4d1caad" alt="Hourly traffic distribution and sales team leaderboard, with journey replay steps and cross-camera Re-ID diagnostics" width="1200"/>
      <br/>
      <b>10 · Hourly traffic, team performance &amp; Re-ID diagnostics</b>
      <br/>
      <sub>Footfall distributed across trading hours, and a team leaderboard ranking associates by assisted count, checkout clearance time and attributed POS value. On the right, the journey replay expands into a timestamped event log — ENTRY at the entrance, ZONE_ENTER into a product zone, successive ZONE_DWELL emissions — each tagged with the camera that produced it. Beneath it, the cross-camera Re-ID diagnostics panel exposes the identity-resolution machinery itself: events ingested, duplicates suppressed, re-entries detected, cross-camera matches made, and the resulting Re-ID accuracy confidence.</sub>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/0e4d72dd-84ec-4b4e-9a0a-3e16f394b3a2" alt="Store opportunity radar with top opportunity, top risk, best and weakest zones, beside the session-level conversion funnel" width="1200"/>
      <br/>
      <b>11 · Opportunity radar &amp; conversion funnel</b>
      <br/>
      <sub>The radar compresses the day into four judgements — the largest revenue opportunity with its recovery estimate, the largest risk with its loss estimate, the best-performing zone by revenue and the weakest by conversion — then names the highest-performing associate and the single most valuable action available. On the right, the funnel measured in unique sessions: entry, zone visit, billing queue, purchase, with the drop-off percentage at each stage, plus the active alert list and average dwell by zone.</sub>
    </td>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/ecacee09-6036-4f38-b6ab-eb5cb0dfccf2" alt="Impact and recovery tracker with revenue recovered and conversion lift, beside the raw event stream and natural-language query box" width="1200"/>
      <br/>
      <b>12 · Impact tracker &amp; raw event stream</b>
      <br/>
      <sub>Recommendations are held to account: revenue recovered today from resolved leakages, conversion lift achieved, queue time reduced, additional purchases influenced, and how many recommendations were actually executed. Beside it, zone dwell times as a comparative bar chart, and the raw event stream — the unedited telemetry the whole system is built on, scrolling live with event type, visitor identifier, camera, zone and dwell. The query box above it accepts plain-language analytics questions.</sub>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/0b50690d-e31c-4468-afda-8fc0be7ed2ad" alt="Live raw event tail showing zone enter and zone dwell events with camera, zone and dwell duration" width="1200"/>
      <br/>
      <b>13 · Live telemetry tail</b>
      <br/>
      <sub>A closer look at the event stream as it updates: ZONE_ENTER and ZONE_DWELL events arriving second by second, each stamped with its visitor identifier, the camera that observed it, the zone involved and the measured dwell in seconds. This panel is deliberately unpolished — it is the audit surface that lets an operator confirm the dashboard above it is reading reality rather than rendering an impression of it.</sub>
    </td>
    <td align="center">
      <img src="https://github.com/user-attachments/assets/9c3e79e0-ace1-4955-801b-beaeee4aa8e0" alt="Conversational operations copilot answering a revenue question with a structured financial assessment and suggested remediations" width="1200"/>
      <br/>
      <b>14 · Operations copilot</b>
      <br/>
      <sub>The copilot drawer answering a live question about revenue. The response is structured rather than chatty — current GMV, conversion rate, the leakage attributable to billing dropouts and dead zones, then specific remediations — and it ends with one-tap follow-up actions (run revenue analysis, trigger a queue reset, view benchmarks) and an insight confidence figure. Note the header behind it: the dashboard is in historical POS replay mode, so the same interface can be pointed at a past trading day for post-shift review.</sub>
    </td>
  </tr>
</table>

---

## Platform architecture

```mermaid
sequenceDiagram
    autonumber
    participant Cam as CCTV Cameras
    participant Pipe as Edge Vision Pipeline
    participant API as FastAPI Gateway & Analytics
    participant DB as SQLite (WAL) + Redis
    participant UI as Next.js Dashboard

    Cam->>Pipe: Raw video frames
    Note over Pipe: YOLOv8n person detection (conf 0.35)
    Note over Pipe: ByteTrack multi-object tracking
    Note over Pipe: HSV torso uniform check — staff exclusion
    Note over Pipe: Height-signature Re-ID & cross-camera dedup
    Note over Pipe: Zone polygon test, tripwire direction, queue state
    Pipe->>API: POST /events/ingest (batches up to 500, idempotent)
    API->>DB: Async writes, duplicate suppression, cache invalidation
    loop Live polling (2-15s)
        UI->>API: /metrics /funnel /heatmap /anomalies /ai/*
        API->>DB: Indexed SQL aggregation + cached hot reads
        API->>API: Build evidence package, confidence, provenance
        API-->>UI: Typed Pydantic response
    end
    UI->>UI: Render digital twin, funnel, radar, timeline, copilot
```

### Event-driven separation of concerns

```
  [Edge Vision Pipeline] ──► [FastAPI Gateway] ──► [Redis Live Cache]
                                    │
                                    ▼
                            [SQLite Database]
```

- **Event producers.** The vision pipeline writes newline-delimited JSON and POSTs batches to the API. It knows nothing about business logic — it produces `ENTRY`, `EXIT`, `ZONE_ENTER`, `ZONE_EXIT`, `ZONE_DWELL`, `BILLING_QUEUE_JOIN`, `BILLING_QUEUE_ABANDON` and `REENTRY`, and stops there.
- **Gateway.** FastAPI validates each event against a Pydantic contract, enforces idempotency, applies deduplication and staff reclassification, derives queue-abandonment events, then commits asynchronously.
- **Cache.** Redis holds hot reads — live metrics, active anomalies, store context — behind short TTLs, with automatic fallback to an in-process cache when Redis is unavailable.
- **Query engine.** Analytics endpoints run indexed SQL against the event log and assemble typed responses; the dashboard polls on 2-15 second cycles depending on panel volatility.

Decoupling matters here for a specific operational reason: inference must never stall because the database is slow. The pipeline emits and moves on, ingestion absorbs bursts in batches, and the API layer degrades to cached or in-memory reads rather than failing the request.

---

## The computer-vision pipeline

| Stage | Module | Approach |
|---|---|---|
| Detection | `pipeline/detect.py` | YOLOv8n restricted to the person class, confidence 0.35, IoU 0.4, every third frame processed — recall is prioritised over precision because a missed shopper corrupts the funnel permanently, while a false positive can be filtered downstream. |
| Tracking | `pipeline/detect.py` | ByteTrack association, which keeps tracks alive through low-confidence frames and survives partial occlusion behind fixtures. |
| Direction | `pipeline/direction_detector.py` | A virtual tripwire at normalised Y = 0.5 with a micro-movement dead zone, a five-frame direction debounce and a single-fire crossing latch, so loitering at the door cannot inflate footfall. |
| Identity | `pipeline/tracker.py` | Re-identification by bounding-box height signature, scored jointly on height similarity (70%) and temporal proximity (30%): a 5-minute window for cross-camera hand-off, 15 minutes for recently closed sessions, and 30 minutes for genuine re-entry. |
| Staff exclusion | `pipeline/staff_classifier.py` | HSV colour matching over the torso region (25-65% of bounding-box height) against calibrated uniform ranges, with a per-track classification cache and periodic re-evaluation. Reinforced server-side by a behavioural rule: a visitor present beyond 30 minutes with many events and no purchase is reclassified as staff, retroactively, and the decision is written to the audit log. |
| Deduplication | `pipeline/dedup.py` | The same track observed on overlapping cameras within a 3-second window resolves in favour of the entry camera, which is treated as authoritative. |
| Zones | `pipeline/detect.py` | Point-in-polygon tests against the store layout definition drive zone entry, exit and 30-second dwell emission. |
| POS correlation | `pipeline/pos_correlator.py` | Transactions are matched to billing-zone presence inside a five-minute window, separating genuine purchases from queue abandonment. |
| Emission | `pipeline/emit.py` | Schema validation, event-type enforcement, metadata normalisation and confidence clamping — low-confidence events are recorded rather than silently dropped, because suppression is itself a form of data loss. |

**Dwell is streamed, not batched.** A `ZONE_DWELL` event fires every 30 seconds of continuous presence rather than once on exit. A customer browsing for fifteen minutes is therefore visible on the live map for those fifteen minutes, and a truncated video feed still leaves partial dwell evidence behind.

**The pipeline is defensive by default.** Missing clips are resolved by camera-type filename matching, inference errors on a frame are logged and skipped rather than aborting the run, and timestamps are derived from frame offsets against the store's opening time — so footage processed hours later is still anchored to the moment it actually happened.

---

## Event contract & data model

Every event on the wire conforms to one validated shape:

```json
{
  "event_id": "9f1c2f8e-3f4a-4b6a-9f0d-2b7c1e5a44d1",
  "store_id": "store_1",
  "camera_id": "CAM_FLOOR_01",
  "visitor_id": "VIS_d48112",
  "event_type": "ZONE_DWELL",
  "timestamp": "2026-04-10T12:41:07Z",
  "zone_id": "SKINCARE",
  "dwell_ms": 88000,
  "is_staff": false,
  "confidence": 0.92,
  "metadata": {
    "queue_depth": null,
    "sku_zone": "SKINCARE",
    "session_seq": 7,
    "amount": null,
    "salesperson_id": null
  }
}
```

Validation is enforced at the boundary: `event_id` must be a UUID, `visitor_id` must carry the `VIS_` prefix, `confidence` is constrained to `[0,1]`, `event_type` must be one of the eight permitted values, and batches are capped at 500 events.

### Physical schema — what actually ships

Two tables, deliberately:

| Table | Purpose | Indexing |
|---|---|---|
| `events` | The immutable event log; every metric in the product is a projection of this table. | `(store_id, timestamp)`, `(store_id, event_type, timestamp)`, `(store_id, visitor_id)`, unique `event_id` |
| `audit_logs` | Permanent record of API calls, staff-detection decisions and AI recommendations. | Written on every request via middleware |

SQLite runs in WAL mode with a tuned page cache and busy timeout, accessed exclusively through async SQLAlchemy — so moving to PostgreSQL is a `DATABASE_URL` change, not a rewrite.

### Logical model — the domain the analytics layer projects

Sessions, funnels, anomalies, forecasts and leakage are **derived at query time** from the event log rather than stored as duplicated state. This is the entity model those projections represent:

```mermaid
erDiagram
    visitors ||--o{ sessions : "has"
    visitors ||--o{ transactions : "makes"
    sessions ||--o{ events : "generates"
    sessions ||--o{ anomalies : "triggers"
    sessions ||--o{ forecasts : "informs"
    sessions ||--o{ zone_analytics : "populates"
    anomalies ||--o{ ai_insights : "creates"
    anomalies ||--o{ revenue_leakage : "calculates"
    audit_logs ||--o{ ai_insights : "tracks"

    visitors {
        string visitor_id PK
        datetime first_seen
        datetime last_seen
        float height_signature
    }
    sessions {
        string session_id PK
        string visitor_id FK
        datetime start_time
        datetime end_time
        int is_staff
        float session_confidence
    }
    events {
        string event_id PK
        string session_id FK
        string store_id
        string camera_id
        string event_type
        datetime timestamp
        string zone_id
        int dwell_ms
        float confidence
        string metadata
    }
    transactions {
        string transaction_id PK
        string visitor_id FK
        string store_id
        float amount
        datetime timestamp
        string items_list
    }
    anomalies {
        string anomaly_id PK
        string store_id
        string anomaly_type
        string severity
        datetime detected_at
        string zone_id
        string description
    }
    revenue_leakage {
        string leakage_id PK
        string anomaly_id FK
        float estimated_loss
        float monthly_impact
        string category
    }
    forecasts {
        string forecast_id PK
        string store_id
        datetime generated_at
        float arrival_rate
        int predicted_queue_depth
        float confidence
    }
    zone_analytics {
        string record_id PK
        string store_id
        string zone_id
        int total_visits
        int total_conversions
        float avg_dwell_minutes
        float revenue_influence
    }
    ai_insights {
        string insight_id PK
        string store_id
        string category
        string title
        string summary
        float confidence_score
        string reasoning
    }
    audit_logs {
        string log_id PK
        datetime timestamp
        string user_role
        string action
        string details
    }
```

Keeping the event log as the single source of truth means a metric definition can be corrected and the entire history recomputed — no migration, and no drift between stored aggregates and reality.

---

## Intelligence & explainability layer

The rule that governs this layer: **no number appears in the interface without the reasoning that produced it.**

A single evidence service builds every AI response, so the contract is identical whether the surface is a KPI tile, a leakage rank, a forecast or a copilot answer:

- **Supporting metrics** — the values that drove the conclusion, each with its movement against baseline.
- **Reasoning chain** — the numbered steps from observation to recommendation, with thresholds stated.
- **Data provenance** — events, sessions and transactions analysed, the stores in scope and the time window.
- **Confidence score** — a five-factor weighted model: data volume (30%), data freshness (20%), historical consistency (20%), model certainty (20%) and signal strength (10%), resolved to HIGH / MEDIUM / LOW.
- **Business impact** — the estimated recoverable or exposed amount, and a severity grade.

Metric confidence is additionally gated on sample size at the analytics layer, so a conversion rate computed from eight sessions is explicitly marked LOW rather than presented with false authority.

### LLM strategy

Natural-language surfaces — the copilot, the query endpoint, root-cause analysis, revenue opportunities — call a hosted Llama model through Groq with a JSON response contract and low temperature. If no API key is configured, the call fails, or the provider returns an error, the system falls through to a deterministic rules engine that composes the same structured response from live store context. The consequence is that **the product has no hard dependency on an external model provider**: it degrades from generative to deterministic, never from working to broken.

---

## API surface

Roughly thirty endpoints across ten routers. Interactive documentation is generated at `/docs`.

| Group | Endpoints |
|---|---|
| **Ingestion** | `POST /events/ingest` — batched, idempotent, partial-success |
| **Analytics** | `GET /stores/{id}/metrics` · `/funnel` · `/heatmap` · `/anomalies` · `/events` |
| **Configuration** | `GET /config` — store, camera and zone topology |
| **Health** | `GET /health` — service, database, Redis, per-store and per-camera status |
| **Simulation** | `GET /simulator/status` · `/simulator/active` · `POST /simulator/control` |
| **Intelligence** | `GET /ai/command-center` · `/revenue-leakage` · `/revenue-opportunities` · `/queue-forecast` · `/conversion-predictions` · `/rca` · `/health-score` · `/benchmark` · `/store-rankings` · `/daily-summary` · `/decision-timeline` · `/action-center` · `/zone-intelligence/{zone_id}` · `/journey-replay/{visitor_id}` · `/explain` · `/reid-diagnostics` · `/audit-logs` · `POST /ai/copilot/chat` · `POST /ai/query` |

Ingestion semantics are worth stating explicitly, because they are what make the pipeline safe to retry: replaying the same batch changes nothing, a malformed event is rejected individually with a per-event error rather than failing the batch, near-simultaneous detections of one person on two cameras collapse into one event, and an entry following a prior exit is automatically reclassified as a re-entry rather than a new visitor.

---

## Reliability, observability & performance

Every request passes through middleware that assigns a trace ID, records latency, returns the trace ID in an `X-Trace-ID` header, emits a structured log line and writes a durable audit record. Unhandled exceptions return a structured error rather than a stack trace.

`GET /health` reports service status and uptime, database and Redis connectivity with Redis round-trip latency, per-store status (`ok` / `stale` / `offline`) with lag in minutes and a `STALE_FEED` warning past ten minutes, per-camera status with frame rate and event rate, the ingestion rate over the last five minutes, and rolling mean processing latency.

| Characteristic | Behaviour |
|---|---|
| Detection to event | Seconds — dwell streamed at 30-second intervals |
| Ingestion | Batched up to 500 events, idempotent, partial-success |
| Hot reads | Redis-cached with 2-3 second TTLs, invalidated on ingest |
| Cache failure | Transparent fallback to an async in-process cache |
| Dashboard refresh | 2-15 seconds by panel volatility |
| Multi-store | Concurrent stores supported; events partition by `store_id` |
| Response size | Gzip compression above 1 KB |

---

## Privacy by design

Parallax does not perform facial recognition and stores no biometric data. Identity continuity is achieved through:

- Bounding-box height signatures rather than facial embeddings
- Temporal correlation within bounded windows
- Movement pattern and camera hand-off logic
- Zone-level rather than individual-level reporting

This was a deliberate engineering trade, not a compliance afterthought. Face-based Re-ID performs poorly on blurred retail footage anyway, and the height-plus-time approach delivers the identity continuity the analytics actually need while remaining GDPR-friendly and safe to deploy in a live retail environment. Visitor identifiers are ephemeral, opaque and meaningless outside the trading day.

---

## Edge cases handled

Retail floors are noisy, and most of the engineering effort in a system like this goes into the cases that break naive implementations.

| Edge case | How it is handled |
|---|---|
| Groups entering together | Independent ByteTrack identities per person |
| Staff on the floor all day | HSV uniform classification plus behavioural duration reclassification, applied retroactively |
| A customer leaving and returning | Height-signature Re-ID within a 30-minute window, emitted as `REENTRY` so the funnel is not double-counted |
| Overlapping camera coverage | Cross-camera deduplication inside a 3-second window, entry camera authoritative |
| Partial occlusion behind fixtures | ByteTrack track continuity through low-confidence frames |
| Empty store periods | Zero-safe analytics — metrics return `0.0`, never null, never a 500 |
| Small samples | Confidence explicitly downgraded to LOW below ten sessions |
| Queue formation and abandonment | Queue state tracked continuously; abandonment derived from billing-zone exit without a correlated transaction |
| Missing or misnamed video files | Camera-type filename resolution with logged fallback |
| Offline or replayed footage | Frame-offset timestamps anchored to store opening time, not server time |
| Redis unavailable | Automatic in-memory cache fallback |
| LLM provider unavailable | Deterministic rules engine returning the same response shape |
| Duplicate ingestion | Idempotent by `event_id` |
| Stale camera feed | `STALE_FEED` warning surfaced per camera and per store in `/health` and on the dashboard |

---

## Engineering capability demonstrated

This section is for the reader assessing not only the product but the engineering behind it. Every capability below is claimed against something concrete in this repository.

### Applied computer vision

Model selection made against constraints rather than benchmarks: YOLOv8n over YOLOv8m and RT-DETR because the deployment target is CPU-bound containerised edge hardware, with the confidence threshold raised to 0.35 to suppress reflections off glossy product displays while protecting recall. ByteTrack over SORT for occlusion survival. Re-identification implemented from first principles — a weighted height-and-time similarity score with separate windows for cross-camera hand-off, closed-session matching and re-entry — after rejecting appearance-embedding Re-ID as unworkable on blurred retail footage. Classical CV applied where it is the right tool: HSV torso segmentation for uniform detection, point-in-polygon tests for zone attribution, tripwire crossing with debounce for direction.

### Real-time distributed systems

An event-driven design that keeps inference decoupled from business logic, batched idempotent ingestion, cache-aside reads with TTLs matched to panel volatility, invalidation on write, and graceful degradation at every external boundary — Redis, the LLM provider, the camera feeds themselves. There is no single point at which an outage produces an error page rather than a reduced experience.

### Backend engineering

Async FastAPI throughout, async SQLAlchemy over SQLite in WAL mode with deliberate indexing for the specific aggregation patterns the analytics layer runs, Pydantic models enforcing the contract at both edges, middleware providing tracing, structured logging, latency capture and audit persistence, a global exception handler, gzip compression, and configuration driven entirely by environment variables. Roughly 5,800 lines of Python in the service layer, organised as ten routers with shared utilities rather than one monolith.

### Data engineering & modelling

An immutable event log as the single source of truth, with sessions, funnels, heatmaps, anomalies and leakage derived at query time — which means metric definitions can be corrected and history recomputed without migration. Sessions rather than raw events as the unit of the funnel, so re-entries cannot inflate conversion. POS correlation within bounded time windows to separate purchase from abandonment.

### Applied AI & explainability

A reusable evidence service that gives every AI surface the same contract — supporting metrics, numbered reasoning chain, data provenance, five-factor weighted confidence and quantified business impact. A hosted LLM used where language is genuinely needed, with a deterministic rules engine behind it so the product never depends on an external provider being reachable. Sample-size gating so the interface tells the truth about how much it knows.

### Product thinking

The hardest part of this domain is not detection — it is deciding what a store manager should do in the next thirty minutes. Every recommendation carries a priority, an expected lift, a recoverable amount and an execution state, and the impact tracker measures what the executed recommendations actually recovered. Leakage is expressed in currency, not in percentages. The presenter console exists so the system can be demonstrated under stress conditions that a quiet trading hour would never produce.

### Frontend engineering

A Next.js 14 App Router dashboard with an SVG digital twin rendering live positional data, animated journey replay, click-through zone intelligence, Recharts visualisations, evidence drawers on every AI surface, a conversational copilot, live and historical modes, and polling hooks tuned per panel — around 3,600 lines in the primary dashboard view, backed by server-side proxy routes so the browser never talks to the backend directly.

### Delivery & engineering discipline

Full Docker Compose deployment — API, Redis and dashboard with health-gated startup ordering — 59 automated tests across seven suites covering pipeline algorithms, ingestion semantics, metrics, anomalies, AI endpoints, the simulator and edge cases, and roughly 1,200 lines of technical documentation across ten guides covering architecture, trade-offs, API reference, pipeline internals, frontend structure, setup and troubleshooting. The trade-off document is the one worth reading: it records the options evaluated, the choice made, the reasoning, and the places where the initially suggested approach was rejected and why.

| Domain | Evidence in this repository |
|---|---|
| Computer vision | `pipeline/detect.py`, `tracker.py`, `staff_classifier.py`, `direction_detector.py`, `dedup.py` |
| Backend & APIs | `app/main.py`, `ingestion.py`, `metrics.py`, `funnel.py`, `heatmap.py`, `anomalies.py`, `health.py` |
| Applied AI | `app/ai_router.py`, `app/utils/evidence_builder.py`, `app/utils/llm.py` |
| Infrastructure | `docker-compose.yml`, `app/Dockerfile`, `frontend/Dockerfile`, `app/utils/cache.py` |
| Frontend | `frontend/app/dashboard/page.jsx`, `frontend/hooks/`, `frontend/app/api/` |
| Quality | `tests/` — 59 tests across 7 suites |
| Documentation | `docs/` — architecture, choices, design, API reference, pipeline, frontend, setup, troubleshooting |

---

## Quick start

### Option A — full stack via Docker (recommended)

Brings up the API, Redis cache and dashboard together, with the frontend gated on an API health check.

```bash
# From the project root
cp .env.example .env
docker compose up --build
```

- Dashboard: [http://localhost:3000](http://localhost:3000)
- API documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health endpoint: [http://localhost:8000/health](http://localhost:8000/health)

On first start the API creates its schema, seeds a historical and a current trading day for both reference stores, and starts the live shopper simulator — so the dashboard has data immediately.

### Option B — local development

**1. Backend**

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r app/requirements.txt
cp .env.example .env

python app/main.py
```

**2. Vision pipeline** *(optional — requires video clips under `resources/clips/`)*

```bash
# Detect, track and emit events as JSONL
python pipeline/detect.py --store store_1 --output resources/events_seed.jsonl

# Load the event stream into the database
python pipeline/ingest_jsonl.py resources/events_seed.jsonl
```

**3. Dashboard**

```bash
cd frontend
npm install
npm run dev
```

### Configuration

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | Async database URL — SQLite by default; PostgreSQL by changing this value alone | `sqlite+aiosqlite:///…/store_intelligence.db` |
| `REDIS_URL` | Cache endpoint; falls back to the in-process cache if unreachable | `redis://localhost:6379` |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:3000` |
| `LOG_LEVEL` | `DEBUG` / `INFO` / `WARNING` / `ERROR` | `INFO` |
| `BACKEND_URL` | Backend base URL used by the dashboard proxy routes | — |
| `GROQ_API_KEY` | Optional — enables generative insights; the deterministic engine is used when absent | *(empty)* |
| `GROQ_MODEL` | Model identifier for generative insights | `llama3-70b-8192` |

### Working without source footage

Original CCTV clips are excluded from version control because retail footage is both large and sensitive. To keep the system fully reproducible, a live simulator generates synthetic shopper journeys through the same ingestion path as real detections — entry, browsing, dwell, queueing, purchase and exit — so every analytics surface can be exercised end to end without access to the original video. The presenter console can force queue spikes, conversion drops and dead zones on demand.

---

## Repository layout

```
.
├── pipeline/                  # Computer vision edge pipeline
│   ├── detect.py              # Main loop — YOLOv8n + ByteTrack + zone/queue logic
│   ├── tracker.py             # Session state, height-signature Re-ID, dwell timing
│   ├── staff_classifier.py    # HSV torso uniform classification with per-track caching
│   ├── direction_detector.py  # Tripwire crossing with debounce and single-fire latch
│   ├── dedup.py               # Cross-camera duplicate suppression
│   ├── pos_correlator.py      # Transaction-to-session attribution windows
│   ├── emit.py                # Schema validation and JSONL emission
│   ├── ingest_jsonl.py        # Batch loader into the API
│   ├── generate_layout.py     # Store, camera and zone topology generator
│   ├── seed_events.py         # Synthetic journey generator
│   └── run.sh                 # End-to-end pipeline runner
├── app/                       # FastAPI backend
│   ├── main.py                # Gateway, middleware, lifespan, router registration
│   ├── database.py            # Async engine, WAL pragmas, schema and indexes
│   ├── models.py              # Pydantic contracts and response schemas
│   ├── ingestion.py           # Idempotent batch ingestion, dedup, staff reclassification
│   ├── metrics.py             # Footfall, conversion, dwell, GMV, basket value
│   ├── funnel.py              # Session-level conversion funnel
│   ├── heatmap.py             # Zone visit density, dwell and revenue influence
│   ├── anomalies.py           # Queue spike, conversion drop and dead zone detection
│   ├── ai_router.py           # Intelligence endpoints — leakage, forecasts, copilot, explain
│   ├── ai_models.py           # Typed schemas for every AI response
│   ├── simulator.py           # Live shopper simulator and presenter controls
│   ├── health.py              # Service, store and camera observability
│   ├── events_router.py       # Raw event stream for the live feed
│   ├── config_router.py       # Store topology endpoint
│   ├── startup_seed.py        # First-run data seeding
│   ├── config.py              # Environment-driven settings and store registry
│   └── utils/
│       ├── evidence_builder.py # Evidence packages, reasoning chains, confidence model
│       ├── llm.py              # LLM client with deterministic fallback engine
│       ├── cache.py            # Redis with transparent in-memory fallback
│       ├── audit.py            # Durable audit logging
│       └── logger.py           # Structured logging
├── frontend/                  # Next.js 14 dashboard
│   ├── app/dashboard/         # Digital twin, KPI rail, diagnostics, copilot
│   ├── app/api/               # Server-side proxy routes to the backend
│   ├── hooks/                 # Polling hooks for metrics, events and config
│   └── public/                # Static assets
├── docs/                      # Technical documentation
│   ├── ARCHITECTURE.md        # Components, schema, caching design
│   ├── DESIGN.md              # System design specification
│   ├── CHOICES.md             # Options evaluated, decisions made, reasoning
│   ├── API_REFERENCE.md       # Endpoint schemas and examples
│   ├── PIPELINE_UNDERSTANDING.md
│   ├── FRONTEND_GUIDE.md
│   ├── SIMULATOR_SPEC.md
│   ├── SETUP_GUIDE.md
│   └── TROUBLESHOOTING.md
├── tests/                     # 59 tests across 7 suites
├── resources/                 # Store layout, POS ledger, sample event streams
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Testing & quality

```bash
# Full suite
pytest tests/ -v --tb=short

# With coverage summary
pytest tests/ --cov=app --cov-report=term-missing
```

| Suite | Tests | Focus |
|---|---:|---|
| `test_pipeline.py` | 17 | Tracking, Re-ID matching, direction debounce, staff classification, deduplication, emission validation |
| `test_edge_cases.py` | 10 | Empty stores, small samples, re-entry, occlusion, malformed input |
| `test_ingestion.py` | 9 | Idempotency, partial success, duplicate suppression, abandonment derivation |
| `test_ai_endpoints.py` | 8 | Evidence structure, confidence scoring, fallback behaviour |
| `test_metrics.py` | 6 | Footfall, conversion, dwell and GMV computation |
| `test_anomalies.py` | 6 | Queue spike, conversion drop and dead zone thresholds |
| `test_simulator.py` | 3 | Journey generation and presenter overrides |

---

## Roadmap

| Horizon | Planned |
|---|---|
| **Vision** | DeepSORT / StrongSORT tracking, OSNet-based Re-ID where footage quality permits, shelf-interaction detection |
| **Data** | Kafka event streaming, PostgreSQL analytics store, event partitioning for horizontal scale |
| **Real time** | WebSocket push replacing dashboard polling |
| **Analytics** | Time-series forecasting models, product-level conversion attribution, staff performance analytics |
| **Intelligence** | Deeper LLM-based operations assistant with action execution and closed-loop impact measurement |

---

## Vision

**Turn every physical store from a data blind spot into a measurable, optimisable business environment.**

Retailers have spent two decades instrumenting their websites and almost nothing instrumenting their floors — while the majority of the world's retail revenue still happens in a building, in front of a shelf, in a queue. Parallax exists to close that asymmetry: to give a store manager the same clarity about the last thirty minutes that an e-commerce team takes for granted, and to make every one of those insights explainable, auditable and actionable before the shift ends.

---

## License

Released under the MIT License. See [LICENSE](LICENSE).
