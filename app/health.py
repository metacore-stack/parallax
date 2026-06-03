"""
GET /health — Service health check with STALE_FEED warning.
Returns per-store status: ok | stale | offline
STALE_FEED warning fires when last event > 10 minutes ago.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from database import get_db
from models import HealthResponse, StoreHealthItem, CameraHealthItem
from config import settings
from datetime import datetime, timezone, timedelta
import time
from pathlib import Path
import json

router = APIRouter()

START_TIME = time.time()

# Global latency log
recent_latencies = []

def record_latency(ms: float):
    recent_latencies.append(ms)
    if len(recent_latencies) > 100:
        recent_latencies.pop(0)

def _find_config_path() -> Path:
    search_start = Path(__file__).resolve().parent
    for candidate in [search_start, *search_start.parents]:
        p = candidate / "resources" / "store_layout.json"
        if p.exists():
            return p
    for fallback in [search_start / "resources", Path("/app/resources"), Path("/app/data")]:
        p = fallback / "store_layout.json"
        if p.exists():
            return p
    return search_start.parent / "resources" / "store_layout.json"


CONFIG_PATH = _find_config_path()
_KNOWN_STORES_cache: list | None = None


def _get_known_stores() -> list:
    global _KNOWN_STORES_cache

    if _KNOWN_STORES_cache is None:
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            _KNOWN_STORES_cache = [s["store_id"] for s in cfg.get("stores", [])]
        except Exception:
            _KNOWN_STORES_cache = ["STORE_BLR_002"]

    return _KNOWN_STORES_cache


@router.get("/health", response_model=HealthResponse)
async def get_health(db: AsyncSession = Depends(get_db)):
    uptime = time.time() - START_TIME
    db_ok = True
    stores_health = []
    now = datetime.now(timezone.utc)

    # 1. Database and store status
    try:
        result = await db.execute(
            text("SELECT store_id, MAX(timestamp) FROM events GROUP BY store_id")
        )
        store_rows = {r[0]: r[1] for r in result.fetchall()}
    except Exception:
        db_ok = False
        store_rows = {}

    for store_id in _get_known_stores():
        last_ts_str = store_rows.get(store_id)
        if not last_ts_str:
            stores_health.append(StoreHealthItem(
                store_id=store_id,
                status="offline",
                last_event_timestamp=None,
                lag_minutes=None,
                warning="NO_DATA"
            ))
            continue

        try:
            last_ts = datetime.fromisoformat(last_ts_str.replace("Z", "+00:00"))
            if last_ts.tzinfo is None:
                last_ts = last_ts.replace(tzinfo=timezone.utc)
            lag_minutes = (now - last_ts).total_seconds() / 60.0
        except Exception:
            lag_minutes = None

        if lag_minutes is not None and lag_minutes > 10:
            status = "stale"
            warning = "STALE_FEED"
        else:
            status = "ok"
            warning = None

        stores_health.append(StoreHealthItem(
            store_id=store_id,
            status=status,
            last_event_timestamp=last_ts_str,
            lag_minutes=round(lag_minutes, 2) if lag_minutes is not None else None,
            warning=warning
        ))

    # 2. Camera health list
    cameras_health = []
    known_cameras = ["CAM_ENTRY_01", "CAM_FLOOR_01", "CAM_BILLING_01"]
    camera_last_seen = {}
    
    if db_ok:
        try:
            cam_result = await db.execute(
                text("SELECT camera_id, MAX(timestamp) FROM events GROUP BY camera_id")
            )
            camera_last_seen = {r[0]: r[1] for r in cam_result.fetchall()}
        except Exception:
            pass

    for cam_id in known_cameras:
        cam_ts_str = camera_last_seen.get(cam_id)
        if not cam_ts_str:
            cameras_health.append(CameraHealthItem(
                camera_id=cam_id,
                status="offline",
                last_event_timestamp=None,
                lag_minutes=None
            ))
            continue
            
        try:
            cam_ts = datetime.fromisoformat(cam_ts_str.replace("Z", "+00:00"))
            if cam_ts.tzinfo is None:
                cam_ts = cam_ts.replace(tzinfo=timezone.utc)
            cam_lag = (now - cam_ts).total_seconds() / 60.0
        except Exception:
            cam_lag = None
            
        cam_status = "ok"
        if cam_lag is not None and cam_lag > 10:
            cam_status = "stale"
            
        cameras_health.append(CameraHealthItem(
            camera_id=cam_id,
            status=cam_status,
            last_event_timestamp=cam_ts_str,
            lag_minutes=round(cam_lag, 2) if cam_lag is not None else None
        ))

    # 3. Event ingestion rate in last 5 minutes (events per minute)
    ingestion_rate = 0.0
    if db_ok:
        try:
            five_mins_ago = (now - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
            cnt_result = await db.execute(
                text("SELECT COUNT(*) FROM events WHERE timestamp >= :cutoff"),
                {"cutoff": five_mins_ago}
            )
            count_recent = cnt_result.scalar() or 0
            ingestion_rate = count_recent / 5.0
        except Exception:
            pass

    # 4. Processing latency from global registry
    avg_latency = 0.0
    if recent_latencies:
        avg_latency = sum(recent_latencies) / len(recent_latencies)

    # 5. Overall status
    any_stale_cam = any(c.status == "stale" for c in cameras_health)
    overall = "ok" if db_ok and not any_stale_cam and all(s.status == "ok" for s in stores_health) else "degraded"

    return HealthResponse(
        service="store-intelligence-api",
        status=overall,
        uptime_seconds=round(uptime, 2),
        stores=stores_health,
        db_ok=db_ok,
        version=settings.app_version,
        processing_latency_ms=round(avg_latency, 2),
        event_ingestion_rate_epm=round(ingestion_rate, 2),
        cameras=cameras_health
    )
