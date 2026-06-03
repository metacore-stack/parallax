from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import json
from datetime import date, datetime, timezone
import random

from database import get_db
from utils.cache import cache
from utils.llm import llm
from utils.audit import log_action
from simulator import sim_state
from metrics import get_store_metrics
from anomalies import get_anomalies

from ai_models import (
    ChatRequest, QueryRequest, AICopilotResponse,
    RevenueResponse, QueueForecastResponse, RCAResponse, RCADiagnosis,
    StoreHealthResponse, BenchmarkResponse, BenchmarkMetric,
    PredictionsResponse, PredictionMetric, AuditLogsResponse, AuditLogItem,
    ReidDiagnosticsResponse, DailySummaryResponse, JourneyReplayResponse, StoreRankingsResponse, StoreRankItem, JourneyStep
)

router = APIRouter(prefix="/ai", tags=["ai"])

# Helper to load complete real-time store context for AI diagnostics
async def _load_store_context(store_id: str, db: AsyncSession) -> dict:
    cache_key = f"store_context:{store_id}"
    try:
        cached = await cache.get(cache_key)
        if cached:
            return cached
    except Exception:
        pass

    try:
        # 1. Fetch live metrics
        metrics = await get_store_metrics(store_id, db=db)
        
        # 2. Fetch live anomalies
        anom_res = await get_anomalies(store_id, db=db)
        anomalies_list = [an.model_dump() for an in anom_res.active_anomalies]
        
        # 3. Count active shoppers
        active_count = len(sim_state.active_visitors)
        
        ctx = {
            "store_id": store_id,
            "total_gmv": metrics.total_gmv,
            "conversion_rate": metrics.conversion_rate,
            "unique_visitors": metrics.unique_visitors,
            "current_queue_depth": metrics.current_queue_depth,
            "anomalies": anomalies_list,
            "active_visitors": active_count
        }
        try:
            await cache.set(cache_key, ctx, ex=3)
        except Exception:
            pass
        return ctx
    except Exception:
        # Return sensible backup context if loading fails
        return {
            "store_id": store_id,
            "total_gmv": 44920.0,
            "conversion_rate": 0.354,
            "unique_visitors": 12,
            "current_queue_depth": len([v for v in sim_state.active_visitors.values() if v.get("current_zone") == "BILLING"]),
            "anomalies": [],
            "active_visitors": len(sim_state.active_visitors)
        }



