import json
import os
import re
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
MAX_HISTORY_CHUNKS = 20

SYSTEM_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "sales_coach.txt"

DEFAULT_RESULT = {
    "siguiente_pregunta": "¿Me puedes contar un poco más sobre tu negocio?",
    "objecion_detectada": "ninguna",
    "respuesta_objecion": "",
    "precio_sugerido": None,
    "plan_mantenimiento": False,
    "urgencia": "baja",
    "resumen_cliente": "Sin información aún",
}


class Analyzer:
    def __init__(self):
        self._system_prompt = self._load_system_prompt()
        self._gemini_client = None
        self._init_client()

    def _load_system_prompt(self) -> str:
        try:
            return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
        except Exception:
            return ""

    def _init_client(self):
        if GEMINI_API_KEY and GEMINI_API_KEY != "tu_clave_aqui":
            try:
                import google.generativeai as genai
                genai.configure(api_key=GEMINI_API_KEY)
                self._gemini_client = genai.GenerativeModel("gemini-2.0-flash")
            except Exception:
                self._gemini_client = None

    def analyze(self, transcript_history: list) -> dict:
        if not transcript_history:
            return DEFAULT_RESULT.copy()

        # Keep last N chunks to stay within token limits
        recent = transcript_history[-MAX_HISTORY_CHUNKS:]
        conversation = "\n".join(
            f"[{i+1}] {chunk}" for i, chunk in enumerate(recent)
        )
        prompt = (
            f"{self._system_prompt}\n\n"
            f"CONVERSACIÓN HASTA AHORA:\n{conversation}\n\n"
            "Responde con el JSON de sugerencias:"
        )

        if self._gemini_client:
            try:
                response = self._gemini_client.generate_content(prompt)
                return self._parse_json(response.text)
            except Exception:
                pass

        return DEFAULT_RESULT.copy()

    def _parse_json(self, text: str) -> dict:
        if not text:
            return DEFAULT_RESULT.copy()
        # Strip markdown code fences if present
        cleaned = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()
        # Extract JSON object
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            return DEFAULT_RESULT.copy()
        try:
            result = json.loads(match.group())
            # Merge with defaults to guarantee all keys exist
            merged = DEFAULT_RESULT.copy()
            merged.update(result)
            return merged
        except json.JSONDecodeError:
            return DEFAULT_RESULT.copy()
