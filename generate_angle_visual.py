from __future__ import annotations

import argparse
from pathlib import Path

from posture_app.ml.posture_angles import generate_angle_extraction_visual


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an annotated image that shows how posture angles are extracted."
    )
    parser.add_argument(
        "--image",
        required=True,
        help="Input image path (example: dataset/coding.jpg)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output image path (default: <input>_angles.jpg)",
    )
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        raise SystemExit(f"Image not found: {image_path}")

    output_path = Path(args.output) if args.output else None
    result = generate_angle_extraction_visual(image_path=image_path, output_path=output_path)
    if not result.get("ok"):
        raise SystemExit(f"Failed: {result.get('error')}")

    print(f"[OK] Angle visual created: {result['output_path']}")
    print(f"[INFO] Angles: {result['angles']}")


if __name__ == "__main__":
    main()
