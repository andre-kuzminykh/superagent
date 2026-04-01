"""Routes incoming Telegram messages to appropriate handlers."""
from __future__ import annotations

from typing import Any

from app.telegram.bot import TelegramBot
from app.telegram.webhook import (
    WebhookUpdate,
    extract_update_type,
    extract_chat_id,
    extract_user_id,
    extract_text,
    extract_voice_file_id,
    extract_callback_data,
)
from app.models.state_models import RunState, RunStatus


class MessageRouter:
    COMMAND_HANDLERS = {
        "/start", "/new", "/status", "/runs", "/cancel", "/retry", "/artifact"
    }

    def __init__(self, bot: TelegramBot):
        self.bot = bot

    async def route(self, update: WebhookUpdate) -> dict[str, Any]:
        update_type = extract_update_type(update)
        chat_id = extract_chat_id(update)
        user_id = extract_user_id(update)

        if not chat_id:
            return {"error": "missing_chat_id", "handled": False}

        if update_type == "voice":
            file_id = extract_voice_file_id(update)
            state = await self.bot.handle_voice_message(
                chat_id=chat_id,
                user_id=user_id,
                voice_file_id=file_id,
                voice_file_url=f"https://api.telegram.org/file/{file_id}",
            )
            return {"handled": True, "run_id": state.run_id, "type": "voice"}

        if update_type == "text":
            text = extract_text(update)
            if text.startswith("/"):
                return await self._handle_command(chat_id, user_id, text)
            state = await self.bot.handle_text_message(
                chat_id=chat_id, user_id=user_id, text=text
            )
            return {"handled": True, "run_id": state.run_id, "type": "text"}

        if update_type == "callback":
            data = extract_callback_data(update)
            # callback_data format: "run_id:choice"
            parts = data.split(":", 1)
            if len(parts) == 2:
                run_id, choice = parts
                state = await self.bot.handle_callback(
                    chat_id=chat_id, user_id=user_id, run_id=run_id, callback_data=choice
                )
                return {"handled": True, "run_id": run_id, "type": "callback"}

        return {"handled": False, "type": update_type}

    async def _handle_command(self, chat_id: str, user_id: str, text: str) -> dict[str, Any]:
        command = text.split()[0].lower()
        if command not in self.COMMAND_HANDLERS:
            await self.bot.send_message(chat_id, f"Unknown command: {command}")
            return {"handled": True, "type": "command", "command": command, "error": "unknown"}
        return {"handled": True, "type": "command", "command": command}
