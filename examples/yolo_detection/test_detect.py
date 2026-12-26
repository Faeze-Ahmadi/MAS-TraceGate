import math
from pathlib import Path
from PIL import Image
from detect import detect

image_path = Path(__file__).parent / "images" / "street.jpg"

with Image.open(image_path) as image:
    width, height = image.size

detections = detect(str(image_path))

assert isinstance(detections, list)
assert len(detections) > 0

labels = set()

for item in detections:
    assert isinstance(item, dict)
    assert {"label", "confidence", "box"} <= item.keys()

    assert isinstance(item["label"], str)
    assert item["label"].strip()

    assert isinstance(item["confidence"], float)
    assert 0 <= item["confidence"] <= 1

    box = item["box"]

    assert isinstance(box, list)
    assert len(box) == 4
    assert all(
        type(v) in (int, float) and math.isfinite(v)
        for v in box
    )

    x1, y1, x2, y2 = box

    assert 0 <= x1 < x2 <= width
    assert 0 <= y1 < y2 <= height

    labels.add(item["label"])

assert "person" in labels
assert "bus" in labels

print("All YOLO reference tests passed.")
print("Detected objects:", len(detections))
print("Detected labels:", sorted(labels))
