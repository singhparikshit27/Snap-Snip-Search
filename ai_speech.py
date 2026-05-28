# ai_speech.py

import whisper
import sounddevice as sd
import scipy.io.wavfile
import numpy as np
import os
from datetime import datetime

# Load Whisper base English model once
model = whisper.load_model("base.en")

def record_audio(duration=5, output_dir="output"):
    """
    Records audio using sounddevice and saves as a WAV file with timestamp.
    """
    fs = 44100  # Sampling frequency
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(output_dir, f"audio_{timestamp}.wav")

    print(f"[INFO] Recording for {duration} seconds...")
    try:
        audio = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
        sd.wait()
        scipy.io.wavfile.write(filename, fs, audio)
        print(f"✅ Audio saved as '{filename}'")
        return filename
    except Exception as e:
        print(f"❌ Recording failed: {e}")
        return None

def speech_to_text(audio_path):
    """
    Transcribes audio using Whisper with English language forced.
    """
    if not audio_path or not os.path.exists(audio_path):
        print(f"❌ File not found: {audio_path}")
        return ""

    print(f"[INFO] Transcribing audio: {audio_path}")
    try:
        result = model.transcribe(audio_path, language="en")
        text = result.get("text", "").strip()
        print(f"🗣️ Transcription: {text}")
        return text
    except Exception as e:
        print(f"❌ Transcription failed: {e}")
        return ""

if __name__ == "__main__":
    audio_file = record_audio(duration=5)
    if audio_file:
        transcription = speech_to_text(audio_file)
        print("📝 Final Text:", transcription)
