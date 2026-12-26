import os
from ultralytics import YOLO

# Load the YOLOv8 model once at module import time for efficiency.
# Using the small pretrained weights yolov8n.pt which are bundled with ultralytics.
# The model will run on CPU as required.
_model = None

def _get_model():
    global _model
    if _model is None:
        # Ensure the weights file is available; YOLO will download it if missing.
        _model = YOLO('yolov8n.pt')
    return _model

def detect(image_path: str):
    """Detect objects in an image using YOLOv8.

    Parameters
    ----------
    image_path: str
        Path to the image file.

    Returns
    -------
    list[dict]
        A list of detection dictionaries. Each dictionary contains:
        - ``label`` (str): class name of the detected object.
        - ``confidence`` (float): confidence score between 0 and 1.
        - ``box`` (list[float]): bounding box in pixel coordinates
          ``[x1, y1, x2, y2]`` where (x1, y1) is the top‑left corner and
          (x2, y2) is the bottom‑right corner.
    """
    # Load model (cached after first call)
    model = _get_model()

    # Perform inference; force CPU device.
    # ``model`` returns a list of Results, one per image (here only one).
    results = model(image_path, device='cpu')

    detections = []
    for result in results:
        # ``result.boxes`` holds the bounding boxes, confidences and class ids.
        boxes = result.boxes
        if boxes is None or len(boxes) == 0:
            continue
        # ``boxes.xyxy`` is a tensor of shape (N, 4) with coordinates.
        # ``boxes.conf`` is a tensor of shape (N,) with confidence scores.
        # ``boxes.cls`` is a tensor of shape (N,) with class indices.
        xyxy_tensor = boxes.xyxy
        conf_tensor = boxes.conf
        cls_tensor = boxes.cls
        # ``result.names`` maps class index to label string.
        names = result.names
        for i in range(len(xyxy_tensor)):
            xyxy = xyxy_tensor[i].tolist()  # list of 4 floats
            confidence = float(conf_tensor[i].item())
            cls_id = int(cls_tensor[i].item())
            label = names.get(cls_id, str(cls_id))
            detections.append({
                "label": label,
                "confidence": confidence,
                "box": xyxy,
            })
    return detections
