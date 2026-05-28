# ai_voicecmd.py

import speech_recognition as sr

def listen_command(timeout=5, phrase_time_limit=5, keywords=None):
    """
    Listens for a voice command and returns it.
    Optionally filters by keywords (list of strings).
    """
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("[🎙️] Listening for a command...")
        r.adjust_for_ambient_noise(source)
        try:
            audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            command = r.recognize_google(audio).lower()
            print("[🗣️] You said:", command)

            if keywords:
                if any(k in command for k in keywords):
                    return {"success": True, "command": command}
                else:
                    print("[⚠️] No matching keyword found.")
                    return {"success": False, "command": command}

            return {"success": True, "command": command}

        except sr.WaitTimeoutError:
            print("[⏰] Listening timed out.")
        except sr.UnknownValueError:
            print("[🤷] Could not understand audio.")
        except Exception as e:
            print("[❌] Voice recognition failed:", e)

    return {"success": False, "command": None}

# Test example
if __name__ == "__main__":
    result = listen_command(keywords=["search", "summarize", "caption"])
    print("[Result]", result)
