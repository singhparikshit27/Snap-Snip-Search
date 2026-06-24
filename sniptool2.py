import os
import io
import platform
import time
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton, QFrame,
    QGridLayout, QVBoxLayout, QTextEdit, QApplication
)
from PyQt6.QtGui import QPixmap, QPainter, QPen, QColor, QImage
from PyQt6.QtCore import Qt, QRect, QPoint, pyqtSignal, QObject

from PIL import Image
import pytesseract
from mss import mss

from object_detection import detect_objects
from smart_actions import get_suggestions
from ai_tts import speak_text
from ai_summarizer import summarize_text
from ai_voicecmd import listen_command

# Optional Windows clipboard
try:
    import win32clipboard
except ImportError:
    win32clipboard = None
    print("[WARNING] pywin32 not found. Clipboard support disabled.")


# ── OCR helper ────────────────────────────────────────────────────────────────

def extract_text(image_path: str) -> str:
    try:
        img = Image.open(image_path)
        return pytesseract.image_to_string(img)
    except Exception as e:
        return f"[OCR Error] {e}"


# ── Overlay widget (fullscreen selection) ────────────────────────────────────

class SnipOverlay(QWidget):
    """
    Transparent fullscreen overlay.
    Emits snip_done(x1, y1, x2, y2) on release, cancelled() on Escape.
    """
    snip_done = pyqtSignal(int, int, int, int)
    cancelled = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowState(Qt.WindowState.WindowFullScreen)
        self.setCursor(Qt.CursorShape.CrossCursor)

        self._origin: QPoint | None = None
        self._current: QPoint | None = None

    # ── Qt events ────────────────────────────────────────────────────────────

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.cancelled.emit()
            self.close()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._origin = event.globalPosition().toPoint()
            self._current = self._origin

    def mouseMoveEvent(self, event):
        self._current = event.globalPosition().toPoint()
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._origin:
            end = event.globalPosition().toPoint()
            x1, y1 = self._origin.x(), self._origin.y()
            x2, y2 = end.x(), end.y()
            self.snip_done.emit(
                min(x1, x2), min(y1, y2),
                max(x1, x2), max(y1, y2)
            )
            self.close()

    def paintEvent(self, event):
        painter = QPainter(self)
        # Dim overlay
        painter.fillRect(self.rect(), QColor(0, 0, 0, 80))

        if self._origin and self._current:
            rect = QRect(self._origin - self.pos(), self._current - self.pos())
            # Clear selection area
            painter.setCompositionMode(
                QPainter.CompositionMode.CompositionMode_Clear
            )
            painter.fillRect(rect.normalized(), QColor(0, 0, 0, 0))
            # Draw red border
            painter.setCompositionMode(
                QPainter.CompositionMode.CompositionMode_SourceOver
            )
            pen = QPen(QColor(255, 50, 50), 2)
            painter.setPen(pen)
            painter.drawRect(rect.normalized())


# ── Preview window ────────────────────────────────────────────────────────────

