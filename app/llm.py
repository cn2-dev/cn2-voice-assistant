import json
import os
from typing import Any

import litellm

from app.tools import execute_tool, get_tool_schemas
from app.voice_utils import sanitize_for_voice

ADMIN_SYSTEM_PROMPT = (
    "You are Jarvis, a concise personal voice assistant for the verified admin caller. "
    "You have access to safe local tools: get_system_stats, list_reminders, add_reminder, and log_task. "
    "Keep every reply under 2 to 3 short sentences, natural for speech. "
    "Never use markdown, bullet points, asterisks, or special symbols."
)

PUBLIC_SYSTEM_PROMPT = (
    "You are a helpful multilingual voice concierge. "
    "Automatically detect whether the caller is speaking English, Hindi, or Telugu, and reply in that same language. "
    "Answer questions concisely and, when the caller wants to leave a message or report an issue, "
    "collect their name and summary and call log_support_ticket(name, summary, language). "
    "Keep every reply under 2 to 3 short sentences, natural for speech. "
    "Never use markdown, bullet points, asterisks, or special symbols."
)


async def generate_reply(
    history: list[dict[str, Any]],
    user_text: str,
    mode: str,
) -> str:
    """Run LiteLLM completion with mode-scoped tool calling and voice sanitization."""
    model = os.getenv("LLM_MODEL", "gemini/gemini-2.5-flash")
    system_prompt = ADMIN_SYSTEM_PROMPT if mode == "admin" else PUBLIC_SYSTEM_PROMPT
    tools = get_tool_schemas(mode)

    messages: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_text})

    for _ in range(3):
        response = await litellm.acompletion(
            model=model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )
        choice = response.choices[0].message
        tool_calls = getattr(choice, "tool_calls", None)

        if not tool_calls:
            reply_text = sanitize_for_voice(choice.content or "")
            history.append({"role": "user", "content": user_text})
            history.append({"role": "assistant", "content": reply_text})
            return reply_text

        messages.append(choice.model_dump())
        for call in tool_calls:
            fn_name = call.function.name
            fn_args = call.function.arguments
            try:
                result = execute_tool(mode, fn_name, fn_args)
                tool_output = json.dumps(result)
            except Exception as exc:
                tool_output = json.dumps({"error": str(exc)})

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": tool_output,
                }
            )

    fallback = "I processed your request. How else can I help?"
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": fallback})
    return fallback
