"""Telegram bot setup and handlers."""
from __future__ import annotations

import uuid
from typing import Any

from app.models.state_models import InputModality, RunState


class TelegramBot:
    """Handles Telegram bot interactions."""

    def __init__(self, token: str, orchestrator: Any = None):
        self.token = token
        self.orchestrator = orchestrator

    async def handle_voice_message(
        self, chat_id: str, user_id: str, voice_file_id: str, voice_file_url: str
    ) -> RunState:
        run_id = str(uuid.uuid4())
        state = RunState(
            run_id=run_id,
            user_id=user_id,
            chat_id=chat_id,
            thread_id=f"thread_{chat_id}_{run_id}",
            input_modality=InputModality.VOICE,
            voice_file_url=voice_file_url,
        )
        if self.orchestrator:
            state = await self.orchestrator.start_run(state)
        return state

    async def handle_text_message(
        self, chat_id: str, user_id: str, text: str
    ) -> RunState:
        run_id = str(uuid.uuid4())
        state = RunState(
            run_id=run_id,
            user_id=user_id,
            chat_id=chat_id,
            thread_id=f"thread_{chat_id}_{run_id}",
            input_modality=InputModality.TEXT,
            raw_input=text,
            transcript=text,
        )
        if self.orchestrator:
            state = await self.orchestrator.start_run(state)
        return state

    async def handle_callback(
        self, chat_id: str, user_id: str, run_id: str, callback_data: str
    ) -> RunState | None:
        if self.orchestrator:
            return await self.orchestrator.resume_run(run_id, callback_data)
        return None

    async def send_message(self, chat_id: str, text: str, reply_markup: Any = None) -> dict:
        return {"chat_id": chat_id, "text": text, "reply_markup": reply_markup}

    async def send_interrupt(
        self, chat_id: str, question: str, choices: list[str] | None = None
    ) -> dict:
        markup = None
        if choices:
            markup = {"inline_keyboard": [[{"text": c, "callback_data": c}] for c in choices]}
        return await self.send_message(chat_id, question, reply_markup=markup)

    async def send_progress(self, chat_id: str, step: str, status: str) -> dict:
        return await self.send_message(chat_id, f"[{status}] {step}")

    async def send_artifact(self, chat_id: str, summary: str, url: str | None = None) -> dict:
        text = summary
        if url:
            text += f"\n\nLink: {url}"
        return await self.send_message(chat_id, text)
