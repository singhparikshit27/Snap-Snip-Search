import os
import threading
import tkinter as tk
from tkinter import scrolledtext

# Project modules (backend untouched)
import sniptool2
import ai_chat
import ai_speech
import ai_tts
import ai_voicecmd
import ai_caption
import ai_detector
import ai_imagegen
import object_detection
import text_extraction
import smart_actions
import visual_search

# ── Palette ───────────────────────────────────────────────────────────────────
BG       = "#111214"   # near-black
SURFACE  = "#1c1d20"   # card / panel
BORDER   = "#2a2b2f"   # subtle border
ACCENT   = "#5b8dee"   # single calm blue accent
DIM      = "#555860"   # muted text
TEXT     = "#e8e9ec"   # primary text
SUCCESS  = "#4caf7d"
ERROR    = "#e05c5c"
WARNING  = "#c9a84c"

# ── Typography ────────────────────────────────────────────────────────────────
F_TITLE  = ("Segoe UI", 13, "bold")
F_LABEL  = ("Segoe UI", 9,  "bold")
F_BODY   = ("Segoe UI", 9)
F_MONO   = ("Consolas", 9)
F_SMALL  = ("Segoe UI", 8)


class SnapSnipApp:
    def __init__(self, root: tk.Tk):
        self.root    = root
        self.tool    = sniptool2.SnipTool(root)
        self.history = None

        root.title("Snap Snip Search  —  AI Toolkit")
        root.geometry("980x660")
        root.minsize(820, 560)
        root.configure(bg=BG)
        root.resizable(True, True)

        self._build()

    # ── Layout ────────────────────────────────────────────────────────────────
    def _build(self):
        # Top bar
        bar = tk.Frame(self.root, bg=BG, height=52)
        bar.pack(fill="x", padx=0, pady=0)
        bar.pack_propagate(False)

        tk.Label(bar, text="Snap Snip", font=F_TITLE,
                 fg=TEXT, bg=BG).pack(side="left", padx=22, pady=14)
        tk.Label(bar, text="AI Toolkit", font=("Segoe UI", 10),
                 fg=DIM, bg=BG).pack(side="left")

        self._status_dot = tk.Label(bar, text="", width=2, height=1,
                                    bg=SUCCESS, relief="flat")
        self._status_dot.pack(side="right", padx=(0, 8))
        self._status_lbl = tk.Label(bar, text="Ready", font=F_SMALL,
                                    fg=DIM, bg=BG)
        self._status_lbl.pack(side="right")

        # Separator
        tk.Frame(self.root, bg=BORDER, height=1).pack(fill="x")

        # Body
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True)

        self._left(body)

        tk.Frame(body, bg=BORDER, width=1).pack(side="left", fill="y")

        self._right(body)

    def _left(self, parent):
        pane = tk.Frame(parent, bg=BG, width=340)
        pane.pack(side="left", fill="y")
        pane.pack_propagate(False)

        # Scrollable inner canvas
        canvas = tk.Canvas(pane, bg=BG, bd=0,
                           highlightthickness=0, width=340)
        sb = tk.Scrollbar(pane, orient="vertical",
                          command=canvas.yview, width=6)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=BG)
        win = canvas.create_window((0, 0), window=inner,
                                   anchor="nw", width=330)

        def _resize(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        inner.bind("<Configure>", _resize)
        canvas.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(-1*(e.delta//120), "units"))

        # ── Section: Vision ───────────────────────────────────────────────────
        self._head(inner, "Vision")

        vision_btns = [
            ("Capture & Analyse",  self._snip_analyse),
            ("Caption Image",      self._caption),
            ("Object Detection",   self._obj_detect),
            ("Extract Text",       self._ocr),
            ("Smart Suggestions",  self._smart),
            ("Content Safety",     self._detect_nsfw),
            ("Visual Search",      self._visual_search),
        ]
        grid = tk.Frame(inner, bg=BG)
        grid.pack(fill="x", padx=16, pady=(4, 8))
        for i, (label, cmd) in enumerate(vision_btns):
            b = self._btn(grid, label, cmd)
            b.grid(row=i//2, column=i%2, padx=3, pady=3, sticky="ew")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        # ── Section: Chat ─────────────────────────────────────────────────────
        self._head(inner, "Chat")

        chat_f = tk.Frame(inner, bg=BG)
        chat_f.pack(fill="x", padx=16, pady=(4, 4))
        self.chat_entry = self._entry(chat_f, "Ask anything…")
        self.chat_entry.pack(side="left", fill="x", expand=True, ipady=7)
        self.chat_entry.bind("<Return>", lambda e: self._chat())
        self._btn(chat_f, "Send", self._chat,
                  accent=True).pack(side="right", padx=(6, 0))

        voice_f = tk.Frame(inner, bg=BG)
        voice_f.pack(fill="x", padx=16, pady=(0, 8))
        self._btn(voice_f, "Microphone",  self._speak_chat).pack(
            side="left", fill="x", expand=True, padx=(0, 3))
        self._btn(voice_f, "Voice Command", self._voice_cmd).pack(
            side="left", fill="x", expand=True)

        # ── Section: Image ────────────────────────────────────────────────────
        self._head(inner, "Image Generation")

        img_f = tk.Frame(inner, bg=BG)
        img_f.pack(fill="x", padx=16, pady=(4, 8))
        self.img_entry = self._entry(img_f, "Describe an image…")
        self.img_entry.pack(side="left", fill="x", expand=True, ipady=7)
        self._btn(img_f, "Generate", self._gen_image,
                  accent=True).pack(side="right", padx=(6, 0))

        # ── Section: Speech ───────────────────────────────────────────────────
        self._head(inner, "Text to Speech")

        tts_f = tk.Frame(inner, bg=BG)
        tts_f.pack(fill="x", padx=16, pady=(4, 16))
        self.tts_entry = self._entry(tts_f, "Enter text to speak…")
        self.tts_entry.pack(side="left", fill="x", expand=True, ipady=7)
        self._btn(tts_f, "Speak", self._tts,
                  accent=True).pack(side="right", padx=(6, 0))

    def _right(self, parent):
        pane = tk.Frame(parent, bg=SURFACE)
        pane.pack(side="left", fill="both", expand=True)

        # Log header
        log_hdr = tk.Frame(pane, bg=SURFACE)
        log_hdr.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(log_hdr, text="Output", font=F_LABEL,
                 fg=TEXT, bg=SURFACE).pack(side="left")
        self._btn(log_hdr, "Clear", self._clear_log,
                  small=True).pack(side="right")

        tk.Frame(pane, bg=BORDER, height=1).pack(fill="x", padx=16)

        self.log = scrolledtext.ScrolledText(
            pane, bg=SURFACE, fg=TEXT, font=F_MONO,
            bd=0, relief="flat", wrap="word",
            selectbackground=ACCENT, insertbackground=TEXT,
            padx=16, pady=12
        )
        self.log.pack(fill="both", expand=True)
        self.log.configure(state="disabled")

        self.log.tag_config("section", foreground=ACCENT)
        self.log.tag_config("ai",      foreground=TEXT)
        self.log.tag_config("user",    foreground=DIM)
        self.log.tag_config("ok",      foreground=SUCCESS)
        self.log.tag_config("error",   foreground=ERROR)
        self.log.tag_config("warn",    foreground=WARNING)

        # Bottom bar
        tk.Frame(pane, bg=BORDER, height=1).pack(fill="x")
        bot = tk.Frame(pane, bg=SURFACE, height=42)
        bot.pack(fill="x")
        bot.pack_propagate(False)
        self._btn(bot, "Quit", self.root.destroy,
                  danger=True).pack(side="right", padx=14, pady=8)

    # ── Widget factory ────────────────────────────────────────────────────────
    def _head(self, parent, text):
        f = tk.Frame(parent, bg=BG)
        f.pack(fill="x", padx=16, pady=(14, 2))
        tk.Label(f, text=text.upper(), font=("Segoe UI", 7, "bold"),
                 fg=DIM, bg=BG).pack(side="left")
        tk.Frame(f, bg=BORDER, height=1).pack(
            side="left", fill="x", expand=True, padx=(8, 0))

    def _entry(self, parent, placeholder=""):
        e = tk.Entry(parent, bg=BORDER, fg=TEXT,
                     insertbackground=TEXT, relief="flat",
                     font=F_BODY, bd=0)
        if placeholder:
            e.insert(0, placeholder)
            e.config(fg=DIM)
            def _focus_in(ev, w=e, ph=placeholder):
                if w.get() == ph:
                    w.delete(0, "end")
                    w.config(fg=TEXT)
            def _focus_out(ev, w=e, ph=placeholder):
                if not w.get():
                    w.insert(0, ph)
                    w.config(fg=DIM)
            e.bind("<FocusIn>",  _focus_in)
            e.bind("<FocusOut>", _focus_out)
        return e

    def _btn(self, parent, text, cmd,
             accent=False, danger=False, small=False):
        if accent:
            bg, fg, hover_bg = ACCENT, "#ffffff", "#7aaaf5"
        elif danger:
            bg, fg, hover_bg = "#2a1f1f", ERROR, "#3a2222"
        else:
            bg, fg, hover_bg = BORDER, TEXT, "#3a3b40"

        pad = (6, 3) if small else (12, 6)
        fnt = F_SMALL if small else F_BODY

        b = tk.Button(
            parent, text=text, command=cmd,
            bg=bg, fg=fg, font=fnt,
            bd=0, relief="flat", cursor="hand2",
            activebackground=hover_bg, activeforeground=fg,
            padx=pad[0], pady=pad[1]
        )
        b.bind("<Enter>", lambda e: b.config(bg=hover_bg))
        b.bind("<Leave>", lambda e: b.config(bg=bg))
        return b

    # ── Logging ───────────────────────────────────────────────────────────────
    def _log(self, msg, tag="ai"):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n", tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def _set_status(self, text, color=SUCCESS):
        self._status_lbl.config(text=text, fg=DIM)
        self._status_dot.config(bg=color)
        self.root.after(3000, lambda: (
            self._status_lbl.config(text="Ready"),
            self._status_dot.config(bg=SUCCESS)
        ))

    def _run(self, fn):
        threading.Thread(target=fn, daemon=True).start()

    # ── Backend wiring ────────────────────────────────────────────────────────
    def _snip_analyse(self):
        def _w():
            self._log("Capture & Analyse", "section")
            self._set_status("Capturing…", ACCENT)
            if self.tool.start_snip(self.root):
                p = self.tool.snipped_image_path
                self._log(f"Saved  {p}", "ok") if p else self._log("No image captured.", "warn")
            else:
                self._log("Cancelled.", "warn")
        self._run(_w)

    def _caption(self):
        def _w():
            self._log("Caption Image", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found. Capture first.", "error"); return
            c = ai_caption.caption_image(img)
            self._log(c if c else "Captioning failed.", "ai" if c else "error")
        self._run(_w)

    def _obj_detect(self):
        def _w():
            self._log("Object Detection", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            for d in object_detection.detect_objects(img):
                self._log(f"  {d['label']}  {d['confidence']:.2f}", "ai")
        self._run(_w)

    def _ocr(self):
        def _w():
            self._log("Extract Text", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            self._log(text_extraction.extract_text(img), "ai")
        self._run(_w)

    def _smart(self):
        def _w():
            self._log("Smart Suggestions", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            s = smart_actions.get_suggestions(self.tool.parsed_detections)
            [self._log(f"  {x}", "ai") for x in s] if s else self._log("No suggestions.", "warn")
        self._run(_w)

    def _detect_nsfw(self):
        def _w():
            self._log("Content Safety", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            for item in ai_detector.detect_objects(img):
                self._log(f"  {item['label']}  {item['score']:.2f}", "ai")
        self._run(_w)

    def _visual_search(self):
        def _w():
            self._log("Visual Search", "section")
            img = self.tool.get_snip_path()
            if not img: self._log("No snip found.", "error"); return
            visual_search.search_image_on_web(img)
            self._log("Browser opened.", "ok")
        self._run(_w)

    def _chat(self):
        user = self.chat_entry.get().strip()
        if not user or user == "Ask anything…": return
        self.chat_entry.delete(0, "end")
        def _w():
            self._log(f"  You  {user}", "user")
            reply, self.history = ai_chat.chat_with_bot(user, self.history)
            self._log(f"  AI   {reply}", "ai")
        self._run(_w)

    def _speak_chat(self):
        def _w():
            self._log("Microphone — listening", "section")
            audio  = ai_speech.record_audio()
            spoken = ai_speech.speech_to_text(audio)
            if spoken.strip():
                self._log(f"  You  {spoken}", "user")
                reply, self.history = ai_chat.chat_with_bot(spoken, self.history)
                self._log(f"  AI   {reply}", "ai")
            else:
                self._log("No speech detected.", "warn")
        self._run(_w)

    def _voice_cmd(self):
        def _w():
            self._log("Voice Command — listening", "section")
            spoken = ai_voicecmd.listen_command()
            if spoken.strip():
                self._log(f"  You  {spoken}", "user")
                reply, self.history = ai_chat.chat_with_bot(spoken, self.history)
                self._log(f"  AI   {reply}", "ai")
            else:
                self._log("Could not detect voice.", "warn")
        self._run(_w)

    def _gen_image(self):
        prompt = self.img_entry.get().strip()
        if not prompt or prompt == "Describe an image…": return
        def _w():
            self._log(f"Generating  \"{prompt}\"", "section")
            path = ai_imagegen.generate_image(prompt)
            self._log(f"Saved  {path}", "ok") if path else self._log("Generation failed.", "error")
        self._run(_w)

    def _tts(self):
        text = self.tts_entry.get().strip()
        if not text or text == "Enter text to speak…": return
        def _w():
            self._log(f"Speaking  \"{text}\"", "section")
            ai_tts.speak_text(text)
        self._run(_w)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    app = SnapSnipApp(root)
    root.deiconify()
    root.mainloop()