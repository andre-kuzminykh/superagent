"""Unit tests for TelegramBot, webhook helpers, and MessageRouter."""
from __future__ import annotations

import pytest

from app.models.state_models import InputModality
from app.telegram.webhook import (
    WebhookUpdate,
    extract_update_type,
    extract_chat_id,
    extract_user_id,
    extract_text,
    extract_voice_file_id,
    extract_callback_data,
)


# ─── TelegramBot Tests ───


@pytest.mark.asyncio
async def test_handle_voice_message_creates_run(telegram_bot):
    """
    Requirement ID: FR-001
    Test Case ID: TC-FR-001-01
    Automation ID: AT-FR-001-UNIT-01
    Test Level: Unit
    Description: handle_voice_message returns RunState with VOICE input modality.
    """
    state = await telegram_bot.handle_voice_message(
        chat_id="456", user_id="123",
        voice_file_id="voice_abc", voice_file_url="https://api.telegram.org/file/voice_abc",
    )

    assert state.input_modality == InputModality.VOICE
    assert state.voice_file_url == "https://api.telegram.org/file/voice_abc"
    assert state.run_id != ""
    assert state.chat_id == "456"


@pytest.mark.asyncio
async def test_handle_text_message_creates_run(telegram_bot):
    """
    Requirement ID: FR-002
    Test Case ID: TC-FR-002-01
    Automation ID: AT-FR-002-UNIT-01
    Test Level: Unit
    Description: handle_text_message returns RunState with TEXT modality and transcript set.
    """
    state = await telegram_bot.handle_text_message(
        chat_id="456", user_id="123", text="Hello agent"
    )

    assert state.input_modality == InputModality.TEXT
    assert state.transcript == "Hello agent"
    assert state.raw_input == "Hello agent"
    assert state.run_id != ""


@pytest.mark.asyncio
async def test_send_message_returns_dict(telegram_bot):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-03
    Automation ID: AT-FR-005-UNIT-03
    Test Level: Unit
    Description: send_message returns a dict with chat_id and text fields.
    """
    result = await telegram_bot.send_message("456", "Hello!")

    assert isinstance(result, dict)
    assert result["chat_id"] == "456"
    assert result["text"] == "Hello!"


@pytest.mark.asyncio
async def test_send_interrupt_with_choices(telegram_bot):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-04
    Automation ID: AT-FR-005-UNIT-04
    Test Level: Unit
    Description: send_interrupt returns markup with inline keyboard when choices are provided.
    """
    result = await telegram_bot.send_interrupt(
        "456", "Pick one:", choices=["Option A", "Option B"]
    )

    assert result["reply_markup"] is not None
    keyboard = result["reply_markup"]["inline_keyboard"]
    assert len(keyboard) == 2
    assert keyboard[0][0]["text"] == "Option A"


@pytest.mark.asyncio
async def test_send_interrupt_without_choices(telegram_bot):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-05
    Automation ID: AT-FR-005-UNIT-05
    Test Level: Unit
    Description: send_interrupt returns no markup when no choices are provided.
    """
    result = await telegram_bot.send_interrupt("456", "Please type your answer:")

    assert result["reply_markup"] is None


@pytest.mark.asyncio
async def test_send_artifact_with_url(telegram_bot):
    """
    Requirement ID: NFR-004
    Test Case ID: TC-NFR-004-01
    Automation ID: AT-NFR-004-UNIT-01
    Test Level: Unit
    Description: send_artifact includes a link when url is provided.
    """
    result = await telegram_bot.send_artifact(
        "456", summary="Report ready", url="https://docs.google.com/d/123"
    )

    assert "Link: https://docs.google.com/d/123" in result["text"]


@pytest.mark.asyncio
async def test_send_artifact_without_url(telegram_bot):
    """
    Requirement ID: NFR-004
    Test Case ID: TC-NFR-004-02
    Automation ID: AT-NFR-004-UNIT-02
    Test Level: Unit
    Description: send_artifact text is just the summary when no url is provided.
    """
    result = await telegram_bot.send_artifact("456", summary="Report ready")

    assert result["text"] == "Report ready"


@pytest.mark.asyncio
async def test_send_progress(telegram_bot):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-06
    Automation ID: AT-FR-005-UNIT-06
    Test Level: Unit
    Description: send_progress text includes step name and status.
    """
    result = await telegram_bot.send_progress("456", step="Research", status="in_progress")

    assert "Research" in result["text"]
    assert "in_progress" in result["text"]


# ─── Webhook Helper Tests ───


def test_extract_update_type_voice(voice_webhook_update):
    """
    Requirement ID: FR-001
    Test Case ID: TC-FR-001-02
    Automation ID: AT-FR-001-UNIT-02
    Test Level: Unit
    Description: extract_update_type returns 'voice' for a voice message update.
    """
    assert extract_update_type(voice_webhook_update) == "voice"


def test_extract_update_type_text(text_webhook_update):
    """
    Requirement ID: FR-002
    Test Case ID: TC-FR-002-02
    Automation ID: AT-FR-002-UNIT-02
    Test Level: Unit
    Description: extract_update_type returns 'text' for a text message update.
    """
    assert extract_update_type(text_webhook_update) == "text"