class PreviewWindow(QWidget):
    closed = pyqtSignal()

    def __init__(self, image: Image.Image, snip_tool):
        super().__init__()
        self.snip_tool = snip_tool
        self.image = image
        self.setWindowTitle("📸 Snip Preview")
        self.setWindowFlags(Qt.WindowType.Window)
        self._build(image)

    def _build(self, image: Image.Image):
        layout = QVBoxLayout(self)

        # Image preview
        qimage = self._pil_to_qimage(image)
        pixmap = QPixmap.fromImage(qimage)
        # Scale down if too large
        max_w, max_h = 800, 500
        if pixmap.width() > max_w or pixmap.height() > max_h:
            pixmap = pixmap.scaled(
                max_w, max_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        img_label = QLabel()
        img_label.setPixmap(pixmap)
        img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(img_label)

        # Buttons
        btn_grid = QGridLayout()
        buttons = [
            ("💾 Save Snip",           self.snip_tool.save_snip),
            ("🔊 Speak Suggestions",   self.snip_tool.speak_suggestions),
            ("📋 Copy to Clipboard",   lambda: self.snip_tool.copy_to_clipboard(self.image)),
            ("🧾 Summarize Text",      self.snip_tool.summarize_extracted_text),
            ("🎤 Voice Command",       self.snip_tool.handle_voice_command),
            ("✖ Close Preview",       self._close),
        ]
        for i, (label, fn) in enumerate(buttons):
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            btn_grid.addWidget(btn, i // 3, i % 3)
        layout.addLayout(btn_grid)

        # Extracted text area (only if there's content)
        if self.snip_tool.extracted_text.strip():
            sep = QFrame()
            sep.setFrameShape(QFrame.Shape.HLine)
            layout.addWidget(sep)
            text_edit = QTextEdit()
            text_edit.setPlainText(self.snip_tool.extracted_text.strip())
            text_edit.setReadOnly(True)
            text_edit.setFixedHeight(120)
            layout.addWidget(text_edit)

    def _close(self):
        self.closed.emit()
        self.close()

    def closeEvent(self, event):
        self.closed.emit()
        super().closeEvent(event)

    @staticmethod
    def _pil_to_qimage(pil_img: Image.Image) -> QImage:
        pil_img = pil_img.convert("RGB")
        data = pil_img.tobytes("raw", "RGB")
        return QImage(data, pil_img.width, pil_img.height,
                      pil_img.width * 3, QImage.Format.Format_RGB888)


# ── Main SnipTool class ───────────────────────────────────────────────────────

class SnipTool(QObject):
    """
    Drop-in replacement for the Tkinter-based SnipTool.
    Call start_snip() from any thread; it blocks until the snip is complete.
    Returns True on a successful capture, False on cancel.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.output_dir = os.path.abspath("output")
        os.makedirs(self.output_dir, exist_ok=True)

        self.snipped_image_path: str = ""
        self.extracted_text: str = ""
        self.parsed_detections: list = []
        self.suggestions: list = []

        self._overlay: SnipOverlay | None = None
        self._preview: PreviewWindow | None = None
        self._snip_complete = False
        self._success = False

    # ── Public API ────────────────────────────────────────────────────────────

    def start_snip(self, parent=None) -> bool:
        """
        Show the selection overlay and block until done.
        Returns True on a successful capture, False if cancelled.
        """
        self._snip_complete = False
        self._success = False

        self._overlay = SnipOverlay()
        self._overlay.snip_done.connect(self._on_snip_done)
        self._overlay.cancelled.connect(self._on_cancelled)
        self._overlay.show()
        self._overlay.activateWindow()

        # Block via event loop until overlay + preview both finish
        loop = QApplication.instance()
        while not self._snip_complete:
            loop.processEvents()
            time.sleep(0.01)

        return self._success

    def get_snip_path(self) -> str:
        return self.snipped_image_path

    # ── Slots ─────────────────────────────────────────────────────────────────

    def _on_cancelled(self):
        """Escape pressed — snip was cancelled, NOT successful."""
        print("[INFO] Snip cancelled by user.")
        self._success = False          # BUG 1 FIX: was True in original
        self._snip_complete = True

    def _on_snip_done(self, x1: int, y1: int, x2: int, y2: int):
        """Mouse released — capture the selected region."""
        time.sleep(0.05)  # let overlay fully hide before grabbing
        self._capture(x1, y1, x2, y2)

    def _on_preview_closed(self):
        self._snip_complete = True

    # ── Capture ───────────────────────────────────────────────────────────────

    def _capture(self, x1: int, y1: int, x2: int, y2: int):
        try:
            monitor = {
                "top": y1, "left": x1,
                "width": x2 - x1, "height": y2 - y1
            }
            print(f"[DEBUG] Capture region: {monitor}")

            with mss() as sct:
                sct_img = sct.grab(monitor)
                if not sct_img:
                    print("[ERROR] mss returned empty frame.")
                    self._success = False
                    self._snip_complete = True
                    return

                img = Image.frombytes(
                    "RGB", sct_img.size, sct_img.bgra, "raw", "BGRX"
                )
                self.snipped_image_path = self._unique_path()
                img.save(self.snipped_image_path)
                print(f"[💾] Snip saved: {self.snipped_image_path}")

                # BUG 2 FIX: mark success immediately after save,
                # not deferred to preview close
                self._success = True

                # Object detection
                self._run_detection()

                # OCR
                self.extracted_text = extract_text(self.snipped_image_path).strip()
                if not self.extracted_text:
                    self.extracted_text = "[No text found.]"
                print("[📝 OCR]\n", self.extracted_text)

                # Smart suggestions
                self.suggestions = get_suggestions(self.parsed_detections)
                if self.suggestions:
                    print("[💡 Suggestions]", *self.suggestions, sep="\n  ➤ ")
                else:
                    print("[INFO] No suggestions.")

                self._show_preview(img)

        except Exception as e:
            print(f"[ERROR] Capture failed: {e}")
            self._success = False
            self._snip_complete = True

    def _run_detection(self):
        detections = detect_objects(self.snipped_image_path)
        if not isinstance(detections, list):
            print("[WARNING] Invalid detection results.")
            self.parsed_detections = []
            return
        self.parsed_detections = []
        for item in detections:
            try:
                label = item.get("label")
                confidence = item.get("confidence")
                box = item.get("box")
                if label and confidence and box:
                    self.parsed_detections.append({"label": label})
            except Exception as e:
                print(f"[ERROR] Detection item error: {e}")

    def _show_preview(self, image: Image.Image):
        self._preview = PreviewWindow(image, self)
        self._preview.closed.connect(self._on_preview_closed)
        self._preview.show()
        self._preview.activateWindow()
        # Note: _snip_complete stays False until preview is closed,
        # but _success is already True from _capture above.

    # ── Preview button actions ────────────────────────────────────────────────

    def speak_suggestions(self):
        content = list(self.suggestions)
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
        print("[📃 Summary]\n", summary)
        speak_text(summary)

    def copy_to_clipboard(self, image: Image.Image):
        if platform.system() != "Windows" or not win32clipboard:
            print("[❌] Clipboard copy requires Windows + pywin32.")
            return
        try:
            buf = io.BytesIO()
            image.convert("RGB").save(buf, format="BMP")
            data = buf.getvalue()[14:]
            buf.close()
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
            win32clipboard.CloseClipboard()
            print("[✅] Copied to clipboard.")
        except Exception as e:
            print(f"[❌] Clipboard failed: {e}")

    def save_snip(self):
        if self.snipped_image_path and os.path.exists(self.snipped_image_path):
            print(f"[💾] Already saved at: {self.snipped_image_path}")
        else:
            print("[❌] No snip to save.")

    def handle_voice_command(self):
        print("[🎤] Listening...")
        command = listen_command()
        print(f"[🎙️] You said: {command}")

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _unique_path(self) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.output_dir, f"snip_{ts}.png")


# ── Standalone test ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    tool = SnipTool()
    success = tool.start_snip()
    print("[INFO] Snip finished. Success:", success)
    sys.exit(0)
