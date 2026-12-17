import asyncio
import logging
import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from twilio.twiml.voice_response import Connect, VoiceResponse

from app.db import init_db
from app.llm import generate_reply
from app.voice_utils import is_admin_caller

load_dotenv()
init_db()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cn2-voice-assistant")

app = FastAPI(title="cn2-voice-assistant")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/twiml")
async def twiml_webhook(request: Request) -> Response:
    """Return Twilio ConversationRelay TwiML pointing to wss://<HOST>/ws."""
    host = os.getenv("PUBLIC_HOST") or request.headers.get("host", "localhost:8000")
    ws_url = f"wss://{host}/ws"

    vr = VoiceResponse()
    connect = Connect()
    connect.conversation_relay(url=ws_url)
    vr.append(connect)

    return Response(content=str(vr), media_type="application/xml")


async def _send_voice_text(websocket: WebSocket, text: str) -> None:
    """Send a spoken text payload to Twilio ConversationRelay."""
    await websocket.send_json({"type": "text", "token": text, "last": True})


@app.websocket("/ws")
async def conversation_relay_ws(websocket: WebSocket) -> None:
    """Handle Twilio ConversationRelay lifecycle events."""
    await websocket.accept()
    mode = "public"
    history: list[dict[str, Any]] = []
    active_task: asyncio.Task[None] | None = None

    async def cancel_active_task() -> None:
        nonlocal active_task
        if active_task and not active_task.done():
            active_task.cancel()
            try:
                await active_task
            except asyncio.CancelledError:
                pass
        active_task = None

    async def handle_prompt(user_text: str) -> None:
        try:
            reply = await generate_reply(history, user_text, mode)
            if reply:
                await _send_voice_text(websocket, reply)
        except asyncio.CancelledError:
            logger.info("Response generation cancelled due to caller interruption.")
            raise
        except Exception as exc:
            logger.exception("Error generating reply: %s", exc)
            await _send_voice_text(
                websocket, "Sorry, I ran into a brief issue. Please try again."
            )

    try:
        while True:
            data = await websocket.receive_json()
            event_type = data.get("type")

            if event_type == "setup":
                caller = data.get("from") or data.get("caller")
                admin_number = os.getenv("ADMIN_PHONE_NUMBER")
                mode = "admin" if is_admin_caller(caller, admin_number) else "public"
                logger.info(
                    "ConversationRelay setup: callSid=%s mode=%s",
                    data.get("callSid"),
                    mode,
                )

            elif event_type == "prompt":
                user_text = (data.get("voicePrompt") or "").strip()
                if not user_text:
                    continue
                await cancel_active_task()
                active_task = asyncio.create_task(handle_prompt(user_text))

            elif event_type == "interrupt":
                logger.info("Caller interrupted assistant.")
                await cancel_active_task()

            elif event_type == "dtmf":
                digit = data.get("digit", "")
                logger.info("Received DTMF digit: %s", digit)
                await cancel_active_task()
                await _send_voice_text(
                    websocket, f"You pressed {digit}. How can I help you?"
                )

    except WebSocketDisconnect:
        await cancel_active_task()
        logger.info("ConversationRelay WebSocket disconnected.")
