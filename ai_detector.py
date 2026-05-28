# ai_detector.py

import os
from datetime import datetime
from PIL import Image
from ultralytics import YOLO

# Global model load (once only)
print("[INFO] Loading YOLOv8x model from Ultralytics...")
model = YOLO('yolov8x.pt')  # Ensure this file is in your project or in .cache
model.fuse()  # Optional: improves speed

def get_latest_snip(path='output'):
    """Returns path to the most recent snipped image."""
    files = [f for f in os.listdir(path) if f.startswith('snip_') and f.endswith('.png')]
    if not files:
        return None
    latest = max(files, key=lambda f: os.path.getctime(os.path.join(path, f)))
    return os.path.join(path, latest)

def detect_objects(image_path=None):
    """
    Runs object detection using YOLOv8x on the given image or the latest snip.
    Returns list of detected objects with labels and confidence.
    """
    if not image_path:
        image_path = get_latest_snip()
        if not image_path:
            print("❌ No snip found.")
            return []

    print(f"[DEBUG] Detecting objects in: {image_path}")
    results = model(image_path)

    detections = []
    for result in results:
        boxes = result.boxes
        for box in boxes:
            detections.append({
                "box": box.xyxy[0].tolist(),
                "label": model.names[int(box.cls[0])],
                "score": float(box.conf[0])
            })

    print(f"[INFO] Detected {len(detections)} objects.")
    return detections
