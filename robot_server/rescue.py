"""Frame-local visual cues. Never assign an identity or infer medical status."""

from collections import Counter

PERSON = 0
BAGS = {24: "backpack", 26: "handbag", 28: "suitcase"}


def _color(region):
    import cv2

    if not region.size:
        return "unknown"
    # Fixed work per region even at the detail camera setting.
    sample = cv2.resize(region, (8, 8), interpolation=cv2.INTER_AREA)
    votes = Counter()
    for h, s, v in cv2.cvtColor(sample, cv2.COLOR_BGR2HSV).reshape(-1, 3).tolist():
        if v < 48:
            name = "black"
        elif s < 43:
            name = "white" if v > 200 else "gray"
        elif h < 9 or h >= 172:
            name = "red"
        elif h < 22:
            name = "brown" if v < 150 else "orange"
        elif h < 35:
            name = "yellow"
        elif h < 83:
            name = "green"
        elif h < 98:
            name = "teal"
        elif h < 132:
            name = "blue"
        elif h < 155:
            name = "purple"
        else:
            name = "pink"
        votes[name] += 1
    color, count = votes.most_common(1)[0]
    return color if count >= 36 else "unknown"


def describe(frame, boxes, include_bags=False):
    """Return only person boxes, numbered left to right within this frame."""
    height, width = frame.shape[:2]
    people, bags = [], []
    for box in boxes:
        cls = int(box.cls[0])
        if cls != PERSON and not (include_bags and cls in BAGS):
            continue
        x1, y1, x2, y2 = (
            min(limit, max(0, round(float(value))))
            for value, limit in zip(box.xyxy[0].tolist(), (width, height, width, height))
        )
        if x2 <= x1 or y2 <= y1:
            continue
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        if cls != PERSON:
            bags.append((cx, cy, BAGS[cls]))
            continue
        w, h = x2 - x1, y2 - y1
        clipped = x1 <= 1 or y1 <= 1 or x2 >= width - 1 or y2 >= height - 1
        upper = lower = "unknown"
        # These patches approximate clothing only on upright, sufficiently large boxes.
        if w >= 20 and h >= max(60, 1.4 * w) and y1 > 1 and y2 < height - 1:
            strip = frame[y1:y2, x1 + w // 4:x2 - w // 4]
            upper = _color(strip[h * 26 // 100:h // 2])
            lower = _color(strip[h * 60 // 100:h * 82 // 100])
        people.append(dict(
            label="person", confidence=round(float(box.conf[0]), 3),
            x1=x1, y1=y1, x2=x2, y2=y2,
            position=("left", "center", "right")[int(cx * 3 / width)],
            upper_color=upper, lower_color=lower, frame_edge=clipped, nearby_bags=[],
        ))
    people.sort(key=lambda p: p["x1"] + p["x2"])
    for number, person in enumerate(people, 1):
        person["number"] = number
    for x, y, name in bags:
        matches = [p for p in people if p["x1"] <= x <= p["x2"] and p["y1"] <= y <= p["y2"]]
        if len(matches) == 1 and name not in matches[0]["nearby_bags"]:
            matches[0]["nearby_bags"].append(name)
    return people
