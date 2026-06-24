import sys
import os
import threading
from datetime import datetime

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QLineEdit, QTextEdit, QScrollArea, QFrame, QVBoxLayout,
    QHBoxLayout, QSplitter, QStackedWidget, QFileDialog
)
from PyQt6.QtGui import QColor, QTextCursor, QFont, QPixmap
from PyQt6.QtCore import Qt, pyqtSignal, QObject, QTimer

import sniptool2, ai_chat, ai_speech, ai_tts, ai_voicecmd
import ai_caption, ai_detector, ai_imagegen
import object_detection, text_extraction, smart_actions, visual_search

# ── Palette — restrained, purposeful ──────────────────────────────────────────
BG       = "#111318"   # near-black with blue undertone
SURF     = "#1a1d24"   # panel surface
SURF2    = "#21242e"   # elevated element
BORDER   = "#2c2f3a"   # subtle divider
BLUE     = "#4a7fe8"   # primary action — one blue, used sparingly
DIM      = "#5a5f72"   # muted / labels
TEXT     = "#dde0ea"   # primary text
TEXT2    = "#8890a8"   # secondary text
GREEN    = "#3a9e6f"   # success / ok
RED      = "#c0504a"   # error
AMBER    = "#b8893a"   # warning

# Section accent — used only for the left-column category dot, subtle
SEC_COLORS = {
    "vision": "#4a7fe8",
    "chat":   "#7a6ee8",
    "imggen": "#b8893a",
    "tts":    "#3a9e6f",
}

def font(size=9, bold=False, mono=False):
    f = QFont("Consolas" if mono else "Segoe UI", size)
    if bold: f.setBold(True)
    return f

class _Bridge(QObject):
    log_signal   = pyqtSignal(str, str)
    status_signal= pyqtSignal(str, str)
    image_signal = pyqtSignal(str)
    chat_signal  = pyqtSignal(str, str)

bridge = _Bridge()

def hline():
    l = QFrame(); l.setFrameShape(QFrame.Shape.HLine)
    l.setFixedHeight(1); l.setStyleSheet(f"background:{BORDER};border:none;"); return l

def make_btn(text, primary=False, small=False, danger=False):
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFont(font(8 if small else 9))
    pad = "4px 12px" if small else "8px 18px"
    if primary:
        ss = f"background:{BLUE};color:#fff;border:none;border-radius:7px;padding:{pad};"
        hover = f"background:#3d6fd4;"
    elif danger:
        ss = f"background:transparent;color:{RED};border:1px solid #3a2020;border-radius:7px;padding:{pad};"
        hover = f"background:#2a1818;"
    else:
        ss = f"background:{SURF2};color:{TEXT2};border:1px solid {BORDER};border-radius:7px;padding:{pad};"
        hover = f"background:{BORDER};color:{TEXT};"
    btn.setStyleSheet(f"QPushButton{{{ss}}}QPushButton:hover{{{hover}}}")
    return btn

def make_entry(placeholder=""):
    e = QLineEdit(); e.setPlaceholderText(placeholder); e.setFont(font(9))
    e.setStyleSheet(f"""
        QLineEdit {{
            background:{SURF2}; color:{TEXT};
            border:1px solid {BORDER}; border-radius:8px; padding:8px 12px;
        }}
        QLineEdit:focus {{ border-color:{BLUE}; }}
    """); return e

def lbl(text, size=9, color=TEXT, bold=False):
    l = QLabel(text); l.setFont(font(size, bold))
    l.setStyleSheet(f"color:{color};background:transparent;"); return l

def make_pill(text, section="vision"):
    acc = SEC_COLORS.get(section, BLUE)
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFont(font(9)); btn.setCheckable(True); btn.setFixedHeight(38)
    btn.setStyleSheet(f"""
        QPushButton {{
            background:{SURF2}; color:{TEXT2};
            border:1px solid {BORDER}; border-radius:8px;
            text-align:left; padding:0 14px;
        }}
        QPushButton:hover {{
            background:{SURF}; color:{TEXT}; border-color:{acc}44;
        }}
        QPushButton:checked {{
            background:{SURF}; color:{TEXT};
            border-left:2px solid {acc}; border-top:1px solid {BORDER};
            border-right:1px solid {BORDER}; border-bottom:1px solid {BORDER};
        }}
    """); return btn


