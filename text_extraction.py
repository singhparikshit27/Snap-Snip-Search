# text_extraction.py
import pytesseract
from PIL import Image, ImageOps
import os

# Optional: use environment variable if preferred
pytesseract.pytesseract.tesseract_cmd = os.getenv("TESSERACT_CMD", r"D:\Tesseract\tesseract.exe")

def extract_text(image_path):
    """Run OCR on the image and return the extracted text."""
    try:
        img = Image.open(image_path)
        img = ImageOps.grayscale(img)  # Convert to grayscale
        text = pytesseract.image_to_string(img)
        return text.strip()
    except FileNotFoundError:
        return "[ERROR] Image file not found."
    except Exception as e:
        return f"[ERROR] OCR failed: {e}"
