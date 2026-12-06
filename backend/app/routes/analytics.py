"""Analytics summary, CSV export, and evaluation endpoints."""

import csv
import io
from typing import Any, List, Optional

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.database import get_db
from app.services.evaluation_service import run_evaluation


router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/analytics/summary")
async def analytics_summary(
    start_date: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
):
    settings = get_settings()
    where_clauses: List[str] = []
    params: List[Any] = []
    if start_date:
        where_clauses.append("date(created_at) >= date(?)")
        params.append(start_date)
    if end_date:
        where_clauses.append("date(created_at) <= date(?)")
        params.append(end_date)
    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    with get_db() as conn:
        kpi_row = conn.execute(
            f"""
            SELECT
                COUNT(*) AS total_addresses,
                SUM(CASE WHEN lat IS NOT NULL AND lng IS NOT NULL THEN 1 ELSE 0 END) AS geocoded_count,
                SUM(CASE WHEN confidence_score < ? THEN 1 ELSE 0 END) AS low_confidence_count,
                SUM(CASE WHEN verification_status = 'Pending' AND confidence_score < ? THEN 1 ELSE 0 END) AS needing_confirmation,
                AVG(confidence_score) AS avg_confidence
            FROM addresses
            {where_sql}
            """,
            [settings.low_confidence_threshold, settings.low_confidence_threshold, *params],
        ).fetchone()

        conf_dist = conn.execute(
            f"""
            SELECT confidence_label AS label, COUNT(*) AS count
            FROM addresses
            {where_sql}
            GROUP BY confidence_label
            """,
            params,
        ).fetchall()

        verif_dist = conn.execute(
            f"""
            SELECT verification_status AS status, COUNT(*) AS count
            FROM addresses
            {where_sql}
            GROUP BY verification_status
            """,
            params,
        ).fetchall()

        daily_vol = conn.execute(
            f"""
            SELECT date(created_at) AS day, COUNT(*) AS count, ROUND(AVG(confidence_score), 1) AS avg_score
            FROM addresses
            {where_sql}
            GROUP BY date(created_at)
            ORDER BY day ASC
            """,
            params,
        ).fetchall()

        lm_where = (
            f"WHERE l.address_id IN (SELECT id FROM addresses {where_sql})"
            if where_sql
            else ""
        )
        lm_types = conn.execute(
            f"""
            SELECT
                l.landmark_type AS type,
                COUNT(*) AS total,
                SUM(CASE WHEN l.osm_matched = 1 THEN 1 ELSE 0 END) AS matched
            FROM landmarks l
            {lm_where}
            GROUP BY l.landmark_type
            ORDER BY total DESC
            """,
            params,
        ).fetchall()

    total = int(kpi_row["total_addresses"] or 0) if kpi_row else 0
    geocoded = int(kpi_row["geocoded_count"] or 0) if kpi_row else 0
    low_conf = int(kpi_row["low_confidence_count"] or 0) if kpi_row else 0
    needing_conf = int(kpi_row["needing_confirmation"] or 0) if kpi_row else 0
    avg_conf = round(float(kpi_row["avg_confidence"]), 1) if (kpi_row and kpi_row["avg_confidence"] is not None) else 0.0

    lm_type_rows = [dict(r) for r in lm_types]
    total_lms = sum(r["total"] for r in lm_type_rows)
    matched_lms = sum(r["matched"] for r in lm_type_rows)

    return {
        "kpis": {
            "total_addresses": total,
            "successfully_geocoded": geocoded,
            "low_confidence_count": low_conf,
            "needing_customer_confirmation": needing_conf,
            "geocoding_success_rate_pct": round((geocoded / total) * 100.0, 1) if total else 0.0,
            "avg_confidence_score": avg_conf,
            "landmark_match_rate_pct": round((matched_lms / total_lms) * 100.0, 1) if total_lms else None,
        },
        "confidence_distribution": [dict(r) for r in conf_dist],
        "verification_outcomes": [dict(r) for r in verif_dist],
        "daily_volume": [dict(r) for r in daily_vol],
        "landmark_type_frequency": lm_type_rows,
    }


@router.get("/analytics/export")
async def export_addresses_csv(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
):
    where_clauses: List[str] = []
    params: List[Any] = []
    if start_date:
        where_clauses.append("date(a.created_at) >= date(?)")
        params.append(start_date)
    if end_date:
        where_clauses.append("date(a.created_at) <= date(?)")
        params.append(end_date)
    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    with get_db() as conn:
        rows = conn.execute(
            f"""
            SELECT a.id, a.created_at, a.original_address, a.cleaned_address, p.city, p.district, p.pin,
                   a.lat, a.lng, a.confidence_score, a.confidence_label, a.provider, a.verification_status
            FROM addresses a
            LEFT JOIN parsed_address_components p ON p.address_id = a.id
            {where_sql}
            ORDER BY a.created_at DESC
            """,
            params,
        ).fetchall()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "id", "created_at", "original_address", "cleaned_address", "city", "district", "pin",
        "lat", "lng", "confidence_score", "confidence_label", "provider", "verification_status",
    ])
    for r in rows:
        writer.writerow([
            r["id"], r["created_at"], r["original_address"], r["cleaned_address"],
            r["city"], r["district"], r["pin"], r["lat"], r["lng"],
            r["confidence_score"], r["confidence_label"], r["provider"], r["verification_status"],
        ])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=landmark_locate_addresses.csv"},
    )


@router.get("/evaluation/run")
async def run_evaluation_endpoint(
    run_geocoding: bool = Query(default=False, description="Run live Nominatim+Overpass evaluation (slower due to 1 req/s rate limit)"),
    limit: Optional[int] = Query(default=None, ge=1, le=50),
):
    return await run_evaluation(run_geocoding=run_geocoding, limit=limit)
