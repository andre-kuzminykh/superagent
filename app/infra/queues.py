"""Queue abstractions for async task processing."""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Awaitable


@dataclass
class QueueMessage:
    topic: str
    payload: dict[str, Any]
    message_id: str = ""


class InMemoryQueue:
    """Simple in-memory queue for development/testing."""

    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue[QueueMessage]] = {}
        self._handlers: dict[str, list[Callable[[QueueMessage], Awaitable[None]]]] = {}

    def get_queue(self, topic: str) -> asyncio.Queue[QueueMessage]:
        if topic not in self._queues:
            self._queues[topic] = asyncio.Queue()
        return self._queues[topic]

    async def publish(self, topic: str, payload: dict[str, Any], message_id: str = "") -> None:
        msg = QueueMessage(topic=topic, payload=payload, message_id=message_id)
        await self.get_queue(topic).put(msg)
        for handler in self._handlers.get(topic, []):
            await handler(msg)

    def subscribe(self, topic: str, handler: Callable[[QueueMessage], Awaitable[None]]) -> None:
        if topic not in self._handlers:
            self._handlers[topic] = []
        self._handlers[topic].append(handler)

    async def consume(self, topic: str) -> QueueMessage:
        return await self.get_queue(topic).get()

    def qsize(self, topic: str) -> int:
        if topic not in self._queues:
            return 0
        return self._queues[topic].qsize()
