from __future__ import annotations

import threading

try:
    from plyer import notification as plyer_notification
except Exception:  # pragma: no cover - optional runtime dependency safety
    plyer_notification = None


def send_startup_notification() -> None:
    if plyer_notification is None:
        print("Plyer not available. Install dependencies to enable desktop alerts.")
        return

    try:
        plyer_notification.notify(
            title="AI Posture Demo Running",
            message="Project started successfully. Demo monitoring is active.",
            timeout=8,
        )
        print("Desktop notification sent via Plyer.")
    except Exception as exc:  # pragma: no cover
        print(f"Desktop notification failed: {exc}")


def send_desktop_notification(title: str, message: str, timeout: int = 8) -> bool:
    if plyer_notification is None:
        print("Plyer not available. Install dependencies to enable desktop alerts.")
        return False
    try:
        plyer_notification.notify(title=title, message=message, timeout=int(timeout))
        return True
    except Exception as exc:  # pragma: no cover
        print(f"Desktop notification failed: {exc}")
        return False


def schedule_startup_notification(delay_seconds: int = 30) -> None:
    timer = threading.Timer(delay_seconds, send_startup_notification)
    timer.daemon = True
    timer.start()
