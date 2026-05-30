from __future__ import annotations

import math
from pathlib import Path
from typing import Any


try:
    import cv2  # type: ignore
except Exception:  # pragma: no cover
    cv2 = None

try:
    import mediapipe as mp  # type: ignore
except Exception:  # pragma: no cover
    mp = None


def _angle_between(v1: tuple[float, float], v2: tuple[float, float]) -> float:
    dot = v1[0] * v2[0] + v1[1] * v2[1]
    mag1 = math.hypot(v1[0], v1[1])
    mag2 = math.hypot(v2[0], v2[1])
    if mag1 == 0 or mag2 == 0:
        return 0.0
    cos_value = max(-1.0, min(1.0, dot / (mag1 * mag2)))
    return math.degrees(math.acos(cos_value))


def _line_angle_from_horizontal(a: tuple[float, float], b: tuple[float, float]) -> float:
    return abs(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))


def _midpoint(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def _lm_point(landmarks: Any, idx: int, width: int, height: int) -> tuple[float, float]:
    lm = landmarks[idx]
    return (lm.x * width, lm.y * height)


def _joint_angle(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    ab = (a[0] - b[0], a[1] - b[1])
    cb = (c[0] - b[0], c[1] - b[1])
    return _angle_between(ab, cb)


def _wrist_extension_from_triplet(
    elbow: tuple[float, float], wrist: tuple[float, float], index_tip: tuple[float, float]
) -> float:
    forearm = (wrist[0] - elbow[0], wrist[1] - elbow[1])
    hand = (index_tip[0] - wrist[0], index_tip[1] - wrist[1])
    return _angle_between(forearm, hand)


def _extract_pose_geometry(image: Any) -> dict[str, Any]:
    h, w = image.shape[:2]
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    pose = mp.solutions.pose.Pose(
        static_image_mode=True,
        model_complexity=1,
        min_detection_confidence=0.5,
    )
    result = pose.process(rgb)
    pose.close()

    if not result.pose_landmarks:
        return {"ok": False, "error": "No human pose detected in image.", "angles": {}}

    lm = result.pose_landmarks.landmark
    L = mp.solutions.pose.PoseLandmark

    left_ear = _lm_point(lm, L.LEFT_EAR.value, w, h)
    right_ear = _lm_point(lm, L.RIGHT_EAR.value, w, h)
    left_shoulder = _lm_point(lm, L.LEFT_SHOULDER.value, w, h)
    right_shoulder = _lm_point(lm, L.RIGHT_SHOULDER.value, w, h)
    left_hip = _lm_point(lm, L.LEFT_HIP.value, w, h)
    right_hip = _lm_point(lm, L.RIGHT_HIP.value, w, h)
    left_knee = _lm_point(lm, L.LEFT_KNEE.value, w, h)
    right_knee = _lm_point(lm, L.RIGHT_KNEE.value, w, h)
    left_ankle = _lm_point(lm, L.LEFT_ANKLE.value, w, h)
    right_ankle = _lm_point(lm, L.RIGHT_ANKLE.value, w, h)
    left_foot_index = _lm_point(lm, L.LEFT_FOOT_INDEX.value, w, h)
    right_foot_index = _lm_point(lm, L.RIGHT_FOOT_INDEX.value, w, h)
    left_elbow = _lm_point(lm, L.LEFT_ELBOW.value, w, h)
    right_elbow = _lm_point(lm, L.RIGHT_ELBOW.value, w, h)
    left_wrist = _lm_point(lm, L.LEFT_WRIST.value, w, h)
    right_wrist = _lm_point(lm, L.RIGHT_WRIST.value, w, h)
    left_index = _lm_point(lm, L.LEFT_INDEX.value, w, h)
    right_index = _lm_point(lm, L.RIGHT_INDEX.value, w, h)

    ear_mid = _midpoint(left_ear, right_ear)
    shoulder_mid = _midpoint(left_shoulder, right_shoulder)
    hip_mid = _midpoint(left_hip, right_hip)

    vertical = (0.0, -1.0)
    neck_vector = (ear_mid[0] - shoulder_mid[0], ear_mid[1] - shoulder_mid[1])
    back_vector = (shoulder_mid[0] - hip_mid[0], shoulder_mid[1] - hip_mid[1])

    # Smaller values indicate closer alignment to neutral vertical posture.
    neck_angle = round(_angle_between(neck_vector, vertical), 2)
    back_angle = round(_angle_between(back_vector, vertical), 2)

    # 0 degrees means level shoulders.
    shoulder_tilt = round(_line_angle_from_horizontal(left_shoulder, right_shoulder), 2)
    if shoulder_tilt > 90:
        shoulder_tilt = round(180 - shoulder_tilt, 2)

    # Wrist extension proxy using both forearms and hands.
    left_wrist_extension = _wrist_extension_from_triplet(left_elbow, left_wrist, left_index)
    right_wrist_extension = _wrist_extension_from_triplet(right_elbow, right_wrist, right_index)
    wrist_extension = round((left_wrist_extension + right_wrist_extension) / 2.0, 2)

    # Lower-body posture metrics for standing analysis.
    hip_tilt = round(_line_angle_from_horizontal(left_hip, right_hip), 2)
    if hip_tilt > 90:
        hip_tilt = round(180 - hip_tilt, 2)

    left_knee_angle = _joint_angle(left_hip, left_knee, left_ankle)
    right_knee_angle = _joint_angle(right_hip, right_knee, right_ankle)
    knee_flexion = round((abs(180.0 - left_knee_angle) + abs(180.0 - right_knee_angle)) / 2.0, 2)

    left_ankle_angle = _joint_angle(left_knee, left_ankle, left_foot_index)
    right_ankle_angle = _joint_angle(right_knee, right_ankle, right_foot_index)
    ankle_deviation = round((abs(90.0 - left_ankle_angle) + abs(90.0 - right_ankle_angle)) / 2.0, 2)

    angles = {
        "neck_angle": neck_angle,
        "back_angle": back_angle,
        "shoulder_tilt": shoulder_tilt,
        "wrist_extension": wrist_extension,
        "left_wrist_extension": round(left_wrist_extension, 2),
        "right_wrist_extension": round(right_wrist_extension, 2),
        "hip_tilt": hip_tilt,
        "knee_flexion": knee_flexion,
        "ankle_deviation": ankle_deviation,
    }
    points = {
        "left_shoulder": left_shoulder,
        "right_shoulder": right_shoulder,
        "left_hip": left_hip,
        "right_hip": right_hip,
        "left_knee": left_knee,
        "right_knee": right_knee,
        "left_ankle": left_ankle,
        "right_ankle": right_ankle,
        "left_foot_index": left_foot_index,
        "right_foot_index": right_foot_index,
        "left_elbow": left_elbow,
        "right_elbow": right_elbow,
        "left_wrist": left_wrist,
        "right_wrist": right_wrist,
        "left_index": left_index,
        "right_index": right_index,
        "ear_mid": ear_mid,
        "shoulder_mid": shoulder_mid,
        "hip_mid": hip_mid,
    }
    return {"ok": True, "error": None, "angles": angles, "points": points}


def extract_posture_angles_from_image(image_path: Path) -> dict[str, Any]:
    if cv2 is None or mp is None:
        return {
            "ok": False,
            "error": "Install opencv-python and mediapipe to enable angle extraction.",
            "angles": {},
        }

    image = cv2.imread(str(image_path))
    if image is None:
        return {"ok": False, "error": "Could not read baseline image.", "angles": {}}

    geometry = _extract_pose_geometry(image)
    return {"ok": geometry["ok"], "error": geometry["error"], "angles": geometry["angles"]}


def generate_angle_extraction_visual(
    image_path: Path,
    output_path: Path | None = None,
) -> dict[str, Any]:
    if cv2 is None or mp is None:
        return {
            "ok": False,
            "error": "Install opencv-python and mediapipe to enable angle extraction visuals.",
            "angles": {},
            "output_path": None,
        }

    image = cv2.imread(str(image_path))
    if image is None:
        return {"ok": False, "error": "Could not read input image.", "angles": {}, "output_path": None}

    geometry = _extract_pose_geometry(image)
    if not geometry.get("ok"):
        return {
            "ok": False,
            "error": geometry.get("error"),
            "angles": {},
            "output_path": None,
        }

    points = geometry["points"]
    angles = geometry["angles"]
    vis = image.copy()

    def _p(name: str) -> tuple[int, int]:
        x, y = points[name]
        return (int(round(x)), int(round(y)))

    shoulder_mid = _p("shoulder_mid")
    hip_mid = _p("hip_mid")
    ear_mid = _p("ear_mid")
    left_shoulder = _p("left_shoulder")
    right_shoulder = _p("right_shoulder")
    left_elbow = _p("left_elbow")
    left_wrist = _p("left_wrist")
    left_index = _p("left_index")
    right_elbow = _p("right_elbow")
    right_wrist = _p("right_wrist")
    right_index = _p("right_index")
    left_hip = _p("left_hip")
    right_hip = _p("right_hip")
    left_knee = _p("left_knee")
    right_knee = _p("right_knee")
    left_ankle = _p("left_ankle")
    right_ankle = _p("right_ankle")
    left_foot_index = _p("left_foot_index")
    right_foot_index = _p("right_foot_index")

    neck_ref = (shoulder_mid[0], max(0, shoulder_mid[1] - 120))
    back_ref = (hip_mid[0], max(0, hip_mid[1] - 120))

    cv2.line(vis, shoulder_mid, ear_mid, (0, 255, 255), 2)  # neck vector
    cv2.line(vis, shoulder_mid, neck_ref, (0, 180, 255), 2)  # neck vertical reference
    cv2.line(vis, hip_mid, shoulder_mid, (0, 220, 0), 2)  # back vector
    cv2.line(vis, hip_mid, back_ref, (0, 130, 255), 2)  # back vertical reference
    cv2.line(vis, left_shoulder, right_shoulder, (255, 180, 0), 2)  # shoulder tilt
    cv2.line(vis, left_elbow, left_wrist, (255, 0, 255), 2)  # left forearm
    cv2.line(vis, left_wrist, left_index, (255, 120, 0), 2)  # left hand
    cv2.line(vis, right_elbow, right_wrist, (255, 0, 255), 2)  # right forearm
    cv2.line(vis, right_wrist, right_index, (255, 120, 0), 2)  # right hand
    cv2.line(vis, left_hip, right_hip, (120, 255, 255), 2)  # hip tilt
    cv2.line(vis, left_hip, left_knee, (90, 255, 90), 2)  # left thigh
    cv2.line(vis, left_knee, left_ankle, (90, 200, 90), 2)  # left shank
    cv2.line(vis, right_hip, right_knee, (90, 255, 90), 2)  # right thigh
    cv2.line(vis, right_knee, right_ankle, (90, 200, 90), 2)  # right shank
    cv2.line(vis, left_ankle, left_foot_index, (120, 150, 255), 2)  # left foot
    cv2.line(vis, right_ankle, right_foot_index, (120, 150, 255), 2)  # right foot

    for name in (
        "ear_mid",
        "shoulder_mid",
        "hip_mid",
        "left_shoulder",
        "right_shoulder",
        "left_elbow",
        "right_elbow",
        "left_wrist",
        "right_wrist",
        "left_index",
        "right_index",
        "left_hip",
        "right_hip",
        "left_knee",
        "right_knee",
        "left_ankle",
        "right_ankle",
        "left_foot_index",
        "right_foot_index",
    ):
        cv2.circle(vis, _p(name), 4, (255, 255, 255), -1)

    text_lines = [
        f"Neck angle: {angles['neck_angle']:.2f} deg",
        f"Back angle: {angles['back_angle']:.2f} deg",
        f"Shoulder tilt: {angles['shoulder_tilt']:.2f} deg",
        f"Wrist ext avg: {angles['wrist_extension']:.2f} deg",
        f"Left wrist ext: {angles['left_wrist_extension']:.2f} deg",
        f"Right wrist ext: {angles['right_wrist_extension']:.2f} deg",
        f"Hip tilt: {angles['hip_tilt']:.2f} deg",
        f"Knee flexion: {angles['knee_flexion']:.2f} deg",
        f"Ankle deviation: {angles['ankle_deviation']:.2f} deg",
    ]
    # Keep metrics away from body landmarks: render them in a bottom-right panel.
    panel_margin = 12
    line_h = 28
    panel_w = 300
    panel_h = panel_margin * 2 + line_h * len(text_lines)
    x1 = max(0, vis.shape[1] - panel_w - panel_margin)
    y1 = max(0, vis.shape[0] - panel_h - panel_margin)
    x2 = min(vis.shape[1], x1 + panel_w)
    y2 = min(vis.shape[0], y1 + panel_h)

    panel = vis.copy()
    cv2.rectangle(panel, (x1, y1), (x2, y2), (15, 15, 15), -1)
    cv2.addWeighted(panel, 0.5, vis, 0.5, 0, vis)

    y = y1 + 24
    for text in text_lines:
        cv2.putText(
            vis,
            text,
            (x1 + 10, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.62,
            (245, 245, 245),
            1,
            cv2.LINE_AA,
        )
        y += line_h

    if output_path is None:
        output_path = image_path.with_name(f"{image_path.stem}_angles.jpg")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ok_write = bool(cv2.imwrite(str(output_path), vis))
    if not ok_write:
        return {
            "ok": False,
            "error": f"Failed to save visual output to {output_path}",
            "angles": angles,
            "output_path": str(output_path),
        }
    return {"ok": True, "error": None, "angles": angles, "output_path": str(output_path)}
