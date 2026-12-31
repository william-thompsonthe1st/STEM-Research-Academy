"""Scene-level observations only. No tracking, identity lookup or individual score."""

from collections import Counter


VEHICLES = {"bicycle", "car", "motorcycle", "bus", "train", "truck"}
SHARP_OBJECTS = {"knife", "scissors"}
FLAGGED_OBJECTS = SHARP_OBJECTS | {"firearm"}
COCO_LABELS = VEHICLES | {"person", "scissors"}
LABELS = COCO_LABELS | FLAGGED_OBJECTS
REPORTS = ("smoke", "fire", "blocked-exit", "exposed-wiring", "spill", "falling-debris")


def observations(detections, zone=None):
    """Each detection is a class name, normalized box and object confidence."""
    counts = Counter()
    in_zone = Counter()
    flags = []
    for label, (x1, y1, x2, y2), score in detections:
        if label not in LABELS or not (0 <= score <= 1 and 0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1):
            continue
        counts[label] += 1
        if label in FLAGGED_OBJECTS:
            flags.append({"label": label, "confidence": round(score, 4),
                          "xyxyn": [round(v, 5) for v in (x1, y1, x2, y2)]})
        elif zone:
            left, top, right, bottom = zone
            if left <= (x1 + x2) / 2 <= right and top <= y2 <= bottom:
                in_zone[label] += 1
    cues = set()
    if counts["firearm"]:
        cues.add("possible_firearm")
    if SHARP_OBJECTS.intersection(counts):
        cues.add("possible_sharp_object")
    if counts["person"] and VEHICLES.intersection(counts):
        cues.add("people_and_vehicles_in_frame")
    if in_zone:
        cues.add("watch_zone_occupied")
    return dict(counts), dict(in_zone), cues, flags


class Scene:
    """A single camera session. Repetition applies to cues, never individuals."""

    def __init__(self, reports=(), zone=None):
        if not set(reports).issubset(REPORTS):
            raise ValueError("Unsupported scene report")
        if zone is not None:
            left, top, right, bottom = zone
            if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
                raise ValueError("Watch zone must be a nonempty normalized rectangle")
        self.reports = sorted(set(reports))
        self.zone = zone
        self.previous = set()

    def update(self, detections=None, *, state="available"):
        if state != "available":
            self.previous.clear()
            return {"state": state, "operator_reports": self.reports, "observations": None}
        counts, in_zone, cues, flags = observations(detections, self.zone)
        repeated = sorted(cues & self.previous)
        self.previous = cues
        return {
            "state": state,
            "operator_reports": self.reports,
            "observations": {
                "counts": counts,
                "object_flags": flags,
                "watch_zone_counts": in_zone if self.zone else None,
                "cues": sorted(cues),
                "repeated_cues": repeated,
            },
            "review_requested": bool(cues or self.reports),
        }