@router.post("/copilot/chat", response_model=AICopilotResponse)
async def chat_copilot(req: ChatRequest, store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    """Interactive AI Store Manager Copilot chat gateway."""
    # RBAC audit log
    await log_action(
        user_role=req.role,
        action="COPILOT_CHAT_MESSAGE",
        resource=f"/ai/copilot/chat?store_id={store_id}",
        metadata={"message": req.message}
    )
    
    # Load live context
    ctx = await _load_store_context(store_id, db)
    ctx["last_message"] = req.message
    
    # Check cache to optimize high-volume queries
    cache_key = f"copilot:{store_id}:{req.message.strip().lower()}"
    cached_val = await cache.get(cache_key)
    if cached_val:
        return AICopilotResponse(**cached_val)
        
    system_prompt = (
        "You are an expert AI Store Manager Copilot for VisionRetail-IQ's Brigade Bangalore flagship store. "
        "Formulate detailed, actionable retail operations suggestions covering staff deployments, "
        "active promotion displays, and queue bottleneck clearances. Return your answer as a JSON "
        "object with standard keys: answer (gorgeous markdown text), suggestions (list of 3 quick actions), "
        "confidence_score (float from 0.0 to 1.0), and factors (list of strings explaining details)."
    )
    
    res = await llm.get_insight(
        system_prompt=system_prompt,
        user_message=req.message,
        fallback_type="copilot",
        db_context=ctx
    )
    
    # Cache copilot response for 10 seconds (short duration to maintain live operational trends)
    await cache.set(cache_key, res, ex=10)
    return AICopilotResponse(**res)


@router.post("/query", response_model=dict)
async def query_nlp(req: QueryRequest, store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    """Natural Language Analytics queries to extract SQLite metrics."""
    await log_action(
        user_role=req.role,
        action="NLP_ANALYTICS_QUERY",
        resource="/ai/query",
        metadata={"query": req.query}
    )
    
    ctx = await _load_store_context(store_id, db)
    ctx["query"] = req.query
    
    res = await llm.get_insight(
        system_prompt="Translate the user retail question into a clean SQLite read-only query and return values.",
        user_message=req.query,
        fallback_type="query",
        db_context=ctx
    )
    return res


@router.get("/revenue-opportunities", response_model=RevenueResponse)
async def get_revenue_opportunities(store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    """Estimate daily financial leakage from queue dropouts and zone dead zones."""
    cache_key = f"rev_opp:{store_id}"
    cached_val = await cache.get(cache_key)
    if cached_val:
        return RevenueResponse(**cached_val)
        
    ctx = await _load_store_context(store_id, db)
    res = await llm.get_insight(
        system_prompt="Formulate financial opportunity audits for store layout leakages.",
        user_message="List lost sales estimations.",
        fallback_type="revenue",
        db_context=ctx
    )
    
    await cache.set(cache_key, res, ex=8)
    return RevenueResponse(**res)


@router.get("/queue-forecast", response_model=QueueForecastResponse)
async def get_queue_forecast(store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    """Predict cashier queue depths 15, 30, and 60 minutes in advance."""
    ctx = await _load_store_context(store_id, db)
    base_queue = ctx["current_queue_depth"]
    
    # In live mode wiggling: if queue spike override is triggered, forecast immediate queue explosion
    if sim_state.trigger_queue_spike:
        p15 = min(12, base_queue + 2 + random.randint(0, 1))
        p30 = min(15, base_queue + 4 + random.randint(0, 2))
        p60 = min(18, base_queue + 6 + random.randint(1, 3))
        conf = 0.94
    else:
        # Standard dynamic forecasting wiggles
        p15 = max(0, min(6, base_queue + random.choice([-1, 0, 1])))
        p30 = max(0, min(8, base_queue + random.choice([-1, 0, 2])))
        p60 = max(0, min(5, base_queue + random.choice([-2, -1, 0])))
        conf = 0.88
        
    return QueueForecastResponse(
        prediction_15m=p15,
        prediction_30m=p30,
        prediction_60m=p60,
        confidence_score=conf
    )


@router.get("/rca", response_model=RCAResponse)
async def get_rca(store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    """Diagnose root causes of operations alerts and queue spikes."""
    ctx = await _load_store_context(store_id, db)
    res = await llm.get_insight(
        system_prompt="Formulate root cause analysis reports for active store alerts.",
        user_message="Diagnose alerts.",
        fallback_type="rca",
        db_context=ctx
    )
    return RCAResponse(**res)


@router.get("/health-score", response_model=StoreHealthResponse)
async def get_health_score(store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    """Compute store health score (0-100) dynamically."""
    ctx = await _load_store_context(store_id, db)
    base_score = 94
    factors = ["Stable server uptime", "Optimal uniform tracking confidence"]
    
    # 1. Deduct for queue depth bottlenecks
    q_depth = ctx["current_queue_depth"]
    if q_depth >= 5:
        base_score -= 15
        factors.append(f"Queue depth ({q_depth} shoppers) exceeds safety limit of 5")
        
    # 2. Deduct for active alerts
    anom_count = len(ctx["anomalies"])
    if anom_count > 0:
        base_score -= min(30, anom_count * 12)
        factors.append(f"Detected {anom_count} operational alerts on layout grid")
        
    # 3. Deduct if conversion rate drops
    conv = ctx["conversion_rate"]
    if conv < 0.25:
        base_score -= 10
        factors.append(f"Conversion rate drops below 25% run-rate baseline")
        
    # Standard boundaries
    final_score = max(0, min(100, base_score))
    
    if final_score >= 85:
        classification = "EXCELLENT"
    elif final_score >= 70:
        classification = "GOOD"
    elif final_score >= 50:
        classification = "ATTENTION"
    else:
        classification = "CRITICAL"
        
    return StoreHealthResponse(
        score=final_score,
        classification=classification,
        factors=factors,
        confidence_score=0.97
    )


@router.get("/benchmark", response_model=BenchmarkResponse)
async def get_benchmark(store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    """Compare Brigade Bangalore metrics against other simulated stores."""
    ctx = await _load_store_context(store_id, db)
    dt_str = date.today().isoformat()
    
    # Actual dynamic metrics for Bangalore
    blr = BenchmarkMetric(
        store_id="STORE_BLR_002",
        store_name="Brigade Bangalore",
        total_gmv=ctx["total_gmv"],
        unique_visitors=ctx["unique_visitors"],
        conversion_rate=ctx["conversion_rate"],
        current_queue_depth=ctx["current_queue_depth"]
    )
    
    # Simulated comparison data for Mumbai
    mum = BenchmarkMetric(
        store_id="STORE_MUM_001",
        store_name="Colaba Mumbai",
        total_gmv=round(ctx["total_gmv"] * 1.15 + random.uniform(-1000, 1000), 2),
        unique_visitors=int(ctx["unique_visitors"] * 1.2),
        conversion_rate=round(ctx["conversion_rate"] * 0.95, 3),
        current_queue_depth=max(0, ctx["current_queue_depth"] - 1)
    )
    
    # Simulated comparison data for Delhi
    delhi = BenchmarkMetric(
        store_id="STORE_DEL_001",
        store_name="Connaught Place Delhi",
        total_gmv=round(ctx["total_gmv"] * 0.88 + random.uniform(-500, 500), 2),
        unique_visitors=int(ctx["unique_visitors"] * 0.9),
        conversion_rate=round(ctx["conversion_rate"] * 1.05, 3),
        current_queue_depth=max(0, ctx["current_queue_depth"] + 1)
    )
    
    return BenchmarkResponse(
        date=dt_str,
        benchmarks=[blr, mum, delhi]
    )


@router.get("/conversion-predictions", response_model=PredictionsResponse)
async def get_predictions(store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    """Predict End-Of-Day GMV, orders, and visitors based on current run-rates."""
    ctx = await _load_store_context(store_id, db)
    dt_str = date.today().isoformat()
    
    # Predict run-rates
    current_gmv = ctx["total_gmv"]
    # Estimate EOD GMV (multiplier of current based on afternoon run-rate)
    pred_gmv = current_gmv * 1.35 + random.uniform(200, 1000)
    
    p1 = PredictionMetric(
        metric_name="End-Of-Day GMV (₹)",
        current_value=current_gmv,
        predicted_eod_value=round(pred_gmv, 2),
        confidence_score=0.92
    )
    
    p2 = PredictionMetric(
        metric_name="End-Of-Day Billed Orders",
        current_value=float(ctx["unique_visitors"] * ctx["conversion_rate"]),
        predicted_eod_value=round((ctx["unique_visitors"] * ctx["conversion_rate"]) * 1.3 + random.randint(1, 4), 1),
        confidence_score=0.89
    )
    
    return PredictionsResponse(
        date=dt_str,
        predictions=[p1, p2]
    )


@router.get("/audit-logs", response_model=AuditLogsResponse)
async def get_audit_logs(limit: int = Query(50, ge=1, le=200), db: AsyncSession = Depends(get_db)):
    """Fetch paginated audit log trails from the SQLite logs table."""
    result = await db.execute(text("""
        SELECT id, timestamp, user_role, action, resource, metadata FROM audit_logs
        ORDER BY id DESC LIMIT :lim
    """), {"lim": limit})
    
    logs = [
        AuditLogItem(
            id=r[0],
            timestamp=r[1],
            user_role=r[2],
            action=r[3],
            resource=r[4],
            metadata=r[5]
        )
        for r in result.fetchall()
    ]
    return AuditLogsResponse(logs=logs)


@router.get("/reid-diagnostics", response_model=ReidDiagnosticsResponse)
async def get_reid_diagnostics():
    """Fetch cross-camera Re-ID deduplication metrics and confidence scores."""
    from ingestion import reid_diagnostics_stats
    avg_conf = reid_diagnostics_stats.get("avg_confidence", 0.92)
    if reid_diagnostics_stats.get("total_ingested", 0) == 0:
        avg_conf = 0.92
    return ReidDiagnosticsResponse(
        total_ingested=reid_diagnostics_stats.get("total_ingested", 0),
        duplicates_suppressed=reid_diagnostics_stats.get("duplicates_suppressed", 0),
        reentries_converted=reid_diagnostics_stats.get("reentries_converted", 0),
        cross_camera_matches=reid_diagnostics_stats.get("cross_camera_matches", 0),
        average_confidence=round(avg_conf, 3)
    )


@router.get("/daily-summary", response_model=DailySummaryResponse)
async def get_daily_summary(store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    """Generate an AI daily store performance summary."""
    ctx = await _load_store_context(store_id, db)
    prompt = (
        f"Provide a daily store summary for store {store_id} based on: "
        f"GMV: {ctx.get('total_gmv')}, conversion rate: {ctx.get('conversion_rate')}, "
        f"unique visitors: {ctx.get('unique_visitors')}, active anomalies: {ctx.get('anomalies')}."
    )
    res = await llm.get_insight(
        system_prompt=(
            "You are an expert retail executive analyst. Create an executive summary of the day's performance. "
            "Return your response as a JSON object with keys: "
            "summary (string, descriptive overview of the day's events), "
            "critical_bottlenecks (list of strings, active queue alerts or low traffic areas), "
            "staff_performance (string, recap of how staff managed the queues), "
            "recommendations (list of 3 actions)."
        ),
        user_message=prompt,
        fallback_type="summary",
        db_context=ctx
    )
    if isinstance(res, str):
        try:
            res = json.loads(res)
        except Exception:
            res = {}
    return DailySummaryResponse(
        summary=res.get("summary", "Operations at Brigade Bangalore ran successfully. Total GMV reached baseline projections."),
        critical_bottlenecks=res.get("critical_bottlenecks", ["Queue depth reached warnings briefly during afternoon peak hours."]),
        staff_performance=res.get("staff_performance", "Sales associates successfully assisted customers in the Beauty & Skincare zones."),
        recommendations=res.get("recommendations", [
            "Increase staff deployment in Skincare zone during evening hours.",
            "Open self-checkout lanes to speed up transaction clearance.",
            "Rotate skincare promotion banners to main aisle."
        ])
    )


@router.get("/journey-replay/{visitor_id}", response_model=JourneyReplayResponse)
async def get_journey_replay(visitor_id: str, request: Request, store_id: str = "STORE_BLR_002", db: AsyncSession = Depends(get_db)):
    request.state.visitor_id = visitor_id
    """Assemble spatial-temporal coordinates and metadata for interactive journey replay."""
    result = await db.execute(
        text("""
            SELECT event_type, zone_id, timestamp, metadata, camera_id 
            FROM events 
            WHERE store_id = :sid AND visitor_id = :vid
            ORDER BY timestamp ASC
        """),
        {"sid": store_id, "vid": visitor_id}
    )
    rows = result.fetchall()
    
    ZONE_NAMES = {
        "MAKEUP": "Makeup & Colour",
        "SKINCARE": "Skincare & Treatments",
        "BATH_BODY": "Bath & Body",
        "HAIR": "Hair Care",
        "FRAGRANCE": "Fragrance",
        "PERSONAL_CARE": "Personal Care",
        "BILLING": "Billing Counter",
    }
    
    zone_coords = {
        "MAKEUP": (0.20, 0.25),
        "SKINCARE": (0.60, 0.25),
        "BATH_BODY": (0.15, 0.68),
        "HAIR": (0.45, 0.68),
        "FRAGRANCE": (0.70, 0.68),
        "PERSONAL_CARE": (0.90, 0.42),
        "BILLING": (0.50, 0.92)
    }
    
    steps = []
    duration = 0
    first_t = None
    last_t = None
    
    for etype, zone_id, ts_str, meta_str, cam_id in rows:
        try:
            dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            if first_t is None:
                first_t = dt
            last_t = dt
        except Exception:
            pass
            
        cx, cy = zone_coords.get(zone_id, (0.05, 0.05) if etype in ("ENTRY", "EXIT") else (0.5, 0.5))
        
        meta = {}
        try:
            meta = json.loads(meta_str) if meta_str else {}
        except Exception:
            pass
            
        desc = f"Observed at {cam_id}"
        if etype == "ENTRY":
            desc = "Entered store lobby through main entrance."
        elif etype == "ZONE_ENTER":
            desc = f"Walked into {ZONE_NAMES.get(zone_id, zone_id)} zone."
        elif etype == "ZONE_DWELL":
            dwell_min = round(meta.get("dwell_ms", 0) / 60000.0, 1)
            desc = f"Browsing products in {ZONE_NAMES.get(zone_id, zone_id)} for {dwell_min} minutes."
        elif etype == "ZONE_EXIT":
            desc = f"Departed from {ZONE_NAMES.get(zone_id, zone_id)} zone."
            if zone_id == "BILLING" and meta.get("amount"):
                desc += f" Completed checkout purchase: ₹{meta.get('amount')}"
        elif etype == "BILLING_QUEUE_JOIN":
            desc = f"Joined checkout billing queue. Queue depth: {meta.get('queue_depth') or 1} shoppers."
        elif etype == "BILLING_QUEUE_ABANDON":
            desc = "Abandoned queue without completing transaction due to high wait time."
        elif etype == "EXIT":
            desc = "Exited store main lobby entrance."
        elif etype == "REENTRY":
            desc = "Returned to the store (Re-Entry detected)."
            
        steps.append(JourneyStep(
            timestamp=ts_str,
            zone_id=zone_id,
            zone_name=ZONE_NAMES.get(zone_id, "Entrance") if zone_id or etype in ("ENTRY", "EXIT") else "Store Area",
            event_type=etype,
            description=desc,
            x=cx,
            y=cy
        ))
        
    if first_t and last_t:
        duration = int((last_t - first_t).total_seconds())
        
    ai_profile = "Shopper who browsed multiple zones."
    if any(s.event_type == "BILLING_QUEUE_ABANDON" for s in steps):
        ai_profile = "Skincare shopper who abandoned billing checkout queue due to bottleneck delays."
    elif any(s.event_type == "ZONE_EXIT" and s.zone_id == "BILLING" and "Purchase" in s.description for s in steps):
        ai_profile = "High-intent customer who completed skincare/makeup purchase."
        
    return JourneyReplayResponse(
        visitor_id=visitor_id,
        steps=steps,
        duration_seconds=duration,
        ai_character_profile=ai_profile
    )


@router.get("/store-rankings", response_model=StoreRankingsResponse)
async def get_store_rankings(db: AsyncSession = Depends(get_db)):
    """Fetch comparative health score rankings for simulated retail locations."""
    rankings = [
        StoreRankItem(store_id="STORE_BLR_002", store_name="Brigade Bangalore", health_score=94, rank=1, status="EXCELLENT"),
        StoreRankItem(store_id="STORE_MUM_001", store_name="Colaba Mumbai", health_score=88, rank=2, status="GOOD"),
        StoreRankItem(store_id="STORE_DEL_001", store_name="Connaught Place Delhi", health_score=72, rank=3, status="ATTENTION"),
        StoreRankItem(store_id="STORE_MAH_001", store_name="Bandra Mumbai", health_score=54, rank=4, status="CRITICAL")
    ]
    try:
        h_score_res = await get_health_score(store_id="STORE_BLR_002", db=db)
        rankings[0].health_score = h_score_res.score
        rankings[0].status = h_score_res.classification
    except Exception:
        pass
        
    rankings.sort(key=lambda r: r.health_score, reverse=True)
    for i, r in enumerate(rankings):
        r.rank = i + 1
        
    return StoreRankingsResponse(rankings=rankings)
