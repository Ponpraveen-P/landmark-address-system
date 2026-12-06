"""CLI Evaluation script for LandmarkLocate against dataset/test_addresses.csv.

Usage:
  python dataset/evaluate.py             # Offline NLP/parser evaluation (fast)
  python dataset/evaluate.py --live      # Includes live Nominatim + Overpass evaluation
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.database import init_db  # noqa: E402
from app.services.evaluation_service import run_evaluation  # noqa: E402


async def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate LandmarkLocate parser and geocoding.")
    parser.add_argument("--live", action="store_true", help="Run live Nominatim and Overpass API calls")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of test addresses")
    parser.add_argument("--json-out", type=str, default=None, help="Optional path to write JSON report")
    args = parser.parse_args()

    init_db()
    report = await run_evaluation(run_geocoding=args.live, limit=args.limit)

    print("=== LandmarkLocate Evaluation Summary ===")
    print(f"Dataset size: {report['dataset_size']}")
    print(f"Live geocoding evaluated: {report['geocoding_evaluated']}")
    ce = report["component_extraction"]
    print(
        f"Component Extraction (Micro): P={ce['micro_precision']:.3f}  "
        f"R={ce['micro_recall']:.3f}  F1={ce['micro_f1']:.3f}"
    )
    for field, stats in ce["per_field"].items():
        print(f"  - {field:10s}: P={stats['precision']:.3f} R={stats['recall']:.3f} F1={stats['f1']:.3f}")
    print(f"Landmark Extraction Accuracy: {report['landmark_extraction_accuracy']}")
    if args.live:
        print(f"Geocoding Success Rate: {report['geocoding_success_rate']}")
        print(f"Mean Distance Error (m): {report['mean_distance_error_m']}")
        print(f"Median Distance Error (m): {report['median_distance_error_m']}")
        print(f"Needing Manual Verification (%): {report['manual_verification_pct']}%")
        print(f"Delivery Failure Reduction Estimate: {json.dumps(report['delivery_failure_reduction_estimate'])}")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Wrote JSON report to {args.json_out}")


if __name__ == "__main__":
    asyncio.run(main())
