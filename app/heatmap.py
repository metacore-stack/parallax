"""
Zone heatmap — normalised 0-100 visit frequency per zone.
Low confidence flag when < 20 sessions in zone.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from database import get_db
from models import HeatmapResponse, ZoneHeatmapItem
from datetime import date

router = APIRouter()

ZONE_NAMES = {
    "MAKEUP": "Makeup & Colour",
    "SKINCARE": "Skincare & Treatments",
    "BATH_BODY": "Bath & Body",
    "HAIR": "Hair Care",
    "FRAGRANCE": "Fragrance",
    "PERSONAL_CARE": "Personal Care",
    "BILLING": "Billing Counter",
}


@router.get("/stores/{store_id}/heatmap", response_model=HeatmapResponse)
async def get_heatmap(
    store_id: str,
    date_str: str = None,
    db: AsyncSession = Depends(get_db)
):
    target_date = date_str or date.today().isoformat()
    t_start = f"{target_date}T00:00:00"
    t_end = f"{target_date}T23:59:59.999Z"

    result = await db.execute(text("""
        SELECT
            zone_id,
            COUNT(DISTINCT visitor_id) AS visit_count,
            AVG(dwell_ms) / 60000.0 AS avg_dwell_min
        FROM events
        WHERE store_id=:sid AND zone_id IS NOT NULL AND is_staff=0
          AND event_type IN ('ZONE_ENTER', 'ZONE_DWELL')
          AND timestamp >= :t_start AND timestamp <= :t_end
        GROUP BY zone_id
        ORDER BY visit_count DESC
    """), {"sid": store_id, "t_start": t_start, "t_end": t_end})
    rows = result.fetchall()

    from models import DataConfidence

    if not rows:
        # Return all known zones with zero values
        zones = [
            ZoneHeatmapItem(
                zone_id=zid,
                zone_name=zname,
                visit_frequency=0.0,
                avg_dwell_minutes=0.0,
                data_confidence="low"
            )
            for zid, zname in ZONE_NAMES.items()
        ]
        confidence_data = DataConfidence(
            confidence_score=0.0,
            confidence_level="LOW",
            supporting_sample_size=0
        )
        return HeatmapResponse(store_id=store_id, zones=zones, data_confidence=confidence_data)

    max_visits = max(r[1] for r in rows) or 1
    total_visits = sum(r[1] for r in rows)

    if total_visits >= 20:
        conf_level = "HIGH"
        conf_score = 0.95
    elif total_visits >= 10:
        conf_level = "MEDIUM"
        conf_score = 0.80
    else:
        conf_level = "LOW"
        conf_score = 0.45

    confidence_data = DataConfidence(
        confidence_score=conf_score,
        confidence_level=conf_level,
        supporting_sample_size=total_visits
    )

    zones = []
    for zone_id, visit_count, avg_dwell in rows:
        normalised = round((visit_count / max_visits) * 100, 1)
        confidence = "high" if visit_count >= 20 else "low"
        zones.append(ZoneHeatmapItem(
            zone_id=zone_id,
            zone_name=ZONE_NAMES.get(zone_id, zone_id),
            visit_frequency=normalised,
            avg_dwell_minutes=round(avg_dwell or 0.0, 2),
            data_confidence=confidence
        ))

    return HeatmapResponse(store_id=store_id, zones=zones, data_confidence=confidence_data)
