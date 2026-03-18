"""Tkinter overlay window with click-through support."""

import ctypes
import queue
import tkinter as tk
from tkinter import font as tkfont

# Win32 constants for click-through
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020

ACTION_COLORS = {
    "FOLD": "#e74c3c",
    "CHECK": "#f39c12",
    "CALL": "#f39c12",
    "RAISE": "#2ecc71",
    "ALL-IN": "#e056fd",
}


class Overlay:
    def __init__(self, cfg: dict):
        ov = cfg["overlay"]
        self.auto_hide_ms = ov["auto_hide_seconds"] * 1000
        self.result_queue = queue.Queue()
        self._auto_hide_id = None
        self._click_through = False

        # Window setup
        self.root = tk.Tk()
        self.root.title("Poker Advisor")
        self.root.geometry(f"{ov['width']}x{ov['height']}+{ov['x']}+{ov['y']}")
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", ov["alpha"])
        self.root.configure(bg="#1a1a2e")
        self.root.overrideredirect(True)

        self._alpha = ov["alpha"]

        # Fonts
        self._font_title = tkfont.Font(family="Consolas", size=11, weight="bold")
        self._font_action = tkfont.Font(family="Consolas", size=18, weight="bold")
        self._font_body = tkfont.Font(family="Consolas", size=9)

        # Draggable title bar
        self._title_bar = tk.Frame(self.root, bg="#16213e", height=24)
        self._title_bar.pack(fill=tk.X)
        self._title_label = tk.Label(
            self._title_bar,
            text=f"♠ Poker Advisor [{cfg['hotkey'].upper()}]",
            bg="#16213e", fg="#e0e0e0",
            font=self._font_title, anchor="w", padx=8,
        )
        self._title_label.pack(fill=tk.X)
        for w in (self._title_bar, self._title_label):
            w.bind("<Button-1>", self._start_drag)
            w.bind("<B1-Motion>", self._on_drag)

        # Content
        content = tk.Frame(self.root, bg="#1a1a2e", padx=10, pady=6)
        content.pack(fill=tk.BOTH, expand=True)

        self.action_label = tk.Label(
            content, text="Ready", bg="#1a1a2e", fg="#e0e0e0",
            font=self._font_action,
        )
        self.action_label.pack(anchor="w")

        self.info_label = tk.Label(
            content, text=f"Press {cfg['hotkey'].upper()} to analyze",
            bg="#1a1a2e", fg="#a0a0a0",
            font=self._font_body,
            wraplength=ov["width"] - 30,
            justify=tk.LEFT, anchor="nw",
        )
        self.info_label.pack(fill=tk.BOTH, expand=True, anchor="nw")

        # Start queue polling
        self.root.after(100, self._poll_queue)

    # ── Click-through ────────────────────────────────────────────────────

    def set_click_through(self, enabled: bool):
        """Toggle click-through mode using Win32 extended window styles."""
        if enabled == self._click_through:
            return
        self._click_through = enabled
        self.root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if enabled:
            style |= WS_EX_TRANSPARENT | WS_EX_LAYERED
        else:
            style &= ~WS_EX_TRANSPARENT
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)

    # ── Drag ─────────────────────────────────────────────────────────────

    def _start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event):
        x = self.root.winfo_x() + event.x - self._drag_x
        y = self.root.winfo_y() + event.y - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    # ── Queue polling ────────────────────────────────────────────────────

    def _poll_queue(self):
        try:
            while True:
                msg = self.result_queue.get_nowait()
                self._handle_message(msg)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _handle_message(self, msg):
        if self._auto_hide_id:
            self.root.after_cancel(self._auto_hide_id)
            self._auto_hide_id = None

        # Disable click-through while showing results
        self.set_click_through(False)
        self.root.attributes("-alpha", self._alpha)

        status = msg.get("status")

        if status == "working":
            self.action_label.config(text="Analyzing...", fg="#3498db")
            self.info_label.config(text=msg.get("text", "Capturing table..."))

        elif status == "error":
            self.action_label.config(text="Error", fg="#e74c3c")
            self.info_label.config(text=msg.get("text", "Unknown error"))
            self._schedule_auto_hide()

        elif status == "ok":
            advice = msg["advice"]
            action = advice.get("action", "?").upper()
            color = ACTION_COLORS.get(action, "#e0e0e0")
            self.action_label.config(text=action, fg=color)

            sizing = advice.get("sizing", "")
            sizing_text = f"  ({sizing})" if sizing and sizing != "N/A" else ""

            lines = []
            if advice.get("hand") and advice["hand"] != "?":
                lines.append(f"Hand: {advice['hand']}  Board: {advice.get('board', '-')}")
            if advice.get("street"):
                lines.append(f"Street: {advice['street']}  Pot: {advice.get('pot', '?')}{sizing_text}")
            if advice.get("reasoning"):
                lines.append(f"\n{advice['reasoning']}")

            self.info_label.config(text="\n".join(lines))
            self._schedule_auto_hide()

    def _schedule_auto_hide(self):
        self._auto_hide_id = self.root.after(self.auto_hide_ms, self._auto_hide)

    def _auto_hide(self):
        self.root.attributes("-alpha", 0.3)
        self.set_click_through(True)
        self.action_label.config(text="Ready", fg="#e0e0e0")
        self.info_label.config(text="Press hotkey to analyze")

    def run(self):
        self.root.mainloop()
