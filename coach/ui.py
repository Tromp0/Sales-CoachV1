import os
import threading
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, simpledialog

# ── Colours ──────────────────────────────────────────────────────────────────
BG = "#1a1a1a"
BG2 = "#252525"
BG3 = "#2e2e2e"
FG = "#f0f0f0"
FG_DIM = "#aaaaaa"
GREEN = "#00ff88"
BLUE = "#3b82f6"
RED = "#ff4444"
YELLOW = "#fbbf24"
ORANGE = "#f97316"

URGENCY_COLOR = {
    "baja": FG_DIM,
    "media": YELLOW,
    "alta": ORANGE,
    "cerrar_ahora": GREEN,
}
URGENCY_LABEL = {
    "baja": "BAJA ⚪",
    "media": "MEDIA 🟡",
    "alta": "ALTA 🟠",
    "cerrar_ahora": "¡CERRAR AHORA! 🟢",
}


class SalesCoachUI:
    def __init__(self, root: tk.Tk, on_start, on_stop, on_save, on_new):
        self.root = root
        self.on_start = on_start
        self.on_stop = on_stop
        self.on_save = on_save
        self.on_new = on_new

        self._recording = False
        self._start_time = None
        self._timer_id = None

        root.title("Casademunt Sales Coach")
        root.configure(bg=BG)
        root.attributes("-topmost", True)
        root.minsize(520, 700)
        root.geometry("620x800")
        root.resizable(True, True)

        self._build_fonts()
        self._build_ui()
        self._update_suggestions({})

    # ── Fonts ─────────────────────────────────────────────────────────────────

    def _build_fonts(self):
        self.f_title = tkfont.Font(family="Segoe UI", size=13, weight="bold")
        self.f_label = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.f_body = tkfont.Font(family="Segoe UI", size=13)
        self.f_big = tkfont.Font(family="Segoe UI", size=15, weight="bold")
        self.f_small = tkfont.Font(family="Segoe UI", size=10)
        self.f_mono = tkfont.Font(family="Consolas", size=12)

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build_ui(self):
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        # Header
        self._build_header(outer)
        self._sep(outer)

        # Live transcription
        self._build_section_label(outer, "TRANSCRIPCIÓN EN VIVO")
        self.txt_transcript = self._text_box(outer, height=5)
        self._sep(outer)

        # Next question
        self._build_section_label(outer, "💬 SIGUIENTE PREGUNTA")
        self.txt_question = self._text_box(outer, height=3, fg=GREEN)
        self._sep(outer)

        # Situation panel
        self._build_section_label(outer, "⚡ SITUACIÓN")
        self.frm_situation = tk.Frame(outer, bg=BG2, bd=0)
        self.frm_situation.pack(fill=tk.X, pady=(0, 6))
        self.lbl_objection = self._info_row(self.frm_situation, "Objeción:", "—")
        self.lbl_response = self._info_row(self.frm_situation, "Respuesta:", "—", wrap=True)
        self.lbl_price = self._info_row(self.frm_situation, "Precio sugerido:", "—", fg=GREEN)
        self.lbl_urgency = self._info_row(self.frm_situation, "Urgencia:", "—")
        self._sep(outer)

        # Client summary
        self._build_section_label(outer, "📋 CLIENTE")
        self.lbl_client = tk.Label(
            outer, text="Sin información aún", bg=BG2, fg=FG_DIM,
            font=self.f_body, anchor="w", justify=tk.LEFT,
            wraplength=560, pady=8, padx=10,
        )
        self.lbl_client.pack(fill=tk.X, pady=(0, 6))
        self._sep(outer)

        # Bottom buttons
        self._build_buttons(outer)

        # Status bar
        self.lbl_status = tk.Label(
            outer, text="Listo. Pulsa REC para empezar.", bg=BG,
            fg=FG_DIM, font=self.f_small, anchor="w",
        )
        self.lbl_status.pack(fill=tk.X, pady=(4, 0))

    def _build_header(self, parent):
        frm = tk.Frame(parent, bg=BG)
        frm.pack(fill=tk.X, pady=(0, 6))

        tk.Label(
            frm, text="🎙 CASADEMUNT SALES COACH", bg=BG, fg=FG,
            font=self.f_title, anchor="w",
        ).pack(side=tk.LEFT)

        self.lbl_timer = tk.Label(
            frm, text="00:00", bg=BG, fg=FG_DIM, font=self.f_small,
        )
        self.lbl_timer.pack(side=tk.RIGHT, padx=(0, 8))

        self.btn_stop = tk.Button(
            frm, text="■ STOP", command=self._on_stop,
            bg=BG3, fg=FG, font=self.f_label,
            relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
        )
        self.btn_stop.pack(side=tk.RIGHT, padx=(4, 0))

        self.btn_rec = tk.Button(
            frm, text="● REC", command=self._on_rec,
            bg=RED, fg="white", font=self.f_label,
            relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
        )
        self.btn_rec.pack(side=tk.RIGHT, padx=(4, 0))

    def _build_section_label(self, parent, text):
        tk.Label(
            parent, text=text, bg=BG, fg=BLUE, font=self.f_label, anchor="w",
        ).pack(fill=tk.X, pady=(6, 2))

    def _text_box(self, parent, height=3, fg=FG):
        frm = tk.Frame(parent, bg=BG2, bd=1, relief=tk.FLAT)
        frm.pack(fill=tk.X, pady=(0, 4))
        txt = tk.Text(
            frm, height=height, bg=BG2, fg=fg, font=self.f_body,
            wrap=tk.WORD, relief=tk.FLAT, padx=10, pady=8,
            state=tk.DISABLED, insertbackground=FG,
        )
        txt.pack(fill=tk.BOTH, expand=True)
        sb = tk.Scrollbar(frm, command=txt.yview, bg=BG3, troughcolor=BG)
        txt.configure(yscrollcommand=sb.set)
        return txt

    def _info_row(self, parent, label, value, fg=FG, wrap=False):
        row = tk.Frame(parent, bg=BG2)
        row.pack(fill=tk.X, padx=10, pady=2)
        tk.Label(row, text=label, bg=BG2, fg=FG_DIM, font=self.f_small, width=16, anchor="w").pack(side=tk.LEFT)
        lbl = tk.Label(
            row, text=value, bg=BG2, fg=fg, font=self.f_body,
            anchor="w", justify=tk.LEFT,
        )
        if wrap:
            lbl.configure(wraplength=400)
        lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)
        return lbl

    def _build_buttons(self, parent):
        frm = tk.Frame(parent, bg=BG)
        frm.pack(fill=tk.X, pady=(4, 6))

        tk.Button(
            frm, text="💾 GUARDAR LLAMADA", command=self._on_save,
            bg=BLUE, fg="white", font=self.f_label,
            relief=tk.FLAT, padx=12, pady=6, cursor="hand2",
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            frm, text="🔄 NUEVA LLAMADA", command=self._on_new,
            bg=BG3, fg=FG, font=self.f_label,
            relief=tk.FLAT, padx=12, pady=6, cursor="hand2",
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            frm, text="✕ SALIR", command=self.root.quit,
            bg=BG3, fg=FG_DIM, font=self.f_label,
            relief=tk.FLAT, padx=12, pady=6, cursor="hand2",
        ).pack(side=tk.RIGHT)

    def _sep(self, parent):
        tk.Frame(parent, bg=BG3, height=1).pack(fill=tk.X, pady=4)

    # ── Public API ────────────────────────────────────────────────────────────

    def update_transcript(self, text: str):
        self._set_text(self.txt_transcript, text)
        self.lbl_status.configure(text="Transcribiendo…")

    def update_suggestions(self, data: dict):
        self.root.after(0, lambda: self._update_suggestions(data))

    def set_status(self, msg: str):
        self.root.after(0, lambda: self.lbl_status.configure(text=msg))

    def show_error(self, msg: str):
        self.root.after(0, lambda: self.lbl_status.configure(text=f"⚠ {msg}", fg=RED))

    # ── Internal ──────────────────────────────────────────────────────────────

    def _update_suggestions(self, data: dict):
        if not data:
            return

        q = data.get("siguiente_pregunta", "")
        self._set_text(self.txt_question, q)

        obj = data.get("objecion_detectada", "ninguna").upper()
        self.lbl_objection.configure(text=obj if obj != "NINGUNA" else "—")

        resp = data.get("respuesta_objecion", "")
        self.lbl_response.configure(text=f'"{resp}"' if resp else "—")

        precio = data.get("precio_sugerido")
        plan = data.get("plan_mantenimiento", False)
        if precio:
            price_text = f"{precio}"
            if plan:
                price_text += " + Plan mantenimiento"
            self.lbl_price.configure(text=price_text)
        else:
            self.lbl_price.configure(text="—")

        urg = data.get("urgencia", "baja")
        self.lbl_urgency.configure(
            text=URGENCY_LABEL.get(urg, urg.upper()),
            fg=URGENCY_COLOR.get(urg, FG),
        )

        resumen = data.get("resumen_cliente", "")
        if resumen:
            self.lbl_client.configure(text=resumen, fg=FG)

        self.lbl_status.configure(text="Sugerencias actualizadas", fg=FG_DIM)

    def _set_text(self, widget, text: str):
        def _do():
            widget.configure(state=tk.NORMAL)
            widget.delete("1.0", tk.END)
            widget.insert(tk.END, text)
            widget.see(tk.END)
            widget.configure(state=tk.DISABLED)
        self.root.after(0, _do)

    def _on_rec(self):
        if self._recording:
            return
        self._recording = True
        self._start_time = time.time()
        self.btn_rec.configure(bg="#aa0000", text="● REC…")
        self._tick_timer()
        self.lbl_status.configure(text="Grabando…", fg=GREEN)
        if self.on_start:
            self.on_start()

    def _on_stop(self):
        if not self._recording:
            return
        self._recording = False
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None
        self.btn_rec.configure(bg=RED, text="● REC")
        self.lbl_status.configure(text="Grabación detenida.", fg=FG_DIM)
        if self.on_stop:
            self.on_stop()

    def _tick_timer(self):
        if not self._recording or not self._start_time:
            return
        elapsed = int(time.time() - self._start_time)
        mins, secs = divmod(elapsed, 60)
        self.lbl_timer.configure(text=f"{mins:02d}:{secs:02d}")
        self._timer_id = self.root.after(1000, self._tick_timer)

    def elapsed_minutes(self) -> int:
        if not self._start_time:
            return 0
        return max(1, int((time.time() - self._start_time) / 60))

    def _on_save(self):
        if self.on_save:
            self.on_save()

    def _on_new(self):
        if self._recording:
            self._on_stop()
        if self.on_new:
            self.on_new()
        self._set_text(self.txt_transcript, "")
        self._set_text(self.txt_question, "")
        self.lbl_objection.configure(text="—")
        self.lbl_response.configure(text="—")
        self.lbl_price.configure(text="—")
        self.lbl_urgency.configure(text="—", fg=FG)
        self.lbl_client.configure(text="Sin información aún", fg=FG_DIM)
        self.lbl_timer.configure(text="00:00")
        self._start_time = None
        self.lbl_status.configure(text="Nueva llamada lista.", fg=FG_DIM)