def test_extract_update_type_callback(callback_webhook_update):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-07
    Automation ID: AT-FR-005-UNIT-07
    Test Level: Unit
    Description: extract_update_type returns 'callback' for a callback_query update.
    """
    assert extract_update_type(callback_webhook_update) == "callback"


def test_extract_update_type_unknown(empty_webhook_update):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-08
    Automation ID: AT-FR-005-UNIT-08
    Test Level: Unit
    Description: extract_update_type returns 'unknown' for an empty update.
    """
    assert extract_update_type(empty_webhook_update) == "unknown"


def test_extract_chat_id_from_message(text_webhook_update):
    """
    Requirement ID: FR-002
    Test Case ID: TC-FR-002-03
    Automation ID: AT-FR-002-UNIT-03
    Test Level: Unit
    Description: extract_chat_id extracts chat id from message.chat.id.
    """
    chat_id = extract_chat_id(text_webhook_update)
    assert chat_id == "456"


def test_extract_chat_id_from_callback(callback_webhook_update):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-09
    Automation ID: AT-FR-005-UNIT-09
    Test Level: Unit
    Description: extract_chat_id extracts chat id from callback_query.message.chat.id.
    """
    chat_id = extract_chat_id(callback_webhook_update)
    assert chat_id == "456"


def test_extract_user_id(text_webhook_update):
    """
    Requirement ID: FR-002
    Test Case ID: TC-FR-002-04
    Automation ID: AT-FR-002-UNIT-04
    Test Level: Unit
    Description: extract_user_id extracts user id from message.from.id.
    """
    user_id = extract_user_id(text_webhook_update)
    assert user_id == "123"


def test_extract_text(text_webhook_update):
    """
    Requirement ID: FR-002
    Test Case ID: TC-FR-002-05
    Automation ID: AT-FR-002-UNIT-05
    Test Level: Unit
    Description: extract_text extracts the text from message.text.
    """
    text = extract_text(text_webhook_update)
    assert text == "Составь отчёт по рынку"


def test_extract_voice_file_id(voice_webhook_update):
    """
    Requirement ID: FR-001
    Test Case ID: TC-FR-001-03
    Automation ID: AT-FR-001-UNIT-03
    Test Level: Unit
    Description: extract_voice_file_id extracts file_id from message.voice.file_id.
    """
    file_id = extract_voice_file_id(voice_webhook_update)
    assert file_id == "voice_abc123"


def test_extract_callback_data(callback_webhook_update):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-10
    Automation ID: AT-FR-005-UNIT-10
    Test Level: Unit
    Description: extract_callback_data extracts data from callback_query.data.
    """
    data = extract_callback_data(callback_webhook_update)
    assert data == "run_abc:Полный отчёт"


# ─── MessageRouter Tests ───


@pytest.mark.asyncio
async def test_route_voice_message(message_router, voice_webhook_update):
    """
    Requirement ID: FR-001
    Test Case ID: TC-FR-001-04
    Automation ID: AT-FR-001-UNIT-04
    Test Level: Unit
    Description: MessageRouter routes voice update with handled=True and type='voice'.
    """
    result = await message_router.route(voice_webhook_update)

    assert result["handled"] is True
    assert result["type"] == "voice"
    assert "run_id" in result


@pytest.mark.asyncio
async def test_route_text_message(message_router, text_webhook_update):
    """
    Requirement ID: FR-002
    Test Case ID: TC-FR-002-06
    Automation ID: AT-FR-002-UNIT-06
    Test Level: Unit
    Description: MessageRouter routes text update with handled=True and type='text'.
    """
    result = await message_router.route(text_webhook_update)

    assert result["handled"] is True
    assert result["type"] == "text"
    assert "run_id" in result


@pytest.mark.asyncio
async def test_route_command(message_router, command_webhook_update):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-11
    Automation ID: AT-FR-005-UNIT-11
    Test Level: Unit
    Description: MessageRouter routes command update with handled=True and type='command'.
    """
    result = await message_router.route(command_webhook_update)

    assert result["handled"] is True
    assert result["type"] == "command"


@pytest.mark.asyncio
async def test_route_callback(message_router, callback_webhook_update):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-12
    Automation ID: AT-FR-005-UNIT-12
    Test Level: Unit
    Description: MessageRouter routes callback update with handled=True and type='callback'.
    """
    result = await message_router.route(callback_webhook_update)

    assert result["handled"] is True
    assert result["type"] == "callback"


@pytest.mark.asyncio
async def test_route_empty_update(message_router, empty_webhook_update):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-13
    Automation ID: AT-FR-005-UNIT-13
    Test Level: Unit
    Description: MessageRouter returns handled=False for an empty update.
    """
    result = await message_router.route(empty_webhook_update)

    assert result["handled"] is False


@pytest.mark.asyncio
async def test_route_unknown_command(message_router):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-14
    Automation ID: AT-FR-005-UNIT-14
    Test Level: Unit
    Description: MessageRouter returns error for an unknown command.
    """
    update = WebhookUpdate(
        update_id=9999,
        message={
            "message_id": 99,
            "from": {"id": 123, "is_bot": False, "first_name": "Test"},
            "chat": {"id": 456, "type": "private"},
            "text": "/unknowncmd",
        },
    )

    result = await message_router.route(update)

    assert result["handled"] is True
    assert result["type"] == "command"
    assert result.get("error") == "unknown"
