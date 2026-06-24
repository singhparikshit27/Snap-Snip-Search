import os
import requests
from datetime import datetime


DEFAULT_MODEL = "black-forest-labs/FLUX.1-schnell"


def generate_image(
    prompt: str,
    model_name: str = DEFAULT_MODEL,
    output_dir: str = "output"
) -> str | None:
    """
    Generates an image from a text prompt using HuggingFace's Inference Providers API.
    Saves the image with a timestamped filename and returns the path, or None on failure.
    Requires HF_API_TOKEN environment variable (free HuggingFace account token).
    """
    api_key = os.getenv("HF_API_TOKEN")
    if not api_key:
        print("[❌] HF_API_TOKEN not set. Get a free token at huggingface.co/settings/tokens")
        return None

    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(output_dir, f"generated_{timestamp}.png")

    # New HuggingFace Inference Providers endpoint (replaces api-inference.huggingface.co)
    api_url = f"https://router.huggingface.co/hf-inference/models/{model_name}"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "inputs": prompt,
        "parameters": {"num_inference_steps": 4},  # 4 steps is optimal for FLUX schnell
    }

    print(f"[INFO] Generating image: '{prompt}' using {model_name}")

    try:
        response = requests.post(api_url, headers=headers, json=payload, timeout=60)

        if response.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(response.content)
            print(f"[✅] Image saved: {output_path}")
            return output_path

        elif response.status_code == 503:
            print("[⚠️] Model is loading on HuggingFace servers. Wait 20s and retry.")

        elif response.status_code == 401:
            print("[❌] Invalid HF_API_TOKEN. Check your token at huggingface.co/settings/tokens")

        elif response.status_code == 429:
            print("[⚠️] Rate limit hit. You're on the free tier — wait a moment and retry.")

        else:
            try:
                print(f"[❌] Failed ({response.status_code}): {response.json()}")
            except Exception:
                print(f"[❌] Failed ({response.status_code}): {response.text[:200]}")

    except requests.exceptions.ConnectionError:
        print("[❌] Connection failed. Check your internet connection.")
    except requests.exceptions.Timeout:
        print("[❌] Request timed out. Model may be overloaded — try again.")
    except Exception as e:
        print(f"[❌] Unexpected error: {e}")

    return None


if __name__ == "__main__":
    result = generate_image("a futuristic city at sunset with flying cars")
    if result:
        print(f"Saved to: {result}")
