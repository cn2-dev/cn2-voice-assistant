# cn2-voice-assistant

Twilio Voice AI Hackathon (Track 1: The Voice AI Agent) — a FastAPI + Twilio ConversationRelay voice assistant with dual-mode caller-ID gating.

## Features
- **`POST /twiml`**: Returns Twilio `<ConversationRelay>` TwiML pointing to `wss://<HOST>/ws`.
- **`WS /ws`**: Handles `setup`, `prompt`, `interrupt`, and `dtmf` lifecycle events with clean interruption cancellation and voice-friendly plain text output.
- **Dual-Mode Caller-ID Gate** (configured via `ADMIN_PHONE_NUMBER` in `.env`):
  - **Admin Mode**: Allow-listed local Jarvis tools (`get_system_stats`, `list_reminders`, `add_reminder`, `log_task`). No raw shell execution.
  - **Public Mode**: Multilingual concierge (English, Hindi, Telugu) with `log_support_ticket(name, summary, language)`.
- **SQLite Store**: Persists reminders, tasks, and support tickets in `cn2_voice.db` (gitignored).

## Setup

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables:
   ```bash
   cp .env.example .env
   ```
   Fill in `ADMIN_PHONE_NUMBER`, `LLM_MODEL`, and your LLM API key (e.g. `GEMINI_API_KEY`).

4. Run the server:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

## ngrok & Twilio Webhook Setup

1. Start `ngrok` pointing to port `8000`:
   ```bash
   ngrok http 8000
   ```
2. Copy the `https://<your-subdomain>.ngrok-free.app` URL.
3. In the **Twilio Console** -> **Phone Numbers** -> **Manage** -> **Active Numbers** -> select your number:
   - Under **Voice Configuration** -> **A call comes in**:
   - Set **Webhook** to `https://<your-subdomain>.ngrok-free.app/twiml` with **HTTP POST**.
   - Save.

## Running Tests

```bash
pytest
```
