"""Integration tests for Telegram webhook routing.

Tests the pipeline: webhook update -> message router -> bot handlers.
"""
from __future__ import annotations

import pytest

from app.telegram.webhook import WebhookUpdate


pytestmark = pytest.mark.asyncio


class TestVoiceUpdateRoutedToVoiceHandler:

    async def test_voice_update_routed_to_voice_handler(
        self, message_router, voice_webhook_update,
    ):
        """
        Requirement ID: FR-1
        Test Case ID: TC-FR-1-INT-02
        Automation ID: AT-FR-1-INT-02
        Test Level: Integration
        Description: A voice webhook update is routed through MessageRouter to the
        voice handler, returning handled=True, type='voice', and a run_id.
        """
        result = await message_router.route(voice_webhook_update)

        assert result["handled"] is True
        assert result["type"] == "voice"
        assert "run_id" in result
        assert result["run_id"]


class TestTextUpdateRoutedToTextHandler:

    async def test_text_update_routed_to_text_handler(
        self, message_router, text_webhook_update,
    ):
        """
        Requirement ID: FR-1
        Test Case ID: TC-FR-1-INT-03
        Automation ID: AT-FR-1-INT-03
        Test Level: Integration
        Description: A text webhook update is routed through MessageRouter to the
        text handler, returning handled=True and type='text'.
        """
        result = await message_router.route(text_webhook_update)

        assert result["handled"] is True
        assert result["type"] == "text"
        assert "run_id" in result
        assert result["run_id"]


class TestCommandUpdateRoutedToCommandHandler:

    async def test_command_update_routed_to_command_handler(
        self, message_router, command_webhook_update,
    ):
        """
        Requirement ID: FR-5
        Test Case ID: TC-FR-5-INT-03
        Automation ID: AT-FR-5-INT-03
        Test Level: Integration
        Description: A '/status' command webhook update is routed to the command
        handler, returning handled=True and type='command'.
        """
        result = await message_router.route(command_webhook_update)

        assert result["handled"] is True
        assert result["type"] == "command"
        assert result["command"] == "/status"


class TestCallbackUpdateRoutedToCallback:

    async def test_callback_update_routed_to_callback(
        self, message_router, callback_webhook_update,
    ):
        """
        Requirement ID: NFR-4
        Test Case ID: TC-NFR-4-INT-01
        Automation ID: AT-NFR-4-INT-01
        Test Level: Integration
        Description: A callback query webhook update with 'run_id:choice' format
        is routed to the callback handler, returning handled=True.
        """
        result = await message_router.route(callback_webhook_update)

        assert result["handled"] is True
        assert result["type"] == "callback"
        assert result["run_id"] == "run_abc"


class TestEmptyUpdateNotHandled:

    async def test_empty_update_not_handled(
        self, message_router, empty_webhook_update,
    ):
        """
        Requirement ID: NFR-5
        Test Case ID: TC-NFR-5-INT-01
        Automation ID: AT-NFR-5-INT-01
        Test Level: Integration
        Description: An empty webhook update (no message, no callback) is not
        handled by the router.
        """
        result = await message_router.route(empty_webhook_update)

        assert result["handled"] is False


class TestUnknownCommandSendsError:

    async def test_unknown_command_sends_error(self, message_router):
        """
        Requirement ID: NFR-5
        Test Case ID: TC-NFR-5-INT-02
        Automation ID: AT-NFR-5-INT-02
        Test Level: Integration
        Description: An unrecognized command is handled by the router, which
        sends an error response indicating the command is unknown.
        """
        update = WebhookUpdate(
            update_id=2000,
            message={
                "message_id": 100,
                "from": {"id": 123, "is_bot": False, "first_name": "Test"},
                "chat": {"id": 456, "type": "private"},
                "text": "/foobar",
            },
        )

        result = await message_router.route(update)

        assert result["handled"] is True
        assert result["type"] == "command"
        assert result.get("error") == "unknown"
