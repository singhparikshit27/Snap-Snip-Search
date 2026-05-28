# ai_tts.py

import pyttsx3

# Initialize engine once
engine = pyttsx3.init()
engine.setProperty('rate', 150)   # Speed
engine.setProperty('volume', 0.9) # Volume

# Optional: Set voice (male/female or index)
def set_voice(gender="female"):
    voices = engine.getProperty('voices')
    selected = None
    if gender == "female":
        for v in voices:
            if "female" in v.name.lower():
                selected = v.id
                break
    elif gender == "male":
        for v in voices:
            if "male" in v.name.lower():
                selected = v.id
                break
    if selected:
        engine.setProperty('voice', selected)

def speak_text(text, gender="female"):
    if not text.strip():
        print("[TTS] ⚠️ No text to speak.")
        return
    try:
        set_voice(gender)
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"[TTS ERROR] {e}")

# Example usage
if __name__ == "__main__":
    speak_text("Hello from Snap Snip Search!", gender="female")
