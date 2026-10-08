"""Alerts: desktop notification + beep (never blocks the main loop)."""

import platform
import threading


def notify(title, message):
    print(f"\n{'=' * 50}\n[ALERT] {title}: {message}\n{'=' * 50}\n")
    try:
        from plyer import notification
        notification.notify(title=title, message=message,
                            app_name="WhoIsBehindYou", timeout=5)
    except Exception as e:
        print(f"(desktop notification failed: {e})")


def _beep_blocking():
    try:
        if platform.system() == "Windows":
            import winsound
            for _ in range(3):
                winsound.Beep(1000, 250)
        else:
            print("\a", end="", flush=True)
    except Exception:
        pass


def beep():
    threading.Thread(target=_beep_blocking, daemon=True).start()
