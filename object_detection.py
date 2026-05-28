# object_detection.py

import cv2
from ultralytics import YOLO

# Load the YOLOv8 model
model = YOLO("yolov8x.pt")

def detect_objects(image_path):
    """
    Perform object detection on the image.

    Parameters:
    - image_path: Path to the image file.

    Returns:
    - List of dicts: [{label, confidence, box}, ...]
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError("Failed to read image.")

        results = model(img, verbose=False)
        detections = []

        for box in results[0].boxes:
            cls_id = int(box.cls.item())
            label = model.names[cls_id]
            conf = float(box.conf.item())
            xyxy = box.xyxy[0].tolist()  # [x1, y1, x2, y2]

            detections.append({
                "label": label,
                "confidence": round(conf, 3),
                "box": [round(x, 2) for x in xyxy]
            })

        print(f"[INFO] Detected {len(detections)} objects.")
        return detections

    except Exception as e:
        print(f"[ERROR] Object detection failed: {e}")
        return []

# Optional test
if __name__ == "__main__":
    image = "output/snip_20250511_145053.png"
    print(detect_objects(image))
