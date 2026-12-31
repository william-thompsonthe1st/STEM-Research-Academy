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
from urllib.request import Request, urlopen

from scene import COCO_LABELS, REPORTS, Scene
from weapons import MODEL, WeaponDetector, download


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


def detect(model, detector, frame):
    # Use one source for knives so the same object isn't counted by both networks.
    classes = [i for i, name in model.names.items() if name in COCO_LABELS]
    if model.names.get(0) != "person" or len(classes) != len(COCO_LABELS):
        raise ValueError("Expected a COCO detection model with person and scene classes")
    result = model.predict(frame, classes=classes, imgsz=320, conf=0.35, device="cpu", verbose=False)[0]
    boxes = result.boxes.cpu()
    detections = [(result.names[int(cls)], coords, score)
                  for cls, coords, score in zip(boxes.cls.tolist(), boxes.xyxyn.tolist(), boxes.conf.tolist())]
    detections.extend(detector.predict(frame))
    return detections


def plot(frame, detections):
    """Use a single standard Ultralytics Results plot for both models."""
    import numpy as np
    from ultralytics.engine.results import Results

    names = {0: "person", 1: "firearm", 2: "knife", 3: "scissors"}
    ids = {name: i for i, name in names.items()}
    height, width = frame.shape[:2]
    rows = [[x1 * width, y1 * height, x2 * width, y2 * height, score, ids[label]]
            for label, (x1, y1, x2, y2), score in detections if label in ids]
    boxes = np.asarray(rows, dtype=np.float32).reshape(-1, 6)
    return Results(frame, path="frame.jpg", names=names, boxes=boxes).plot(conf=True)


def check_models(model, detector, output):
    """Run an explicit bench test without a camera, window or robot server."""
    import hashlib
    import platform

    import cv2
    import numpy as np
    from ultralytics.utils import ASSETS

    # Public-domain US Army photograph from Wikimedia Commons, used only for --check.
    request = Request("https://upload.wikimedia.org/wikipedia/commons/6/61/M9-pistolet.jpg",
                      headers={"User-Agent": "SahurVisionCheck/1.0 (https://github.com/william-thompsonthe1st/STEM-Research-Academy)"})
    try:
        with urlopen(request, timeout=30) as response:
            reference = response.read(109_000)
    except OSError as error:
        raise SystemExit(f"Reference download failed ({error}). Test a local photo with --image.") from error
    if hashlib.sha256(reference).hexdigest() != "65ae7bd4e91a02e91455037f2c4d4a175977a062d29dbb16c3f494d1118ffacb":
        raise SystemExit("Reference photo changed. Cannot verify firearm inference.")
    gun = cv2.imdecode(np.frombuffer(reference, np.uint8), cv2.IMREAD_COLOR)
    bus = cv2.imread(str(ASSETS / "bus.jpg"))
    if gun is None or bus is None:
        raise SystemExit("Missing or unreadable test photo")
    blank = np.zeros((480, 640, 3), np.uint8)
    detect(model, detector, blank)  # Warm up model loading before timing.
    scene = Scene()
    passed = True
    for name, sample in (("reference", gun), ("bus", bus), ("blank", blank)):
        ok, jpeg = cv2.imencode(".jpg", cv2.resize(sample, (640, 480)), [cv2.IMWRITE_JPEG_QUALITY, 65])
        if not ok:
            raise SystemExit("JPEG encoding unavailable")
        frame = cv2.imdecode(jpeg, cv2.IMREAD_COLOR)
        started = time.perf_counter()
        detections = detect(model, detector, frame)
        elapsed = time.perf_counter() - started
        obs = scene.update(detections)["observations"]
        if name == "reference":
            valid = "possible_firearm" in obs["cues"]
        elif name == "bus":
            valid = not obs["object_flags"] and "people_and_vehicles_in_frame" in obs["cues"]
        else:
            valid = not obs["counts"]
        passed &= valid
        print(json.dumps({"test": name, "passed": valid, "architecture": platform.machine(),
                          "inference_ms": round(elapsed * 1000, 1), **obs}), file=output, flush=True)
    return 0 if passed else 1


def run(args, scene, output):
    if args.download_weapons:
        download()
        print(f"Verified {MODEL}", file=output)
        return 0

    import cv2
    from ultralytics import YOLO

    if args.export:
        # Run this step once with network access, from the project directory.
        download()
        print(YOLO("yolo26n.pt").export(format="ncnn", imgsz=320, batch=1, device="cpu"))
        return 0
    if not args.model.exists():
        raise SystemExit("Model missing. Run python threat_analysis.py --export from the project directory.")
    if not MODEL.is_file():
        raise SystemExit("Weapon model missing. Run python threat_analysis.py --download-weapons.")
    cv2.setNumThreads(2)
    detector = WeaponDetector(threshold=args.weapon_conf)
    model = YOLO(str(args.model), task="detect")
    if args.check:
        return check_models(model, detector, output)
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
                started = time.perf_counter()
                detections = detect(model, detector, frame)
                analysis = scene.update(detections)
                analysis["inference_ms"] = round(1000 * (time.perf_counter() - started), 1)
                if args.show:
                    cv2.imshow("Ultralytics YOLO", plot(frame, detections))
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
    mode.add_argument("--check", action="store_true", help="Download a reference photo and test both models on CPU")
    mode.add_argument("--download-weapons", action="store_true", help="Install only the pinned weapon model")
    mode.add_argument("--image", type=Path)
    mode.add_argument("--source", choices=["3tsahur", "larp-a", "larp-b"], default="3tsahur")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--weapon-conf", type=float, default=0.4, help="Gun and knife threshold (default 0.4)")
    parser.add_argument("--hub", default="http://127.0.0.1:8080")
    parser.add_argument("--report", choices=REPORTS, action="append", default=[])
    parser.add_argument("--zone", nargs=4, type=float, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--show", action="store_true", help="Use the standard YOLO box and confidence display")
    args = parser.parse_args()
    if not 0 < args.weapon_conf <= 1:
        parser.error("--weapon-conf must be greater than 0 and at most 1")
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
