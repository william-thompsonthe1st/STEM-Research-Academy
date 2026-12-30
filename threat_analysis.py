"""YOLO26n scene observations from a stationary Sahur or LARP camera."""

import argparse
import contextlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from scene import LABELS, REPORTS, Scene


DEFAULT_MODEL = Path(__file__).resolve().parent / "yolo26n_ncnn_model"


def read_frame(hub, source):
    import cv2
    import numpy as np

    try:
        with urlopen(f"{hub.rstrip('/')}/api/frames/{source}", timeout=2) as response:
            if response.headers.get_content_type() != "image/jpeg":
                return "unavailable", None
            jpeg = response.read(4_000_001)
    except HTTPError as error:
        error.close()
        return ("paused" if error.code == 409 else "unavailable"), None
    except (OSError, ValueError):
        return "unavailable", None
    if not jpeg or len(jpeg) > 4_000_000:
        return "unavailable", None
    image = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)
    return ("unavailable", None) if image is None else ("available", image)


def detect(model, frame):
    classes = [i for i, name in model.names.items() if name in LABELS]
    if model.names.get(0) != "person" or len(classes) != len(LABELS):
        raise ValueError("Expected a COCO detection model with person and scene classes")
    result = model.predict(frame, classes=classes, imgsz=320, conf=0.35, device="cpu", verbose=False)[0]
    boxes = result.boxes.cpu()
    detections = [(result.names[int(cls)], coords)
                  for cls, coords in zip(boxes.cls.tolist(), boxes.xyxyn.tolist())]
    return result, detections


def run(args, scene, output):
    import cv2
    from ultralytics import YOLO

    if args.export:
        # Run this step once with network access, from the project directory.
        print(YOLO("yolo26n.pt").export(format="ncnn", imgsz=320, batch=1, device="cpu"))
        return 0
    if not args.model.exists():
        raise SystemExit("Model missing. Run python threat_analysis.py --export from the project directory.")
    model = YOLO(str(args.model), task="detect")
    source = "image" if args.image else args.source
    showing = False
    try:
        while True:
            if args.image:
                frame = cv2.imread(str(args.image))
                state = "unavailable" if frame is None else "available"
            else:
                state, frame = read_frame(args.hub, args.source)
            timestamp = datetime.now(timezone.utc).isoformat()
            if state == "available":
                result, detections = detect(model, frame)
                analysis = scene.update(detections)
                if args.show:
                    # Standard Ultralytics labels and confidence. No custom overlays.
                    cv2.imshow("Ultralytics YOLO", result[result.boxes.cls == 0].plot())
                    showing = True
            else:
                analysis = scene.update(state=state)
                if showing:
                    cv2.destroyAllWindows()
                    showing = False
            print(json.dumps({"source": source, "time_utc": timestamp, **analysis}), file=output, flush=True)
            if showing and cv2.waitKey(0 if args.image or args.once else 1) & 255 in (27, ord("q")):
                return 0
            if args.once or args.image:
                return 0 if state == "available" else 2
            time.sleep(0.5)
    finally:
        if showing:
            cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--export", action="store_true")
    mode.add_argument("--image", type=Path)
    mode.add_argument("--source", choices=["3tsahur", "larp-a", "larp-b"], default="3tsahur")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--hub", default="http://127.0.0.1:8080")
    parser.add_argument("--report", choices=REPORTS, action="append", default=[])
    parser.add_argument("--zone", nargs=4, type=float, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--show", action="store_true", help="Use the standard YOLO person box display")
    args = parser.parse_args()
    try:
        scene = Scene(args.report, args.zone)
    except ValueError as error:
        parser.error(str(error))
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "2"
    # Ultralytics writes model loading messages to stdout during initialization.
    output = sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        return run(args, scene, output)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
