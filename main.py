"""
WhoIsBehindYou? - CLI mode with live preview window.
Keys:  q = quit | z = draw zone | c = clear zone
"""

import time

import cv2

from core.util import setup_runtime

setup_runtime()

from core.config import load_config, save_zone   # noqa: E402
from core.event_manager import RISK_LEVELS       # noqa: E402
from core.monitor import Monitor                 # noqa: E402

COLORS = {0: (0, 255, 0), 1: (0, 200, 200), 2: (0, 150, 255), 3: (0, 0, 255)}
WINDOW = "WhoIsBehindYou? (q=quit z=zone c=clear)"


def draw_zone_interactive(frame):
    roi = cv2.selectROI("Drag zone, ENTER to confirm, C to cancel", frame, False, False)
    cv2.destroyWindow("Drag zone, ENTER to confirm, C to cancel")
    x, y, w, h = roi
    if w == 0 or h == 0:
        return None
    return [int(x), int(y), int(x + w), int(y + h)]


def draw_overlay(monitor, frame):
    risk = monitor.risk
    color = COLORS[risk]
    out = frame.copy()
    for p in monitor.owners:
        x1, y1, x2, y2 = p.box
        cv2.rectangle(out, (x1, y1), (x2, y2), (0, 200, 0), 1)
        cv2.putText(out, "owner", (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 0), 1)
    for p in monitor.persons:
        x1, y1, x2, y2 = p.box
        label = "person FACING YOU" if p.facing else "person"
        cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)
        cv2.putText(out, label, (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    zone = monitor.cfg.get("zone")
    if zone:
        zx1, zy1, zx2, zy2 = zone
        cv2.rectangle(out, (zx1, zy1), (zx2, zy2), (255, 0, 255), 1)
        cv2.putText(out, "ZONE", (zx1, max(12, zy1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 255), 1)
    cv2.putText(out, f"RISK: {RISK_LEVELS[risk]}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
    return out


def main():
    cfg = load_config()
    print("WhoIsBehindYou? starting...")
    try:
        monitor = Monitor(cfg)
        monitor.start()
    except Exception as e:
        print(f"[error] {type(e).__name__}: {e}")
        return 1

    print("Monitoring. Keys: q=quit  z=draw zone  c=clear zone\n")
    try:
        while True:
            frame = monitor.step()
            if frame is None:
                print("[warn] camera frame lost, retrying...")
                time.sleep(1)
                continue

            cv2.imshow(WINDOW, draw_overlay(monitor, frame))
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("z"):
                zone = draw_zone_interactive(frame)
                if zone:
                    cfg["zone"] = zone
                    save_zone(zone)
                    print(f"[zone] saved: {zone}")
            elif key == ord("c"):
                cfg["zone"] = None
                save_zone(None)
                print("[zone] cleared")

            time.sleep(monitor.delay)
    except KeyboardInterrupt:
        pass
    finally:
        monitor.close()
        cv2.destroyAllWindows()
        print("\nMonitoring stopped. Goodbye!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
