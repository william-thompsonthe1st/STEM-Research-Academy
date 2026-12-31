"""Pinned INT8 firearm and knife detector. The model runs locally on one frame at a time."""

import hashlib
import math
from pathlib import Path
from urllib.request import urlopen

MODEL = Path(__file__).resolve().with_name("weapon-detector-small-int8.onnx")
REVISION = "fdc931a209472ba4cbd4e5653205b9a1f70c5f61"
URL = f"https://huggingface.co/tinylens/weapon-detector-small/resolve/{REVISION}/onnx/model_quantized.onnx"
SHA256 = "dee9596d514c7ccfe3f5af7e08d4155bd309802479415bf65dee0d8f7a895afa"
SIZE = 7_105_684
CLASSES = ("firearm", "knife")


def verify(data):
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Weapon model checksum mismatch. Run --download-weapons to repair it.")
    return data


def download(path=MODEL):
    with urlopen(URL, timeout=90) as response:
        data = verify(response.read(SIZE + 1))
    partial = path.with_suffix(".onnx.part")
    partial.write_bytes(data)
    partial.replace(path)


def decode(scores, boxes, threshold):
    """D-FINE returns normalized center coordinates, sizes and per-class probabilities."""
    import numpy as np

    if scores.shape != (1, 300, 2) or boxes.shape != (1, 300, 4):
        raise ValueError("Unexpected weapon detector output dimensions")
    if not np.isfinite(scores).all() or not np.isfinite(boxes).all():
        raise ValueError("Invalid values in weapon detector output")
    detections = []
    for index in np.flatnonzero(scores[0].max(axis=1) >= threshold):
        cls = int(scores[0, index].argmax())
        confidence = float(scores[0, index, cls])
        cx, cy, w, h = map(float, boxes[0, index])
        bounds = (max(0., cx - w / 2), max(0., cy - h / 2), min(1., cx + w / 2), min(1., cy + h / 2))
        if bounds[0] < bounds[2] and bounds[1] < bounds[3] and confidence <= 1:
            detections.append((CLASSES[cls], bounds, confidence))
    return detections


class WeaponDetector:
    def __init__(self, path=MODEL, threshold=0.4):
        import onnxruntime as ort

        if not math.isfinite(threshold) or not 0 < threshold <= 1:
            raise ValueError("Weapon confidence must be greater than 0 and at most 1")
        self.threshold = threshold
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.session = ort.InferenceSession(verify(path.read_bytes()), options, providers=["CPUExecutionProvider"])

    def predict(self, frame):
        import cv2
        import numpy as np

        # This model expects a square stretch, unlike YOLO's padded input.
        image = cv2.cvtColor(cv2.resize(frame, (640, 640)), cv2.COLOR_BGR2RGB)
        tensor = np.ascontiguousarray(image.transpose(2, 0, 1)[None], dtype=np.float32)
        tensor /= 255.0
        scores, boxes = self.session.run(["scores", "boxes"], {"pixel_values": tensor})
        return decode(scores, boxes, self.threshold)
