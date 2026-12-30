"""Exercise the dashboard worker on a local reference JPEG and a blank frame."""

import json
import time

import cv2
import numpy as np
from ultralytics.utils import ASSETS

from robot_server.vision import VisionManager


def check():
    source = "3tsahur"
    sample = cv2.imread(str(ASSETS / "bus.jpg"))
    if sample is None:
        raise RuntimeError("Missing Ultralytics reference image")
    # Letterbox the portrait sample into the C270 balanced profile.
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    frame[:, 140:500] = cv2.resize(sample, (360, 480))
    manager = VisionManager({source: lambda: jpeg})
    # Use the synchronous path without starting a second worker or camera.
    manager._enabled[source] = True
    for image, expected in [(frame, True), (np.zeros_like(frame), False)]:
        ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 65])
        if not ok:
            raise RuntimeError("JPEG encoding failed")
        jpeg = encoded.tobytes()
        started = time.monotonic()
        manager._run_one(source)
        state = manager.snapshot(source)
        print(f"Worker time {(time.monotonic() - started) * 1000:.0f} ms", json.dumps(state))
        if not state["available"]:
            raise RuntimeError(state["error"])
        people = state["detections"]
        if bool(people) != expected or any(p["label"] != "person" or "upper_color" not in p for p in people):
            raise RuntimeError("Unexpected detections in VisionManager self-test")
    print("3TSAHUR VisionManager JPEG self-test passed.")


if __name__ == "__main__":
    check()
