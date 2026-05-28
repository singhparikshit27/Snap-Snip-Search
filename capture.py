# capture.py

from PIL import ImageGrab

def save_screenshot_region(x1, y1, x2, y2, out_path="snipped_image.png"):
    """
    Capture a region of the screen and save it to disk.

    Parameters:
    - x1, y1: Top‑left corner of the region.
    - x2, y2: Bottom‑right corner of the region.
    - out_path: File path where the screenshot will be saved.

    Returns:
    - The output file path if successful, or None if an error occurred.
    """
    try:
        # Capture the specified screen region
        img = ImageGrab.grab(bbox=(x1, y1, x2, y2))
        
        # Save the captured image
        img.save(out_path)
        print(f"[DEBUG] Screenshot saved at {out_path}")
        return out_path

    except Exception as e:
        # Log and return None on failure
        print(f"[ERROR] Failed to save screenshot: {e}")
        return None
