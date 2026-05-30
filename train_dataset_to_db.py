from __future__ import annotations

import argparse
from pathlib import Path

from posture_app import create_app
from posture_app.services.reference_angles import (
    calculate_incorrect_profile_from_images,
    calculate_reference_from_images,
    store_image_measurements,
    upsert_reference_row,
)
from posture_app.services.department_posture_minutes import sync_department_posture_minutes_from_excel

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def _list_images(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted([p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train posture work-type profiles from dataset folders and store all measurements in SQLite."
    )
    parser.add_argument("--dataset", default="dataset", help="Dataset root path (default: dataset)")
    parser.add_argument("--department", default="General", help="Default department label for profiles")
    parser.add_argument("--risk-low", type=int, default=30)
    parser.add_argument("--risk-medium", type=int, default=65)
    parser.add_argument("--risk-high", type=int, default=92)
    parser.add_argument("--break-minutes", type=int, default=30)
    parser.add_argument(
        "--minutes-excel",
        default="dataset/department_posture_minutes.xlsx",
        help="Excel file path with columns: department, posture, minutes",
    )
    args = parser.parse_args()

    dataset_root = Path(args.dataset)
    if not dataset_root.exists():
        raise SystemExit(f"Dataset path not found: {dataset_root}")

    app = create_app()
    processed_types = 0
    with app.app_context():
        minutes_excel = Path(args.minutes_excel)
        if minutes_excel.exists():
            summary = sync_department_posture_minutes_from_excel(
                excel_path=minutes_excel,
                allow_insert=True,
            )
            print(
                f"[INFO] Department posture minutes imported: "
                f"rows={summary['total_rows']}, inserted={summary['inserted']}, "
                f"updated={summary['updated']}, skipped={summary['skipped']}"
            )
        else:
            print(f"[INFO] Minutes Excel not found, skipping import: {minutes_excel}")

        for work_dir in sorted(dataset_root.iterdir()):
            if not work_dir.is_dir():
                continue
            if work_dir.name.lower() == "references":
                continue

            work_type = work_dir.name
            correct_paths = _list_images(work_dir / "correct")
            incorrect_paths = _list_images(work_dir / "incorrect")
            if not correct_paths:
                print(f"[SKIP] {work_type}: no images under {work_dir / 'correct'}")
                continue

            correct_calc = calculate_reference_from_images(correct_paths, category="Sitting")
            if int(correct_calc.get("processed_count", 0)) == 0:
                print(f"[SKIP] {work_type}: no usable correct images (pose extraction failed).")
                continue

            incorrect_calc = calculate_incorrect_profile_from_images(incorrect_paths)
            correct_db = store_image_measurements(work_type, "correct", correct_paths)
            incorrect_db = store_image_measurements(work_type, "incorrect", incorrect_paths)

            saved = upsert_reference_row(
                work_type=work_type,
                category=None,
                department=args.department,
                risk_low_score=args.risk_low,
                risk_medium_score=args.risk_medium,
                risk_high_score=args.risk_high,
                recommended_break_minutes=args.break_minutes,
                calculated=correct_calc,
                incorrect_calculated=incorrect_calc,
            )

            processed_types += 1
            print(
                f"[OK] {work_type}: profile saved (updated={saved['updated_existing']}) | "
                f"correct processed={correct_calc['processed_count']} failed={correct_calc['failed_count']} | "
                f"incorrect processed={incorrect_calc['processed_count']} failed={incorrect_calc['failed_count']} | "
                f"db logs correct(ok={correct_db['ok_count']}, failed={correct_db['failed_count']}), "
                f"incorrect(ok={incorrect_db['ok_count']}, failed={incorrect_db['failed_count']})"
            )

    print(f"Done. Total trained work types: {processed_types}")


if __name__ == "__main__":
    main()
