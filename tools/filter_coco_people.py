"""Filter the Ultralytics coco2017labels.zip detection archive, without images."""

import argparse
import math
import re
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def people_only(data):
    rows = []
    for line in data.splitlines():
        if not line.strip():
            continue
        category, *coords = line.split()
        if len(coords) != 4 or not 0 <= int(category) < 80:
            raise ValueError("Expected COCO detection labels in YOLO xywh format")
        if int(category) == 0:
            if not all(math.isfinite(float(v)) and 0 <= float(v) <= 1 for v in coords):
                raise ValueError("Expected normalized coordinates")
            rows.append("0 " + " ".join(coords) + "\n")
    return "".join(rows)


def convert(source, destination):
    counts = Counter()
    with ZipFile(source) as src, ZipFile(destination, "x", compression=ZIP_DEFLATED) as dst:
        for entry in src.infolist():
            match = re.fullmatch(r"(?:coco/)?labels/(train2017|val2017)/([0-9]+\.txt)", entry.filename)
            if not match:
                continue
            split, name = match.groups()
            labels = people_only(src.read(entry).decode("ascii"))
            # Keep empty labels as background examples. No second class is introduced.
            dst.writestr(f"labels/{split}/{name}", labels)
            counts[split + "_files"] += 1
            counts[split + "_positive"] += int(bool(labels))
            counts[split + "_boxes"] += labels.count("\n")
        if not all(counts[s + "_boxes"] for s in ("train2017", "val2017")):
            raise ValueError("Missing train2017 or val2017 person annotations")
        dst.writestr("people.yaml", "train: images/train2017\nval: images/val2017\nnames:\n  0: person\n")
    return dict(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(convert(args.source, args.destination))
