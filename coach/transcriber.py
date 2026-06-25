import base64
import io
import os
import re
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
MIN_WORDS = int(os.getenv("MIN_WORDS_TO_ANALYZE", 5))

MULETILLAS = re.compile(
    r"\b(eee+|mmm+|aaa+|uhh+|pues bueno|o sea|este+|¿sabes\?|¿no\?)\b",
    re.IGNORECASE,
)


class Transcriber:
    def __init__(self):
        self._gemini_client = None
        self._openai_client = None
        self._init_clients()

    def _init_clients(self):
        if GEMINI_API_KEY and GEMINI_API_KEY != "tu_clave_aqui":
            try:
                import google.generativeai as genai
                genai.configure(api_key=GEMINI_API_KEY)
                self._gemini_client = genai.GenerativeModel("gemini-2.0-flash")
            except Exception:
                self._gemini_client = None

        if OPENAI_API_KEY and OPENAI_API_KEY != "tu_clave_aqui":
            try:
                from openai import OpenAI
                self._openai_client = OpenAI(api_key=OPENAI_API_KEY)
            except Exception:
                self._openai_client = None

    def transcribe(self, audio_bytes: bytes) -> str:
        text = ""
        if self._gemini_client:
            try:
                text = self._transcribe_gemini(audio_bytes)
            except Exception:
                text = ""

        if not text and self._openai_client:
            try:
                text = self._transcribe_whisper(audio_bytes)
            except Exception:
                text = ""

        return self._clean(text)

    def _transcribe_gemini(self, audio_bytes: bytes) -> str:
        import google.generativeai as genai

        audio_b64 = base64.b64encode(audio_bytes).decode()
        audio_part = {"mime_type": "audio/wav", "data": audio_b64}
        response = self._gemini_client.generate_content(
            [
                audio_part,
                "Transcribe este audio en español. Devuelve solo el texto hablado, sin explicaciones.",
            ]
        )
        return response.text.strip() if response.text else ""

    def _transcribe_whisper(self, audio_bytes: bytes) -> str:
        audio_file = io.BytesIO(audio_bytes)
        audio_file.name = "audio.wav"
        response = self._openai_client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            language="es",
        )
        return response.text.strip() if response.text else ""

    def _clean(self, text: str) -> str:
        text = MULETILLAS.sub("", text)
        text = re.sub(r"\s{2,}", " ", text).strip()
        return text
