"""Telegram webhook handler for FastAPI."""
from __future__ import annotations

import hashlib
import hmac
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel

router = APIRouter(prefix="/telegram", tags=["telegram"])


class WebhookUpdate(BaseModel):
    update_id: int
    message: dict[str, Any] | None = None
    callback_query: dict[str, Any] | None = None


def verify_webhook_secret(
    payload: bytes, secret: str, signature: str
) -> bool:
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def extract_update_type(update: WebhookUpdate) -> str:
    if update.callback_query:
        return "callback"
    if update.message:
        msg = update.message
        if "voice" in msg:
            return "voice"
        if "text" in msg:
            return "text"
        if "document" in msg:
            return "document"
    return "unknown"


def extract_chat_id(update: WebhookUpdate) -> str:
    if update.callback_query:
        return str(update.callback_query.get("message", {}).get("chat", {}).get("id", ""))
    if update.message:
        return str(update.message.get("chat", {}).get("id", ""))
    return ""


def extract_user_id(update: WebhookUpdate) -> str:
    if update.callback_query:
        return str(update.callback_query.get("from", {}).get("id", ""))
    if update.message:
        return str(update.message.get("from", {}).get("id", ""))
    return ""


def extract_text(update: WebhookUpdate) -> str:
    if update.message and "text" in update.message:
        return update.message["text"]
    return ""


def extract_voice_file_id(update: WebhookUpdate) -> str:
    if update.message and "voice" in update.message:
        return update.message["voice"].get("file_id", "")
    return ""


def extract_callback_data(update: WebhookUpdate) -> str:
    if update.callback_query:
        return update.callback_query.get("data", "")
    return ""
