# Casademunt Sales Coach

Asistente de ventas en tiempo real. Escucha tus llamadas y sugiere qué decir para cerrar el deal.

## Setup

### 1. Instalar dependencias

```bash
pip install -r requirements.txt
```

> En Windows, `sounddevice` suele funcionar directamente. Si da error, instala también
> `pyaudio` (el código lo usa como fallback automático).

### 2. Configurar .env

```bash
cp .env.example .env
# Edita .env con tus API keys reales
```

Mínimo necesario:
- `GEMINI_API_KEY` — para transcripción + análisis (modelo `gemini-2.0-flash`)
- `OPENAI_API_KEY` — fallback de transcripción con Whisper (opcional pero recomendado)
- `DB_PASSWORD` — para guardar llamadas en la BD (opcional, el app funciona sin BD)

### 3. Ejecutar

```bash
python main.py
```

## Uso

1. Abre la app antes de llamar al cliente
2. Pulsa **● REC** cuando el cliente coja el teléfono
3. Habla con normalidad — mira las sugerencias en pantalla
4. Al terminar, pulsa **■ STOP** y luego **💾 GUARDAR LLAMADA**
5. Para la siguiente llamada, pulsa **🔄 NUEVA LLAMADA**

## Arquitectura

```
main.py           → orquesta todo
coach/audio.py    → captura micrófono en chunks (sounddevice/pyaudio)
coach/transcriber.py → Gemini multimodal + Whisper fallback
coach/analyzer.py    → análisis IA con historial de conversación
coach/ui.py          → interfaz tkinter siempre on top
coach/db.py          → guarda llamadas en PostgreSQL (offline-safe)
prompts/sales_coach.txt → system prompt del coach
```

## Modo offline

Si la BD no está disponible, las llamadas se guardan como archivo `.txt` local
en el directorio donde ejecutas el script.