class ChatBubble(QWidget):
    def __init__(self, speaker, message):
        super().__init__()
        is_user = speaker == "You"
        vb = QVBoxLayout(self); vb.setContentsMargins(8,2,8,2); vb.setSpacing(3)

        name = lbl("You" if is_user else "AI", 7, TEXT2, True)
        if is_user: name.setAlignment(Qt.AlignmentFlag.AlignRight)
        vb.addWidget(name)

        bubble = QLabel(message); bubble.setWordWrap(True); bubble.setFont(font(9))
        bubble.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        if is_user:
            bubble.setStyleSheet(f"background:#1c2d50;color:{TEXT};border-radius:10px;padding:9px 13px;border-bottom-right-radius:2px;")
            bubble.setAlignment(Qt.AlignmentFlag.AlignRight)
        else:
            bubble.setStyleSheet(f"background:{SURF2};color:{TEXT};border-radius:10px;padding:9px 13px;border-bottom-left-radius:2px;border:1px solid {BORDER};")

        row = QHBoxLayout(); row.setContentsMargins(0,0,0,0)
        if is_user: row.addStretch(2); row.addWidget(bubble, 5)
        else: row.addWidget(bubble, 5); row.addStretch(2)
        vb.addLayout(row)


class ModulePanel(QWidget):
    def __init__(self, title, section="vision"):
        super().__init__()
        acc = SEC_COLORS.get(section, BLUE)
        self.setStyleSheet(f"""
            ModulePanel {{
                background:{SURF}; border:1px solid {BORDER};
                border-left:2px solid {acc}; border-radius:8px; margin-top:4px;
            }}
        """)
        self.vb = QVBoxLayout(self)
        self.vb.setContentsMargins(14,12,14,12); self.vb.setSpacing(8)
        t = lbl(title, 9, TEXT, True); self.vb.addWidget(t)
        self.vb.addWidget(hline())

    def add(self, w): self.vb.addWidget(w); return w
    def add_row(self, layout): self.vb.addLayout(layout)


class SnapSnipApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.tool = sniptool2.SnipTool(self)
        self.history = None
        self._vsearch_history = []
        self._last_img_path = None

        self.setWindowTitle("Snap Snip Search — AI Toolkit")
        self.resize(1080, 680); self.setMinimumSize(880, 560)
        self.setStyleSheet(f"""
            QMainWindow,QWidget{{background:{BG};color:{TEXT};}}
            QScrollBar:vertical{{background:transparent;width:4px;border:none;}}
            QScrollBar::handle:vertical{{background:{BORDER};border-radius:2px;min-height:20px;}}
            QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{{height:0;}}
        """)
        self._build()
        bridge.log_signal.connect(self._append_log)
        bridge.status_signal.connect(self._update_status)
        bridge.image_signal.connect(self._on_image_ready)
        bridge.chat_signal.connect(self._on_chat_msg)

    def _build(self):
        root = QWidget(); self.setCentralWidget(root)
        vb = QVBoxLayout(root); vb.setContentsMargins(0,0,0,0); vb.setSpacing(0)
        vb.addWidget(self._top_bar()); vb.addWidget(hline())
        sp = QSplitter(Qt.Orientation.Horizontal)
        sp.setHandleWidth(1); sp.setStyleSheet(f"QSplitter::handle{{background:{BORDER};}}")
        sp.addWidget(self._left_panel()); sp.addWidget(self._right_panel())
        sp.setSizes([350, 730]); vb.addWidget(sp, 1)

    # ── Top bar ────────────────────────────────────────────────────────────────
    def _top_bar(self):
        bar = QWidget(); bar.setFixedHeight(52); bar.setStyleSheet(f"background:{BG};")
        row = QHBoxLayout(bar); row.setContentsMargins(20,0,16,0); row.setSpacing(0)
        row.addWidget(lbl("Snap Snip", 13, TEXT, True))
        row.addWidget(lbl("  Search", 13, DIM))
        row.addStretch()
        self._status_lbl = lbl("Ready", 8, DIM); row.addWidget(self._status_lbl)
        self._status_dot = lbl("  ●", 9, GREEN)
        row.addWidget(self._status_dot)
        q = make_btn("Quit", danger=True, small=True)
        q.clicked.connect(self.close)
        q.setContentsMargins(14,0,0,0); row.addSpacing(14); row.addWidget(q)
        return bar

    # ── Left panel ─────────────────────────────────────────────────────────────
    def _left_panel(self):
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFixedWidth(350)
        scroll.setStyleSheet(f"QScrollArea{{background:{BG};border:none;}}")
        self._left_inner = QWidget(); self._left_inner.setStyleSheet(f"background:{BG};")
        self._lvb = QVBoxLayout(self._left_inner)
        self._lvb.setContentsMargins(12,12,12,20); self._lvb.setSpacing(3)

        self._sec_lbl("Vision")
        vision = [
            ("Capture & Analyse", "vision", self._direct_capture, None),
            ("Caption Image",     "vision", self._direct_caption, None),
            ("Object Detection",  "vision", self._direct_objdetect, None),
            ("Extract Text",      "vision", self._direct_ocr, None),
            ("Smart Suggestions", "vision", self._direct_smart, None),
            ("Content Safety",    "vision", self._direct_safety, None),
            ("Visual Search",     "vision", None, self._panel_vsearch),
        ]
        for text, sec, direct, panel_fn in vision:
            p = make_pill(text, sec)
            if direct:
                p.clicked.connect(lambda chk, f=direct, pill=p: self._fire(f, pill))
            else:
                p.clicked.connect(lambda chk, fn=panel_fn, pill=p: self._toggle(fn, pill))
            self._lvb.addWidget(p)

        self._sec_lbl("Chat")
        p_chat = make_pill("Chat with AI", "chat")
        p_chat.clicked.connect(lambda chk, fn=self._panel_chat, p=p_chat: self._toggle(fn, p))
        self._lvb.addWidget(p_chat)
        p_mic = make_pill("Microphone", "chat")
        p_mic.clicked.connect(lambda chk, p=p_mic: self._fire(self._speak_chat, p))
        self._lvb.addWidget(p_mic)
        p_vc = make_pill("Voice Command", "chat")
        p_vc.clicked.connect(lambda chk, p=p_vc: self._fire(self._voice_cmd, p))
        self._lvb.addWidget(p_vc)

        self._sec_lbl("Image Generation")
        p_img = make_pill("Generate Image", "imggen")
        p_img.clicked.connect(lambda chk, fn=self._panel_imggen, p=p_img: self._toggle(fn, p))
        self._lvb.addWidget(p_img)

        self._sec_lbl("Text to Speech")
        p_tts = make_pill("Speak Text", "tts")
        p_tts.clicked.connect(lambda chk, fn=self._panel_tts, p=p_tts: self._toggle(fn, p))
        self._lvb.addWidget(p_tts)

        # Dynamic slot
        self._slot = QWidget(); self._slot.setVisible(False)
        self._slot.setStyleSheet("background:transparent;")
        self._slot_vb = QVBoxLayout(self._slot)
        self._slot_vb.setContentsMargins(0,4,0,0); self._slot_vb.setSpacing(0)
        self._lvb.addWidget(self._slot)
        self._lvb.addStretch()
        scroll.setWidget(self._left_inner); return scroll

    def _sec_lbl(self, text):
        l = QLabel(text.upper()); l.setFont(font(7, bold=True))
        l.setStyleSheet(f"color:{DIM};background:transparent;letter-spacing:1px;padding:14px 0 5px 2px;")
        self._lvb.addWidget(l)

    # ── Right panel ────────────────────────────────────────────────────────────
    def _right_panel(self):
        pane = QWidget(); pane.setStyleSheet(f"background:{SURF};")
        vb = QVBoxLayout(pane); vb.setContentsMargins(0,0,0,0); vb.setSpacing(0)
        self._stack = QStackedWidget(); self._stack.setStyleSheet(f"background:{SURF};")
        self._stack.addWidget(self._page_log())   # 0
        self._stack.addWidget(self._page_chat())  # 1
        vb.addWidget(self._stack, 1); return pane

    def _page_log(self):
        w = QWidget(); w.setStyleSheet(f"background:{SURF};")
        vb = QVBoxLayout(w); vb.setContentsMargins(0,0,0,0); vb.setSpacing(0)
        hdr = QWidget(); hdr.setFixedHeight(48); hdr.setStyleSheet(f"background:{SURF};")
        hr = QHBoxLayout(hdr); hr.setContentsMargins(20,0,16,0)
        hr.addWidget(lbl("Output", 10, TEXT, True)); hr.addStretch()
        clr = make_btn("Clear", small=True); clr.clicked.connect(self._clear_log)
        hr.addWidget(clr)
        vb.addWidget(hdr); vb.addWidget(hline())
        self.log = QTextEdit(); self.log.setReadOnly(True); self.log.setFont(font(9, mono=True))
        self.log.setStyleSheet(f"QTextEdit{{background:{SURF};color:{TEXT};border:none;padding:14px 20px;}}")
        vb.addWidget(self.log, 1); return w

    def _page_chat(self):
        w = QWidget(); w.setStyleSheet(f"background:{SURF};")
        vb = QVBoxLayout(w); vb.setContentsMargins(0,0,0,0); vb.setSpacing(0)

        # Header
        hdr = QWidget(); hdr.setFixedHeight(48); hdr.setStyleSheet(f"background:{SURF};")
        hr = QHBoxLayout(hdr); hr.setContentsMargins(20,0,16,0); hr.setSpacing(8)
        hr.addWidget(lbl("AI Chat", 10, TEXT, True)); hr.addStretch()
        self._hist_toggle = make_btn("History", small=True)
        self._hist_toggle.clicked.connect(lambda: self._hist_panel.setVisible(not self._hist_panel.isVisible()))
        hr.addWidget(self._hist_toggle)
        nc = make_btn("New Chat", small=True); nc.clicked.connect(self._new_chat); hr.addWidget(nc)
        bk = make_btn("← Back", small=True)
        bk.clicked.connect(lambda: self._stack.setCurrentIndex(0)); hr.addWidget(bk)
        vb.addWidget(hdr); vb.addWidget(hline())

        # History drawer
        self._hist_panel = QWidget(); self._hist_panel.setVisible(False)
        self._hist_panel.setStyleSheet(f"background:{BG};border-bottom:1px solid {BORDER};")
        hp = QVBoxLayout(self._hist_panel); hp.setContentsMargins(16,10,16,10); hp.setSpacing(4)
        htop = QHBoxLayout()
        htop.addWidget(lbl("Recent messages", 8, DIM, True)); htop.addStretch()
        ch = make_btn("Clear", small=True); ch.clicked.connect(self._clear_hist); htop.addWidget(ch)
        hp.addLayout(htop)
        self._hist_scroll = QScrollArea(); self._hist_scroll.setWidgetResizable(True)
        self._hist_scroll.setFixedHeight(130)
        self._hist_scroll.setStyleSheet(f"QScrollArea{{background:{BG};border:none;}}")
        self._hist_inner = QWidget(); self._hist_inner.setStyleSheet(f"background:{BG};")
        self._hist_vb = QVBoxLayout(self._hist_inner)
        self._hist_vb.setContentsMargins(0,2,0,2); self._hist_vb.setSpacing(2); self._hist_vb.addStretch()
        self._hist_scroll.setWidget(self._hist_inner); hp.addWidget(self._hist_scroll)
        vb.addWidget(self._hist_panel)

        # Bubble area
        self._chat_scroll = QScrollArea(); self._chat_scroll.setWidgetResizable(True)
        self._chat_scroll.setStyleSheet(f"QScrollArea{{background:{SURF};border:none;}}")
        self._bub_w = QWidget(); self._bub_w.setStyleSheet(f"background:{SURF};")
        self._bub_vb = QVBoxLayout(self._bub_w)
        self._bub_vb.setContentsMargins(14,14,14,14); self._bub_vb.setSpacing(4)
        self._chat_empty = lbl("Send a message to start —", 10, DIM)
        self._chat_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._bub_vb.addStretch(); self._bub_vb.addWidget(self._chat_empty); self._bub_vb.addStretch()
        self._chat_scroll.setWidget(self._bub_w); vb.addWidget(self._chat_scroll, 1)
        vb.addWidget(hline())

        # Input
        inp = QWidget(); inp.setFixedHeight(58); inp.setStyleSheet(f"background:{SURF};")
        ir = QHBoxLayout(inp); ir.setContentsMargins(14,9,14,9); ir.setSpacing(8)
        self.chat_entry = make_entry("Ask anything…")
        self.chat_entry.returnPressed.connect(self._chat)
        ir.addWidget(self.chat_entry, 1)
        s = make_btn("Send", primary=True); s.clicked.connect(self._chat); ir.addWidget(s)
        vb.addWidget(inp); return w

    # ── Panel toggle ───────────────────────────────────────────────────────────
    def _deactivate_all(self):
        for b in self._left_inner.findChildren(QPushButton):
            if b.isCheckable(): b.setChecked(False)

    def _clear_slot(self):
        while self._slot_vb.count():
            item = self._slot_vb.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        self._slot.setVisible(False)

    def _fire(self, fn, pill):
        self._deactivate_all(); self._clear_slot(); fn()
        QTimer.singleShot(1400, lambda: pill.setChecked(False) if pill else None)

    def _toggle(self, panel_fn, pill):
        was = pill.isChecked()         # PyQt6: clicked passes checked state
        self._deactivate_all(); self._clear_slot()
        if was:
            pill.setChecked(True)
            result = panel_fn()
            if result:
                self._slot_vb.addWidget(result)
                self._slot.setVisible(True)

    def _close_btn(self):
        b = make_btn("Close", small=True)
        b.clicked.connect(lambda: (self._deactivate_all(), self._clear_slot()))
        return b

    # ── Module panels ──────────────────────────────────────────────────────────
    def _panel_chat(self):
        self._stack.setCurrentIndex(1)
        self.chat_entry.setFocus()
        return None   # no left expansion needed

    def _panel_vsearch(self):
        p = ModulePanel("Visual Search", "vision")
        p.add(lbl("Capture a snip first, then search it on the web.", 8, DIM)).setWordWrap(True)
        p.add(hline())
        row = QHBoxLayout()
        sb = make_btn("Capture Snip", primary=True); sb.clicked.connect(self._snip_analyse)
        wb = make_btn("Search Web"); wb.clicked.connect(self._visual_search)
        row.addWidget(sb); row.addWidget(wb); p.add_row(row)
        # Recent searches
        if self._vsearch_history:
            p.add(hline()); p.add(lbl("Recent", 7, DIM, True))
            for path, ts in self._vsearch_history[-4:]:
                r = QWidget(); r.setStyleSheet(f"background:{SURF2};border-radius:6px;")
                rl = QHBoxLayout(r); rl.setContentsMargins(8,5,8,5)
                rl.addWidget(lbl(os.path.basename(path), 8, TEXT2)); rl.addStretch()
                rl.addWidget(lbl(ts, 7, DIM)); p.add(r)
        p.add(self._close_btn()); return p

    def _panel_imggen(self):
        p = ModulePanel("Image Generation", "imggen")
        p.add(lbl("Describe what to generate:", 8, DIM))
        self.img_entry = make_entry("A quiet mountain lake at dusk…"); p.add(self.img_entry)
        g = make_btn("Generate", primary=True); g.clicked.connect(self._gen_image); p.add(g)
        self._img_prev = QLabel(); self._img_prev.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._img_prev.setVisible(False)
        self._img_prev.setStyleSheet(f"background:{BG};border-radius:8px;border:1px solid {BORDER};")
        p.add(self._img_prev)
        self._img_save = make_btn("Save image…", small=True)
        self._img_save.setVisible(False); self._img_save.clicked.connect(self._save_img)
        p.add(self._img_save); p.add(self._close_btn()); return p

    def _panel_tts(self):
        p = ModulePanel("Text to Speech", "tts")
        p.add(lbl("Text to convert:", 8, DIM))
        self.tts_entry = make_entry("Enter text to speak…"); p.add(self.tts_entry)
        s = make_btn("Speak", primary=True); s.clicked.connect(self._tts); p.add(s)
        p.add(self._close_btn()); return p

    # ── Log ────────────────────────────────────────────────────────────────────
    TAG_C = {"section": BLUE, "ai": TEXT, "user": DIM, "ok": GREEN, "error": RED, "warn": AMBER}

    def _append_log(self, msg, tag):
        if tag == "section":
            self.log.setTextColor(QColor(BLUE)); self.log.append(f"\n  {msg}")
        else:
            self.log.setTextColor(QColor(self.TAG_C.get(tag, TEXT))); self.log.append(f"  {msg}")
        self.log.moveCursor(QTextCursor.MoveOperation.End)

    def _clear_log(self): self.log.clear()

    def _update_status(self, text, color):
        self._status_lbl.setText(text); self._status_dot.setStyleSheet(f"color:{color};")
        QTimer.singleShot(3000, lambda: (
            self._status_lbl.setText("Ready"), self._status_dot.setStyleSheet(f"color:{GREEN};")))

    # ── Chat ───────────────────────────────────────────────────────────────────
    def _on_chat_msg(self, speaker, message):
        if self._chat_empty.isVisible(): self._chat_empty.setVisible(False)
        b = ChatBubble(speaker, message)
        self._bub_vb.insertWidget(self._bub_vb.count(), b)
        ts = datetime.now().strftime("%H:%M")
        row = QWidget(); row.setStyleSheet(f"background:{SURF2};border-radius:5px;")
        rl = QHBoxLayout(row); rl.setContentsMargins(8,4,8,4)
        rl.addWidget(lbl("You" if speaker=="You" else "AI", 7, TEXT2, True))
        rl.addWidget(lbl(message[:64]+("…" if len(message)>64 else ""), 8, DIM))
        rl.addStretch(); rl.addWidget(lbl(ts, 7, DIM))
        self._hist_vb.insertWidget(self._hist_vb.count()-1, row)
        QTimer.singleShot(50, lambda: self._chat_scroll.verticalScrollBar().setValue(
            self._chat_scroll.verticalScrollBar().maximum()))

    def _new_chat(self):
        self.history = None
        while self._bub_vb.count() > 0:
            item = self._bub_vb.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        self._chat_empty.setVisible(True)
        self._bub_vb.addStretch(); self._bub_vb.addWidget(self._chat_empty); self._bub_vb.addStretch()

    def _clear_hist(self):
        while self._hist_vb.count() > 1:
            item = self._hist_vb.takeAt(0)
            if item.widget(): item.widget().deleteLater()

    # ── Image gen ──────────────────────────────────────────────────────────────
    def _on_image_ready(self, path):
        self._last_img_path = path
        if hasattr(self, '_img_prev'):
            pix = QPixmap(path)
            if not pix.isNull():
                pix = pix.scaled(290, 190, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
                self._img_prev.setPixmap(pix)
                self._img_prev.setMinimumHeight(pix.height() + 8)
                self._img_prev.setVisible(True)
            self._img_save.setVisible(True)
        self._log(f"Image saved: {path}", "ok")

    def _save_img(self):
        if not self._last_img_path: return
        dest, _ = QFileDialog.getSaveFileName(self, "Save Image", "image.png", "Images (*.png *.jpg)")
        if dest:
            import shutil; shutil.copy2(self._last_img_path, dest)

    # ── Helpers ────────────────────────────────────────────────────────────────
    def _log(self, msg, tag="ai"): bridge.log_signal.emit(msg, tag)
    def _status(self, t, c=GREEN): bridge.status_signal.emit(t, c)
    def _run(self, fn): threading.Thread(target=fn, daemon=True).start()

    # ── Backend (unchanged) ────────────────────────────────────────────────────
    def _direct_capture(self):
        self._log("── Capture & Analyse ──", "section"); self._status("Capturing…", BLUE)
        ok = self.tool.start_snip()
        p = self.tool.snipped_image_path
        self._log(f"Saved: {p}", "ok") if (ok and p) else self._log("Cancelled." if not ok else "No image.", "warn")

    def _snip_analyse(self): self._direct_capture()

    def _direct_caption(self):
        def _w():
            self._log("── Caption Image ──", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found. Capture first.", "error"); return
            c = ai_caption.caption_image(img)
            self._log(c or "Captioning failed.", "ai" if c else "error")
        self._run(_w)

    def _direct_objdetect(self):
        def _w():
            self._log("── Object Detection ──", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            for d in object_detection.detect_objects(img):
                self._log(f"  {d['label']}  {d['confidence']:.2f}", "ai")
        self._run(_w)

    def _direct_ocr(self):
        def _w():
            self._log("── Extract Text ──", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            self._log(text_extraction.extract_text(img), "ai")
        self._run(_w)

    def _direct_smart(self):
        def _w():
            self._log("── Smart Suggestions ──", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            s = smart_actions.get_suggestions(self.tool.parsed_detections)
            ([self._log(f"  {x}", "ai") for x in s]) if s else self._log("No suggestions.", "warn")
        self._run(_w)

    def _direct_safety(self):
        def _w():
            self._log("── Content Safety ──", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            for item in ai_detector.detect_objects(img):
                self._log(f"  {item['label']}  {item['score']:.2f}", "ai")
        self._run(_w)

    def _visual_search(self):
        def _w():
            self._log("── Visual Search ──", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            visual_search.search_image_on_web(img)
            self._log("Browser opened.", "ok")
            ts = datetime.now().strftime("%H:%M")
            self._vsearch_history.append((img, ts))
        self._run(_w)

    def _chat(self):
        user = self.chat_entry.text().strip()
        if not user: return
        self.chat_entry.clear(); self._stack.setCurrentIndex(1)
        def _w():
            bridge.chat_signal.emit("You", user)
            reply, self.history = ai_chat.chat_with_bot(user, self.history)
            bridge.chat_signal.emit("AI", reply)
        self._run(_w)

    def _speak_chat(self):
        def _w():
            self._log("── Microphone ──", "section")
            audio = ai_speech.record_audio()
            spoken = ai_speech.speech_to_text(audio)
            if spoken.strip():
                bridge.chat_signal.emit("You", spoken)
                self._stack.setCurrentIndex(1)
                reply, self.history = ai_chat.chat_with_bot(spoken, self.history)
                bridge.chat_signal.emit("AI", reply)
            else: self._log("No speech detected.", "warn")
        self._run(_w)

    def _voice_cmd(self):
        def _w():
            self._log("── Voice Command ──", "section")
            spoken = ai_voicecmd.listen_command()
            if spoken.strip():
                bridge.chat_signal.emit("You", spoken)
                self._stack.setCurrentIndex(1)
                reply, self.history = ai_chat.chat_with_bot(spoken, self.history)
                bridge.chat_signal.emit("AI", reply)
            else: self._log("Could not detect voice.", "warn")
        self._run(_w)

    def _gen_image(self):
        prompt = self.img_entry.text().strip()
        if not prompt: return
        def _w():
            self._log(f"Generating: {prompt}", "section")
            path = ai_imagegen.generate_image(prompt)
            bridge.image_signal.emit(path) if path else self._log("Generation failed.", "error")
        self._run(_w)

    def _tts(self):
        text = self.tts_entry.text().strip()
        if not text: return
        def _w():
            self._log(f"Speaking: {text}", "section"); ai_tts.speak_text(text)
        self._run(_w)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = SnapSnipApp()
    window.show()
    sys.exit(app.exec())
