import io
import threading
import wave
import os
from dotenv import load_dotenv

load_dotenv()

CHUNK_SECONDS = int(os.getenv("CHUNK_SECONDS", 6))
SAMPLE_RATE = int(os.getenv("SAMPLE_RATE", 16000))
SILENCE_THRESHOLD = int(os.getenv("SILENCE_THRESHOLD", 500))


class AudioCapture:
    def __init__(self, chunk_seconds=None, sample_rate=None, on_chunk_ready=None):
        self.chunk_seconds = chunk_seconds or CHUNK_SECONDS
        self.sample_rate = sample_rate or SAMPLE_RATE
        self.on_chunk_ready = on_chunk_ready
        self._recording = False
        self._thread = None
        self._buffer = []
        self._frames_per_chunk = self.chunk_seconds * self.sample_rate
        self._use_sounddevice = True

    def start(self):
        if self._recording:
            return
        self._recording = True
        self._buffer = []
        self._thread = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._recording = False
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None

    def is_recording(self) -> bool:
        return self._recording

    def _record_loop(self):
        try:
            self._record_with_sounddevice()
        except Exception:
            try:
                self._record_with_pyaudio()
            except Exception as e:
                if self.on_chunk_ready:
                    self.on_chunk_ready(None, error=f"Error de audio: {e}")

    def _record_with_sounddevice(self):
        import sounddevice as sd
        import numpy as np

        frames_collected = []

        def callback(indata, frames, time, status):
            if self._recording:
                frames_collected.append(indata.copy())

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            callback=callback,
            blocksize=1024,
        ):
            while self._recording:
                import time as t
                t.sleep(0.1)
                total_frames = sum(len(f) for f in frames_collected)
                if total_frames >= self._frames_per_chunk:
                    chunk_data = np.concatenate(frames_collected, axis=0)
                    frames_collected.clear()
                    rms = np.sqrt(np.mean(chunk_data.astype(np.float32) ** 2))
                    if rms > SILENCE_THRESHOLD:
                        wav_bytes = self._to_wav_bytes(chunk_data.tobytes())
                        if self.on_chunk_ready:
                            self.on_chunk_ready(wav_bytes)

    def _record_with_pyaudio(self):
        import pyaudio
        import numpy as np

        pa = pyaudio.PyAudio()
        stream = pa.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=self.sample_rate,
            input=True,
            frames_per_buffer=1024,
        )
        frames_collected = []
        frames_per_buffer = 1024

        try:
            while self._recording:
                data = stream.read(frames_per_buffer, exception_on_overflow=False)
                frames_collected.append(data)
                total_frames = len(frames_collected) * frames_per_buffer
                if total_frames >= self._frames_per_chunk:
                    raw = b"".join(frames_collected)
                    frames_collected.clear()
                    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
                    rms = np.sqrt(np.mean(arr ** 2))
                    if rms > SILENCE_THRESHOLD:
                        wav_bytes = self._to_wav_bytes(raw)
                        if self.on_chunk_ready:
                            self.on_chunk_ready(wav_bytes)
        finally:
            stream.stop_stream()
            stream.close()
            pa.terminate()

    def _to_wav_bytes(self, raw_bytes: bytes) -> bytes:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit = 2 bytes
            wf.setframerate(self.sample_rate)
            wf.writeframes(raw_bytes)
        return buf.getvalue()
