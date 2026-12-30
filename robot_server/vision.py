"""Optional, failure-isolated YOLO26n person detection for the dashboard."""

from __future__ import annotations

import os
import site
import threading
import time
from pathlib import Path
from typing import Callable

from .rescue import BAGS, PERSON, describe

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL_PATH = PROJECT_ROOT / "yolo26n_ncnn_model"


class VisionManager:
    """Run optional person detection without making control depend on it."""

    def __init__(self, sources: dict[str, Callable[[], object | None]], should_pause: Callable[[], bool] | None = None) -> None:
        self._sources = sources
        self._should_pause = should_pause or (lambda: False)
        self._enabled = {source: False for source in sources}
        self._states = {source: self._new_state() for source in sources}
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._model = None
        self.include_bags = os.environ.get("VISION_BAG_CONTEXT", "0") == "1"
        self._model_error: str | None = None
        self.interval = max(0.2, float(os.environ.get("VISION_PERSON_INTERVAL_SECONDS", os.environ.get("VISION_INTERVAL_SECONDS", "0.35"))))
        self.confidence = float(os.environ.get("VISION_PERSON_CONFIDENCE", os.environ.get("VISION_CONFIDENCE", "0.20")))
        self.image_size = int(os.environ.get("VISION_IMAGE_SIZE", "320"))
        configured_model = os.environ.get("VISION_MODEL", "").strip()
        self.model_path = str(Path(configured_model).expanduser().resolve()) if configured_model else str(DEFAULT_MODEL_PATH)
        self.site_packages_path = os.environ.get("VISION_SITE_PACKAGES", "").strip()
        self._site_packages_added = False

    @staticmethod
    def _new_state() -> dict:
        return {"enabled": False, "available": None, "error": None, "detections": [], "updated_at_ms": None, "frame_width": 0, "frame_height": 0}

    def snapshot(self, source: str) -> dict:
        with self._lock:
            if source not in self._states:
                raise KeyError(source)
            return dict(self._states[source], detections=list(self._states[source]["detections"]))

    def set_enabled(self, source: str, enabled: bool) -> dict:
        with self._lock:
            if source not in self._states:
                raise KeyError(source)
            if enabled:
                # Match the partner baseline: only one YOLO camera at a time on Pi 4.
                for other in self._sources:
                    if other == source:
                        continue
                    self._enabled[other] = False
                    self._states[other].update(enabled=False, available=None, error=None, detections=[])
            self._enabled[source] = enabled
            state = self._states[source]
            state["enabled"] = enabled
            if not enabled:
                state.update(available=None, error=None, detections=[])
            else:
                # A prior failed load must not poison every future C-toggle attempt.
                if self._model is None:
                    self._model_error = None
                state.update(available=None, error=None)
            if self._thread is None:
                self._thread = threading.Thread(target=self._run, name="optional-yolo", daemon=True)
                self._thread.start()
        self._wake.set()
        return self.snapshot(source)

    def _load_model(self):
        if self._model is not None:
            return self._model
        if self._model_error:
            raise RuntimeError(self._model_error)
        try:
            self._add_optional_site_packages()
            model_path = Path(self.model_path)
            if not model_path.exists():
                raise RuntimeError(f"Vision model not found at {model_path}. Run installer/install-vision.sh.")
            from ultralytics import YOLO  # type: ignore
            self._model = YOLO(str(model_path), task="detect")
            return self._model
        except Exception as error:
            self._model_error = f"YOLO unavailable: {error}"
            raise RuntimeError(self._model_error) from error

    def _add_optional_site_packages(self) -> None:
        """Support older installs while preferring the dedicated vision interpreter."""
        if self._site_packages_added or not self.site_packages_path:
            return
        package_dir = Path(self.site_packages_path)
        if not package_dir.is_dir():
            raise RuntimeError("Configured YOLO environment is missing. Run installer/install-vision.sh again.")
        site.addsitedir(str(package_dir))
        self._site_packages_added = True

    def _run_one(self, source: str) -> None:
        try:
            import cv2  # type: ignore
            import numpy as np  # type: ignore
            frame = self._sources[source]()
            if frame is None:
                raise RuntimeError("No camera frame available")
            if isinstance(frame, bytes):
                frame = cv2.imdecode(np.frombuffer(frame, dtype=np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                raise RuntimeError("Camera frame could not be decoded")
            model = self._load_model()
            classes = [PERSON, *BAGS] if self.include_bags else [PERSON]
            result = model(frame, classes=classes, conf=self.confidence, imgsz=self.image_size,
                           max_det=30 if self.include_bags else 10, verbose=False)[0]
            if result.names[PERSON] != "person":
                raise RuntimeError("Expected COCO person at class 0")
            height, width = frame.shape[:2]
            boxes = getattr(result, "boxes", None)
            detections = describe(frame, boxes if boxes is not None else [], self.include_bags)
            with self._lock:
                if not self._enabled[source]:
                    return
                self._states[source].update(available=True, error=None, detections=detections, updated_at_ms=round(time.time() * 1000), frame_width=width, frame_height=height)
        except Exception as error:
            with self._lock:
                if not self._enabled[source]:
                    return
                self._states[source].update(available=False, error=str(error), detections=[], updated_at_ms=round(time.time() * 1000))

    def _run(self) -> None:
        while not self._stop.is_set():
            with self._lock:
                active = [source for source, enabled in self._enabled.items() if enabled]
            if not active:
                self._wake.wait(timeout=1)
                self._wake.clear()
                continue
            if self._should_pause():
                with self._lock:
                    for source in active:
                        self._states[source].update(available=None, error=None, detections=[], updated_at_ms=None)
                self._wake.wait(timeout=0.1)
                self._wake.clear()
                continue
            for source in active:
                if self._stop.is_set() or self._should_pause():
                    break
                self._run_one(source)
            self._wake.wait(timeout=self.interval)
            self._wake.clear()

    def close(self) -> None:
        self._stop.set()
        self._wake.set()
        if self._thread:
            self._thread.join(timeout=1)
