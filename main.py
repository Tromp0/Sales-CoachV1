"""
Casademunt Sales Coach
Entry point — wires all modules together and starts the GUI.
"""
import os
import threading
import tkinter as tk
from tkinter import messagebox, simpledialog

from dotenv import load_dotenv

load_dotenv()

from coach.audio import AudioCapture
from coach.transcriber import Transcriber
from coach.analyzer import Analyzer
from coach.db import CallDB
from coach.ui import SalesCoachUI

MIN_WORDS = int(os.getenv("MIN_WORDS_TO_ANALYZE", 5))


class SalesCoachApp:
    def __init__(self):
        self._transcript_history: list[str] = []
        self._current_transcript_display = ""
        self._last_analysis: dict = {}

        self._transcriber = Transcriber()
        self._analyzer = Analyzer()
        self._db = CallDB()

        self._root = tk.Tk()
        self._ui = SalesCoachUI(
            self._root,
            on_start=self._on_start,
            on_stop=self._on_stop,
            on_save=self._on_save,
            on_new=self._on_new,
        )

        self._audio = AudioCapture(on_chunk_ready=self._on_audio_chunk)

        if not self._db.available:
            self._ui.set_status("BD no disponible — modo offline activo")

    # ── Audio callbacks ───────────────────────────────────────────────────────

    def _on_audio_chunk(self, wav_bytes: bytes, error: str = None):
        if error:
            self._ui.show_error(error)
            return
        if wav_bytes:
            threading.Thread(
                target=self._process_chunk,
                args=(wav_bytes,),
                daemon=True,
            ).start()

    def _process_chunk(self, wav_bytes: bytes):
        self._ui.set_status("Transcribiendo…")
        try:
            text = self._transcriber.transcribe(wav_bytes)
        except Exception as e:
            self._ui.show_error(f"Error transcripción: {e}")
            return

        if not text:
            self._ui.set_status("Sin voz detectada en el chunk")
            return

        words = text.split()
        if len(words) < MIN_WORDS:
            self._ui.set_status("Chunk demasiado corto, esperando más…")
            return

        # Append to history and update display
        self._transcript_history.append(text)
        self._current_transcript_display = "\n".join(self._transcript_history[-30:])
        self._ui.update_transcript(self._current_transcript_display)

        # Analyze in the same background thread
        self._ui.set_status("Analizando…")
        try:
            analysis = self._analyzer.analyze(self._transcript_history)
            self._last_analysis = analysis
            self._ui.update_suggestions(analysis)
        except Exception as e:
            self._ui.show_error(f"Error análisis: {e}")

    # ── UI callbacks ──────────────────────────────────────────────────────────

    def _on_start(self):
        self._audio.start()

    def _on_stop(self):
        self._audio.stop()

    def _on_save(self):
        if not self._transcript_history:
            messagebox.showwarning("Sin datos", "No hay transcripción para guardar.")
            return

        cliente = simpledialog.askstring(
            "Guardar llamada", "Nombre del cliente:", parent=self._root
        )
        if not cliente:
            return

        outcome = simpledialog.askstring(
            "Resultado",
            "Outcome (hot / warm / cold / cerrado):",
            parent=self._root,
        ) or "warm"

        transcript_full = "\n".join(self._transcript_history)
        resumen = self._last_analysis.get("resumen_cliente", "")
        duracion = self._ui.elapsed_minutes()

        if self._db.available:
            ok = self._db.save_call(
                transcript=transcript_full,
                summary=resumen,
                cliente_nombre=cliente,
                outcome=outcome,
                duracion_min=duracion,
            )
            if ok:
                messagebox.showinfo("Guardado", f"Llamada con {cliente} guardada correctamente.")
            else:
                self._save_locally(cliente, outcome, transcript_full, resumen)
        else:
            self._save_locally(cliente, outcome, transcript_full, resumen)

    def _save_locally(self, cliente, outcome, transcript, resumen):
        import datetime
        filename = f"llamada_{cliente}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(f"Cliente: {cliente}\nOutcome: {outcome}\n\n")
                f.write(f"Resumen: {resumen}\n\n")
                f.write("--- TRANSCRIPCIÓN ---\n")
                f.write(transcript)
            messagebox.showinfo(
                "Guardado localmente",
                f"BD no disponible. Llamada guardada en:\n{filename}",
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar: {e}")

    def _on_new(self):
        self._transcript_history.clear()
        self._current_transcript_display = ""
        self._last_analysis = {}
        if self._audio.is_recording():
            self._audio.stop()

    # ── Run ───────────────────────────────────────────────────────────────────

    def run(self):
        self._root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._root.mainloop()

    def _on_close(self):
        if self._audio.is_recording():
            self._audio.stop()
        self._root.destroy()


if __name__ == "__main__":
    app = SalesCoachApp()
    app.run()
