import os
import glob
import tkinter as tk  # Import tkinter in main.py

# Project modules
import sniptool2  # Snipping tool GUI
import ai_chat  # Together.ai–based chatbot
import ai_speech  # Speech-to-text module (OpenAI Whisper)
import ai_tts  # AI text-to-speech
import ai_voicecmd  # Voice command input
import ai_caption  # AI-based image captioning
import ai_detector  # NSFW / inappropriate content detection
import ai_imagegen  # Stable Diffusion image generation
import object_detection  # Object detection module
import text_extraction  # OCR module (text from images)
import smart_actions  # AI smart suggestions
import visual_search  # Search snip image on web

# Get the latest saved snip (consider using the SnipTool's method instead)
def get_latest_snip():
    snip_dir = os.path.join("outputs")
    snips = sorted(
        glob.glob(os.path.join(snip_dir, "snip_*.png")),
        key=os.path.getmtime,
        reverse=True
    )
    return snips[0] if snips else None

# Main loop
def main():
    print("==== Welcome to Snap Snip AI Toolkit ====")
    history = None  # Chat context
    root = tk.Tk() # Create the main Tk instance
    root.withdraw() # Hide the main window
    tool = sniptool2.SnipTool(root)  # Pass the root window to SnipTool

    while True:
        print("\nOptions:")
        print(" 1. Snip and Analyze")
        print(" 2. Chat with AI")
        print(" 3. Generate Image from Text")
        print(" 4. Speak Instead of Typing")
        print(" 5. Exit")
        print(" 6. Caption Snipped Image")
        print(" 7. Run Object Detection on Snip")
        print(" 8. Extract Text from Snip (OCR)")
        print(" 9. Smart Suggestions from Snip")
        print("10. Detect Inappropriate Content")
        print("11. Speak a Given Text with AI Voice")
        print("12. Voice Command to Ask AI")
        print("13. Visual Search with Snip (Google Lens)")

        choice = input("Enter choice: ").strip()
        print()

        if choice == '1':
            print("[MAIN] Option 1 chosen: Snip and Analyze")
            if tool.start_snip(root):
                print("[MAIN] Snip completed.")
                if tool.snipped_image_path:
                    print(f"[MAIN] Snipped image saved at: {tool.snipped_image_path}")
                    # Object detection is now done within sniptool2.capture_snip
                    # Suggestions and preview are also handled there.
                else:
                    print("[MAIN] No image was snipped.")
            else:
                print("[MAIN] Snip was cancelled or failed.")

        elif choice == '2':
            user_input = input("You: ")
            reply, history = ai_chat.chat_with_bot(user_input, history)
            print("AI:", reply)

        elif choice == '3':
            prompt = input("Enter prompt for image generation: ")
            path = ai_imagegen.generate_image(prompt)
            print(f"✅ Generated image saved at: {path}" if path else "❌ Image generation failed.")

        elif choice == '4':
            print("🎤 Speak now…")
            audio_file = ai_speech.record_audio()
            spoken = ai_speech.speech_to_text(audio_file)
            print("You said:", spoken)
            if spoken.strip():
                reply, history = ai_chat.chat_with_bot(spoken, history)
                print("AI:", reply)
            else:
                print("[WARN] No speech detected.")

        elif choice == '5':
            print("👋 Goodbye!")
            root.destroy()
            break

        elif choice == '6':
            img_path = tool.get_snip_path()
            if img_path:
                caption = ai_caption.caption_image(img_path)
                print(f"🖼️ Caption: {caption}" if caption else "❌ Captioning failed.")
            else:
                print("❌ No snip found. Please use option 1 first.")

        elif choice == '7':
            img_path = tool.get_snip_path()
            if img_path:
                detections = object_detection.detect_objects(img_path)
                for obj in detections:
                    print(f"🔍 {obj['label']} – {obj['confidence']:.2f}")
            else:
                print("❌ No snip found. Please use option 1 first.")

        elif choice == '8':
            img_path = tool.get_snip_path()
            if img_path:
                text = text_extraction.extract_text(img_path)
                print(f"📄 Extracted Text:\n{text}")
            else:
                print("❌ No snip found. Please use option 1 first.")

        elif choice == '9':
            img_path = tool.get_snip_path()
            if img_path:
                suggestions = smart_actions.get_suggestions(tool.parsed_detections)
                if suggestions:
                    print("💡 Smart Suggestions:")
                    for s in suggestions:
                        print("➤", s)
                else:
                    print("🤷 No suggestions found.")
            else:
                print("❌ No snip found. Please use option 1 first.")

        elif choice == '10':
            img_path = tool.get_snip_path()
            if img_path:
                result = ai_detector.detect_objects(img_path)
                print("🔒 Content Analysis:")
                for item in result:
                    print(f"- {item['label']} ({item['score']:.2f})")
            else:
                print("❌ No snip found. Please use option 1 first.")

        elif choice == '11':
            text = input("Enter text to speak: ")
            if text.strip():
                ai_tts.speak_text(text)
            else:
                print("❌ No text entered.")

        elif choice == '12':
            print("🎤 Voice command – speak now…")
            spoken = ai_voicecmd.listen_command()
            print("You said:", spoken)
            if spoken.strip():
                reply, history = ai_chat.chat_with_bot(spoken, history)
                print("AI:", reply)
            else:
                print("[WARN] Couldn’t detect clear voice input.")

        elif choice == '13':
            img_path = tool.get_snip_path()
            if img_path:
                print("🌐 Searching image online...")
                visual_search.search_image_on_web(img_path)
            else:
                print("❌ No snip found. Please use option 1 first.")

        else:
            print("❌ Invalid choice. Please enter a number from 1–13.")

if __name__ == "__main__":
    main()