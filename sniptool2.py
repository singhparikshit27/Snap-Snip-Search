import tkinter as tk
from PIL import ImageGrab, ImageTk, Image, ImageDraw, ImageFont
import os
import io
import platform
from datetime import datetime
import pytesseract
from object_detection import detect_objects
from smart_actions import get_suggestions
from ai_tts import speak_text
from ai_summarizer import summarize_text
from ai_voicecmd import listen_command
from visual_search import search_image_on_web
import time
from mss import mss

# Optional Windows clipboard module
try:
    import win32clipboard
except ImportError:
    win32clipboard = None
    print("[WARNING] pywin32 not found. Clipboard support will be disabled.")

# --- OCR helper ---
def extract_text(image_path):
    try:
        img = Image.open(image_path)
        return pytesseract.image_to_string(img)
    except Exception as e:
        return f"[OCR Error] {e}"

class SnipTool:
    def __init__(self, master=None):
        self.master = master
        self.snip_window = None
        self.canvas = None
        self.output_dir = os.path.abspath("output")
        os.makedirs(self.output_dir, exist_ok=True)
        self.snipped_image_path = ""
        self.suggestions = []
        self.extracted_text = ""
        self.parsed_detections = []
        self.snip_complete = False
        self.preview_window = None
        self.is_snip_active = False
        self.start_x_root = self.start_y_root = None
        self.end_x_root = self.end_y_root = None
        self.rect_id = None
        self.selection_bbox = None

    def generate_unique_filename(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.output_dir, f"snip_{timestamp}.png")

    def start_snip(self, master):
        if self.is_snip_active:
            return

        self.is_snip_active = True
        self.master = master
        self.snip_window = tk.Toplevel(master)
        self.snip_window.attributes("-alpha", 0.3)
        self.snip_window.attributes("-topmost", True)
        self.snip_window.overrideredirect(True)

        screen_width = self.master.winfo_screenwidth()
        screen_height = self.master.winfo_screenheight()
        self.snip_window.geometry(f"{screen_width}x{screen_height}+0+0")

        def on_configure(event):
            self.snip_window.geometry(f"{event.width}x{event.height}+0+0")

        self.master.bind("<Configure>", on_configure)

        self.canvas = tk.Canvas(self.snip_window, bg="gray", cursor="crosshair")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<ButtonPress-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.snip_window.bind("<Escape>", self.on_escape)
        self.snip_window.protocol("WM_DELETE_WINDOW", self.on_close)

        self.snip_complete = False
        master.wait_window(self.snip_window)
        self.master.unbind("<Configure>")
        self.is_snip_active = False
        return self.snip_complete

    def on_click(self, e):
        self.start_x_root, self.start_y_root = e.x_root, e.y_root

    def on_drag(self, e):
        self.end_x_root, self.end_y_root = e.x_root, e.y_root
        self.canvas.delete("rect")
        self.canvas.create_rectangle(
            self.start_x_root - self.canvas.winfo_rootx(),
            self.start_y_root - self.canvas.winfo_rooty(),
            self.end_x_root - self.canvas.winfo_rootx(),
            self.end_y_root - self.canvas.winfo_rooty(),
            outline="red", width=2, tag="rect"
        )

    def on_release(self, e):
        self.snip_window.withdraw()
        time.sleep(0.05)
        self.capture_snip(self.start_x_root, self.start_y_root, self.end_x_root, self.end_y_root)

    def on_escape(self, e):
        print("[INFO] Snip cancelled by user.")
        if self.snip_window:
            self.snip_window.destroy()
        self.snip_complete = True

    def on_close(self):
        print("[INFO] Snip window closed without snip.")
        if self.snip_window:
            self.snip_window.destroy()
        self.snip_complete = True

    def capture_snip(self, x1, y1, x2, y2):
        try:
            left = min(x1, x2)
            top = min(y1, y2)
            right = max(x1, x2)
            bottom = max(y1, y2)
            monitor = {"top": top, "left": left, "width": right - left, "height": bottom - top}

            print(f"[DEBUG] Capture Monitor: {monitor}")

            with mss() as sct:
                sct_img = sct.grab(monitor)
                if sct_img:
                    img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                    self.snipped_image_path = self.generate_unique_filename()
                    img.save(self.snipped_image_path)
                    print(f"[💾] Snip saved at: {self.snipped_image_path}")

                    # Object Detection
                    detections = detect_objects(self.snipped_image_path)
                    if isinstance(detections, str) or not isinstance(detections, list):
                        detections = []
                        print("[WARNING] Invalid or empty detection results.")

                    self.parsed_detections = []
                    for item in detections:
                        try:
                            label = item.get('label')
                            confidence = item.get('confidence')
                            box = item.get('box')
                            if label and confidence and box:
                                self.parsed_detections.append({"label": label})
                        except Exception as e:
                            print(f"[ERROR] Detection processing error: {e}")

                    # OCR
                    self.extracted_text = extract_text(self.snipped_image_path).strip()
                    if not self.extracted_text:
                        self.extracted_text = "[No text found.]"
                    print("[📝 EXTRACTED TEXT]\n", self.extracted_text)

                    # Smart Suggestions
                    self.suggestions = get_suggestions(self.parsed_detections)
                    if self.suggestions:
                        print("[💡 SMART SUGGESTIONS]")
                        for s in self.suggestions:
                            print("➤", s)
                    else:
                        print("[INFO] No smart suggestions found.")

                    self.show_preview(img)
                    if self.snip_window:
                        self.snip_window.destroy()
                else:
                    print("[ERROR] Failed to grab screen with mss.")
                    if self.snip_window:
                        self.snip_window.deiconify()
        except Exception as e:
            print(f"[ERROR] Snip capture failed: {e}")
            if self.snip_window:
                self.snip_window.deiconify()

    def close_preview_handler(self):
        if self.preview_window:
            self.preview_window.destroy()
        self.snip_complete = True
        if self.master:
            self.master.focus_force()

    def show_preview(self, image):
        self.preview_window = tk.Toplevel(self.master)
        self.preview_window.title("📸 Snip Preview")

        image_preview = ImageTk.PhotoImage(image)
        label = tk.Label(self.preview_window, image=image_preview)
        label.image = image_preview
        label.pack()

        btn_frame = tk.Frame(self.preview_window)
        btn_frame.pack(pady=5)

        tk.Button(btn_frame, text="💾 Save Snip", command=self.save_snip).grid(row=0, column=0, padx=5)
        tk.Button(btn_frame, text="🔊 Speak Suggestions", command=self.speak_suggestions).grid(row=0, column=1, padx=5)
        tk.Button(btn_frame, text="📋 Copy to Clipboard", command=lambda: self.copy_to_clipboard(image)).grid(row=0, column=2, padx=5)
        tk.Button(btn_frame, text="🧾 Summarize Text", command=self.summarize_extracted_text).grid(row=0, column=3, padx=5)
        tk.Button(btn_frame, text="🎤 Voice Cmd", command=self.handle_voice_command).grid(row=0, column=4, padx=5)
        tk.Button(btn_frame, text="Close Preview", command=self.close_preview_handler).grid(row=1, column=2, padx=5, pady=5)

        if self.extracted_text.strip():
            text_frame = tk.Text(self.preview_window, height=10, wrap=tk.WORD)
            text_frame.insert(tk.END, self.extracted_text.strip())
            text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.preview_window.protocol("WM_DELETE_WINDOW", self.close_preview_handler)
        self.preview_window.focus_force()

    def speak_suggestions(self):
        content = []
        if self.suggestions:
            content.extend(self.suggestions)
        if self.extracted_text.strip():
            content.append("Extracted text is: " + self.extracted_text.strip())
        if content:
            speak_text(". ".join(content))
        else:
            print("[INFO] Nothing to speak.")

    def summarize_extracted_text(self):
        if not self.extracted_text.strip():
            print("[INFO] No text to summarize.")
            return
        summary = summarize_text(self.extracted_text)
        print("[📃 SUMMARY]\n", summary)
        speak_text(summary)

    def copy_to_clipboard(self, image):
        if platform.system() != "Windows" or not win32clipboard:
            print("[❌] Clipboard copy only supported on Windows with pywin32.")
            return
        try:
            output = io.BytesIO()
            image.convert("RGB").save(output, format="BMP")
            data = output.getvalue()[14:]
            output.close()

            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
            win32clipboard.CloseClipboard()
            print("[✅] Snip copied to clipboard!")
        except Exception as e:
            print(f"[❌] Clipboard copy failed: {e}")

    def save_snip(self):
        if self.snipped_image_path and os.path.exists(self.snipped_image_path):
            print(f"[💾] Snip already saved at: {self.snipped_image_path}")
        else:
            print("[❌] No snip to save.")

    def handle_voice_command(self):
        print("[🎤] Listening for voice command...")
        command = listen_command()
        print(f"[🎙️] You said: {command}")
        # Extend this with command-action mapping if desired

    def get_snip_path(self):
        return self.snipped_image_path

# Entry point for testing the module
if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    print("[INFO] Snip Tool Started. Please select a region to snip...")
    tool = SnipTool()
    tool.start_snip(root)
    print("[INFO] Snip process finished.")
