
import os

from posture_app import create_app
from posture_app.services.notifications import schedule_startup_notification


app = create_app()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    schedule_startup_notification(delay_seconds=30)
    app.run(host="0.0.0.0", port=port, debug=True, use_reloader=False)

