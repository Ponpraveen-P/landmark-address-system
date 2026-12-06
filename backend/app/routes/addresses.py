"""CRUD and verification endpoints for stored addresses."""

import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Query

from app.database import get_db
from app.models.schemas import AnalyzeRequest, VerifyRequest
from app.services.pipeline_service import run_full_pipeline
from app.utils.errors import AppError


router = APIRouter(prefix="/api", tags=["addresses"])


def _fetch_address_detail(address_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        addr = conn.execute("SELECT * FROM addresses WHERE id = ?", (address_id,)).fetchone()
        if not addr:
            raise AppError(
                message=f"Address with id {address_id} not found.",
                code="NOT_FOUND",
                status_code=404,
            )

        comp = conn.execute(
            "SELECT * FROM parsed_address_components WHERE address_id = ?", (address_id,)
        ).fetchone()
        lms = conn.execute(
            "SELECT * FROM landmarks WHERE address_id = ? ORDER BY id ASC", (address_id,)
        ).fetchall()
        cands = conn.execute(
            "SELECT * FROM geocoding_results WHERE address_id = ? ORDER BY rank_order ASC",
            (address_id,),
        ).fetchall()
        verifs = conn.execute(
            "SELECT * FROM verification_records WHERE address_id = ? ORDER BY id DESC",
            (address_id,),
        ).fetchall()

    addr_dict = dict(addr)
    addr_dict["confidence_breakdown"] = (
        json.loads(addr_dict["confidence_breakdown_json"])
        if addr_dict.get("confidence_breakdown_json")
        else None
    )
    addr_dict["warnings"] = (
        json.loads(addr_dict["warnings_json"]) if addr_dict.get("warnings_json") else []
    )

    comp_dict = dict(comp) if comp else None
    if comp_dict:
        comp_dict["landmarks"] = (
            json.loads(comp_dict["landmarks_json"]) if comp_dict.get("landmarks_json") else []
        )

    lm_list = []
    for lm in lms:
        d = dict(lm)
        d["osm_matched"] = bool(d["osm_matched"])
        d["osm_tags"] = json.loads(d["osm_tags_json"]) if d.get("osm_tags_json") else {}
        lm_list.append(d)

    cand_list = []
    for c in cands:
        d = dict(c)
        d["is_selected"] = bool(d["is_selected"])
        d["boundingbox"] = json.loads(d["boundingbox_json"]) if d.get("boundingbox_json") else None
        cand_list.append(d)

    verif_list = []
    for v in verifs:
        d = dict(v)
        d["verified_components"] = (
            json.loads(d["verified_components_json"]) if d.get("verified_components_json") else None
        )
        d["followup_answers"] = (
            json.loads(d["followup_answers_json"]) if d.get("followup_answers_json") else None
        )
        verif_list.append(d)

    return {
        "address": addr_dict,
        "parsed_components": comp_dict,
        "landmarks": lm_list,
        "candidates": cand_list,
        "verification_records": verif_list,
    }


@router.get("/addresses")
async def list_addresses(
    search: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    confidence_label: Optional[str] = Query(default=None),
    sort_by: str = Query(default="created_at"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    allowed_sort = {
        "created_at": "a.created_at",
        "confidence_score": "a.confidence_score",
        "verification_status": "a.verification_status",
        "id": "a.id",
    }
    sort_col = allowed_sort.get(sort_by, "a.created_at")
    direction = "ASC" if sort_dir.lower() == "asc" else "DESC"

    where_clauses: List[str] = []
    params: List[Any] = []

    if search:
        like = f"%{search.strip()}%"
        where_clauses.append(
            "(a.original_address LIKE ? OR a.cleaned_address LIKE ? OR p.city LIKE ? OR p.pin LIKE ?)"
        )
        params.extend([like, like, like, like])
    if status and status != "All":
        where_clauses.append("a.verification_status = ?")
        params.append(status)
    if confidence_label and confidence_label != "All":
        where_clauses.append("a.confidence_label = ?")
        params.append(confidence_label)

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    offset = (page - 1) * page_size

    with get_db() as conn:
        count_row = conn.execute(
            f"""
            SELECT COUNT(*) AS total
            FROM addresses a
            LEFT JOIN parsed_address_components p ON p.address_id = a.id
            {where_sql}
            """,
            params,
        ).fetchone()
        total = int(count_row["total"]) if count_row else 0

        rows = conn.execute(
            f"""
            SELECT
                a.id, a.customer_name, a.customer_phone, a.original_address, a.cleaned_address,
                a.parsed_address, a.lat, a.lng, a.confidence_score, a.confidence_label,
                a.provider, a.verification_status, a.uncertainty_radius_m, a.created_at,
                p.city, p.district, p.pin, p.area,
                (SELECT COUNT(*) FROM landmarks l WHERE l.address_id = a.id) AS landmark_count,
                (SELECT COUNT(*) FROM landmarks l WHERE l.address_id = a.id AND l.osm_matched = 1) AS matched_landmark_count
            FROM addresses a
            LEFT JOIN parsed_address_components p ON p.address_id = a.id
            {where_sql}
            ORDER BY {sort_col} {direction}, a.id DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [dict(r) for r in rows],
    }


@router.get("/addresses/{address_id}")
async def get_address_detail(address_id: int):
    return _fetch_address_detail(address_id)


@router.delete("/addresses/{address_id}")
async def delete_address(address_id: int):
    with get_db() as conn:
        cur = conn.execute("DELETE FROM addresses WHERE id = ?", (address_id,))
        if cur.rowcount == 0:
            raise AppError(
                message=f"Address with id {address_id} not found.",
                code="NOT_FOUND",
                status_code=404,
            )
    return {"deleted": True, "address_id": address_id}


@router.post("/addresses/{address_id}/reanalyze")
async def reanalyze_address(address_id: int):
    detail = _fetch_address_detail(address_id)
    addr = detail["address"]
    req = AnalyzeRequest(
        address=addr["original_address"],
        customer_name=addr.get("customer_name"),
        customer_phone=addr.get("customer_phone"),
        save_to_db=True,
        is_sample=bool(addr.get("is_sample")),
    )
    return await run_full_pipeline(req)


@router.post("/verify/{address_id}")
async def verify_address(address_id: int, payload: VerifyRequest):
    """
    Confirm, correct location on map, add missing details, or reject an address.
    Original address in `addresses` is NEVER overwritten; a separate record is written to `verification_records`.
    """
    detail = _fetch_address_detail(address_id)
    orig = detail["address"]

    status_map = {
        "confirm": "Confirmed",
        "correct_location": "Corrected",
        "add_details": "Corrected",
        "reject": "Rejected",
    }
    new_status = status_map[payload.action]

    verified_addr_text = (payload.verified_address or orig["cleaned_address"]).strip()
    verified_lat = payload.verified_lat if payload.verified_lat is not None else orig.get("lat")
    verified_lng = payload.verified_lng if payload.verified_lng is not None else orig.get("lng")

    if payload.action == "correct_location" and (verified_lat is None or verified_lng is None):
        raise AppError(
            message="Corrected latitude and longitude are required for 'correct_location'.",
            code="MISSING_COORDS",
            status_code=400,
        )

    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO verification_records (
                address_id, original_address, verified_address, verified_components_json,
                verified_lat, verified_lng, status, action_taken,
                selected_candidate_id, followup_answers_json, notes, verified_by
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                address_id,
                orig["original_address"],
                verified_addr_text,
                json.dumps(payload.verified_components) if payload.verified_components else None,
                verified_lat,
                verified_lng,
                new_status,
                payload.action,
                payload.selected_candidate_id,
                json.dumps(payload.followup_answers) if payload.followup_answers else None,
                payload.notes,
                payload.verified_by,
            ),
        )
        verif_id = int(cur.lastrowid)

        # Update status (and active verified coordinates/selected candidate if chosen) while preserving original_address
        conn.execute(
            """
            UPDATE addresses
            SET verification_status = ?,
                lat = COALESCE(?, lat),
                lng = COALESCE(?, lng),
                updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
            WHERE id = ?
            """,
            (new_status, verified_lat, verified_lng, address_id),
        )

        if payload.selected_candidate_id:
            conn.execute(
                "UPDATE geocoding_results SET is_selected = CASE WHEN id = ? THEN 1 ELSE 0 END WHERE address_id = ?",
                (payload.selected_candidate_id, address_id),
            )

    reanalyzed = None
    if payload.action == "add_details" and payload.verified_address:
        reanalyzed = await run_full_pipeline(
            AnalyzeRequest(
                address=payload.verified_address,
                customer_name=orig.get("customer_name"),
                customer_phone=orig.get("customer_phone"),
                save_to_db=False,
                include_route=False,
            )
        )

    return {
        "verification_id": verif_id,
        "address_id": address_id,
        "original_address": orig["original_address"],
        "verified_address": verified_addr_text,
        "verified_lat": verified_lat,
        "verified_lng": verified_lng,
        "status": new_status,
        "reanalyzed_preview": reanalyzed.model_dump() if reanalyzed else None,
    }
