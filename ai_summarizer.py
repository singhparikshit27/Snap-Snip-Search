# ai_summarizer.py

from transformers import pipeline

# Load summarization pipeline once globally
default_model = "sshleifer/distilbart-cnn-12-6"
summarizer = pipeline("summarization", model=default_model)

def summarize_text(text, max_length=130, min_length=30, model_name=None):
    """
    Summarize a given input text using Hugging Face Transformers.
    Optionally specify a different model.
    """
    if not text.strip():
        return "[⚠️ No text to summarize.]"

    # Truncate very long input
    if len(text) > 1000:
        print("[INFO] Input text too long. Truncating to first 1000 characters.")
        text = text[:1000]

    try:
        if model_name:
            custom_summarizer = pipeline("summarization", model=model_name)
            result = custom_summarizer(text, max_length=max_length, min_length=min_length, do_sample=False)
        else:
            result = summarizer(text, max_length=max_length, min_length=min_length, do_sample=False)

        summary = result[0]['summary_text'].strip()
        return summary
    except Exception as e:
        return f"[❌ ERROR] Summarization failed: {str(e)}"

# Example (for test)
if __name__ == "__main__":
    sample_text = (
        "Snap Snip Search is an AI-powered smart assistant that lets you snip parts of your screen, "
        "identify objects or text, generate captions, ask questions, and perform visual searches, "
        "all in one clean interface. The assistant supports speech, multimodal input, and summarization."
    )
    print("📝 Summary:", summarize_text(sample_text))
