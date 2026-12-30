"""Read-only bench check for an already enabled, stationary 3TSahur dashboard."""

import json
import platform
import time
from pathlib import Path
from urllib.request import urlopen


def status():
    with urlopen("http://127.0.0.1:8080/api/status", timeout=2) as response:
        return json.load(response)


def check_stream(read_status=status, sleep=time.sleep):
    updates = []
    seen = 0
    device = None
    for _ in range(40):
        data = read_status()
        if not data["camera_available"]:
            raise RuntimeError(data["camera_error"] or "C270 unavailable")
        device = data["camera_device"]
        vision = data["vision"]["3tsahur"]
        if not vision["enabled"]:
            raise RuntimeError("Enable Vision on the 3TSahur tab first")
        if vision["error"]:
            raise RuntimeError(vision["error"])
        stamp = vision["updated_at_ms"]
        if vision["available"] and stamp and (not updates or stamp > updates[-1]):
            if any(p["label"] != "person" or "upper_color" not in p for p in vision["detections"]):
                raise RuntimeError("Unexpected output schema or non-person label")
            seen += bool(vision["detections"])
            updates.append(stamp)
            if len(updates) == 5:
                break
        sleep(0.25)
    if len(updates) < 5:
        raise RuntimeError("Fewer than five new results. Wait for warmup and check the video feed")
    if not seen:
        raise RuntimeError("No person boxes observed. Retest with a visible volunteer")
    return device, seen, (updates[-1] - updates[0]) / 4


if __name__ == "__main__":
    try:
        board = Path("/proc/device-tree/model").read_text().strip("\x00\n")
        if "Raspberry Pi 5" not in board or platform.machine() != "aarch64":
            raise RuntimeError(f"Expected a Pi 5 with a 64-bit kernel, found {board} {platform.machine()}")
        device, seen, interval = check_stream()
        node = "video" + device if device.isdigit() else Path(device).resolve().name
        camera = (Path("/sys/class/video4linux") / node / "name").read_text().strip()
        print(f"{board}, {camera}, {device}, person boxes in {seen}/5 updates, mean interval {interval:.0f} ms")
        if "c270" not in camera.lower():
            raise RuntimeError("Could not verify C270 from V4L2 name. Check v4l2-ctl --list-devices")
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        raise SystemExit(f"Bench check incomplete — {error}") from error
