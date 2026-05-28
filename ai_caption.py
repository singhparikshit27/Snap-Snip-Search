import os
from typing import Optional
from glob import glob
from transformers import AutoProcessor, AutoModelForCausalLM
from PIL import Image
import torch

def get_latest_snip_image(folder="output") -> Optional[str]:
    """
    Returns the latest snip image file path from the output directory.
    """
    image_files = sorted(glob(os.path.join(folder, "snip_*.png")), reverse=True)
    return image_files[0] if image_files else None

def caption_image(image_path: Optional[str] = None) -> str:
    """
    Generates a caption for an image using the local Hugging Face Transformers library (GIT model).
    If image_path is None, it fetches the latest snip from the output folder.
    """
    if not image_path:
        image_path = get_latest_snip_image()
        if not image_path:
            return "❌ No snip image found. Please capture a snip first."

    try:
        # Load image
        image = Image.open(image_path).convert("RGB")

        # Load processor and model
        processor = AutoProcessor.from_pretrained("microsoft/git-base")
        model = AutoModelForCausalLM.from_pretrained("microsoft/git-base")
        model.eval()  # Set the model to evaluation mode

        # Process the image
        inputs = processor(images=image, return_tensors="pt")

        with torch.no_grad():  # Disable gradient calculations during inference
            generated_ids = model.generate(pixel_values=inputs["pixel_values"], max_length=50)

        # Decode the output
        caption = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        return f"🖼️ Caption: {caption}"

    except Exception as e:
        return f"❌ Error: {str(e)}"

if __name__ == "__main__":
    # Example usage (only if you run this file directly)
    latest_image = get_latest_snip_image()
    if latest_image:
        caption = caption_image(latest_image)
        print(caption)
    else:
        print("No snip image found in the output folder.")