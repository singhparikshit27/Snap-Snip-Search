# ai_imagegen.py

import os
import requests
from datetime import datetime

def generate_image(prompt, model_name="stabilityai/stable-diffusion-xl-base-1.0", output_dir="output"):
    """
    Generates an image from a text prompt using Hugging Face's Inference API.
    Saves the image with timestamped filename in the output directory.
    """
    api_token = os.getenv("HF_API_TOKEN")
    if not api_token:
        raise ValueError("❌ Hugging Face API token not set. Please set the HF_API_TOKEN environment variable.")

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(output_dir, f"generated_{timestamp}.png")

    api_url = f"https://api-inference.huggingface.co/models/{model_name}"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }
    payload = {
        "inputs": prompt,
        "parameters": {"pipeline": "stable-diffusion"},
        "options": {"wait_for_model": True}
    }

    print(f"[INFO] Generating image for prompt: '{prompt}'")
    response = requests.post(api_url, headers=headers, json=payload)

    if response.status_code == 200:
        with open(output_path, "wb") as f:
            f.write(response.content)
        print(f"✅ Image saved as '{output_path}'")
        return output_path
    elif response.status_code == 503:
        print("⚠️ Model is loading. Please wait and try again.")
    else:
        try:
            print(f"❌ Failed: {response.status_code} - {response.json()}")
        except Exception:
            print(f"❌ Failed: {response.status_code} - {response.text}")

    return None

if __name__ == "__main__":
    test_prompt = "a futuristic city at sunset with flying cars"
    generate_image(test_prompt)
