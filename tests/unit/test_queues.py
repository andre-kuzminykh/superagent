"""Unit tests for InMemoryQueue."""
from __future__ import annotations

import asyncio
import pytest


# ─── InMemoryQueue Tests ───


@pytest.mark.asyncio
async def test_publish_and_consume(in_memory_queue):
    """
    Requirement ID: NFR-007
    Test Case ID: TC-NFR-007-01
    Automation ID: AT-NFR-007-UNIT-01
    Test Level: Unit
    Description: Publishing a message then consuming it returns the same payload.
    """
    payload = {"run_id": "run_001", "action": "start"}
    await in_memory_queue.publish("tasks", payload)

    msg = await in_memory_queue.consume("tasks")

    assert msg.topic == "tasks"
    assert msg.payload == payload


@pytest.mark.asyncio
async def test_subscribe_handler_called(in_memory_queue):
    """
    Requirement ID: NFR-007
    Test Case ID: TC-NFR-007-02
    Automation ID: AT-NFR-007-UNIT-02
    Test Level: Unit
    Description: A subscribed handler is called when a message is published to the topic.
    """
    received = []

    async def handler(msg):
        received.append(msg)

    in_memory_queue.subscribe("events", handler)
    await in_memory_queue.publish("events", {"type": "progress", "step": 1})

    assert len(received) == 1
    assert received[0].payload["type"] == "progress"


@pytest.mark.asyncio
async def test_qsize_tracks_messages(in_memory_queue):
    """
    Requirement ID: NFR-007
    Test Case ID: TC-NFR-007-03
    Automation ID: AT-NFR-007-UNIT-03
    Test Level: Unit
    Description: qsize reflects the number of unconsumed messages in the queue.
    """
    assert in_memory_queue.qsize("jobs") == 0

    await in_memory_queue.publish("jobs", {"id": 1})
    await in_memory_queue.publish("jobs", {"id": 2})

    assert in_memory_queue.qsize("jobs") == 2

    await in_memory_queue.consume("jobs")

    assert in_memory_queue.qsize("jobs") == 1


@pytest.mark.asyncio
async def test_separate_topics(in_memory_queue):
    """
    Requirement ID: NFR-007
    Test Case ID: TC-NFR-007-04
    Automation ID: AT-NFR-007-UNIT-04
    Test Level: Unit
    Description: Messages published to different topics are consumed independently.
    """
    await in_memory_queue.publish("topic_a", {"data": "alpha"})
    await in_memory_queue.publish("topic_b", {"data": "beta"})

    msg_a = await in_memory_queue.consume("topic_a")
    msg_b = await in_memory_queue.consume("topic_b")

    assert msg_a.payload["data"] == "alpha"
    assert msg_b.payload["data"] == "beta"
    assert in_memory_queue.qsize("topic_a") == 0
    assert in_memory_queue.qsize("topic_b") == 0
