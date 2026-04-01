"""Shared test fixtures for all test levels."""
from __future__ import annotations

import uuid
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.models.state_models import (
    RunState, RunStatus, InputModality, ExecutionMode, ActionType,
    NormalizedGoal, AtomicAction, PlanStep, Plan, ToolDefinition,
    ToolBinding, InterruptPayload, CriticResult, CriticVerdict,
    RepairAttempt, Artifact, ErrorClass, ResponseType,
)
from app.telegram.bot import TelegramBot
from app.telegram.webhook import WebhookUpdate
from app.telegram.message_router import MessageRouter
from app.orchestrator.run_manager import RunManager
from app.orchestrator.planner import Planner
from app.orchestrator.decomposer import Decomposer
from app.orchestrator.tool_registry import ToolRegistry
from app.orchestrator.workflow_compiler import WorkflowCompiler
from app.orchestrator.runtime_executor import RuntimeExecutor
from app.orchestrator.critic import StepCritic, BuildCritic
from app.orchestrator.repair import RepairService
from app.orchestrator.artifact_service import ArtifactService
from app.infra.sandbox import Sandbox
from app.infra.queues import InMemoryQueue


# ─── Run State Fixtures ───

@pytest.fixture
def run_id():
    return str(uuid.uuid4())


@pytest.fixture
def sample_normalized_goal():
    return NormalizedGoal(
        goal="Составь отчёт по рынку электромобилей в Саудовской Аравии",
        deliverable="Google Docs report",
        constraints=["На русском языке", "С источниками"],
        ambiguities=[],
    )


@pytest.fixture
def sample_normalized_goal_with_ambiguities():
    return NormalizedGoal(
        goal="Сделай отчёт",
        deliverable="",
        constraints=[],
        ambiguities=["Какой рынок?", "Какой формат?"],
    )


@pytest.fixture
def sample_atomic_actions():
    return [
        AtomicAction(
            action_id="action_1",
            action_type=ActionType.LLM,
            description="Identify subtopics for EV market research",
            success_criteria="List of 5+ subtopics",
        ),
        AtomicAction(
            action_id="action_2",
            action_type=ActionType.TOOL,
            description="Search for market data",
            tool_name="web_search",
            tool_params={"query": "EV market Saudi Arabia 2024"},
            success_criteria="At least 3 sources found",
            dependencies=["action_1"],
        ),
        AtomicAction(
            action_id="action_3",
            action_type=ActionType.LLM,
            description="Synthesize report",
            success_criteria="Report with introduction, body, conclusion",
            dependencies=["action_2"],
        ),
        AtomicAction(
            action_id="action_4",
            action_type=ActionType.TOOL,
            description="Write to Google Docs",
            tool_name="google_docs_write",
            tool_params={"title": "EV Market Report"},
            success_criteria="Document created with URL",
            dependencies=["action_3"],
        ),
    ]


@pytest.fixture
def sample_plan(sample_normalized_goal, sample_atomic_actions):
    return Plan(
        execution_mode=ExecutionMode.EXECUTE_TASK,
        steps=[
            PlanStep(
                step_id="step_1",
                description="Research and write report",
                actions=sample_atomic_actions,
                success_criteria="Report delivered",
            )
        ],
        required_tools=["web_search", "google_docs_write"],
        clarifications=[],
    )


@pytest.fixture
def sample_run_state(run_id, sample_normalized_goal):
    return RunState(
        run_id=run_id,
        user_id="user_123",
        chat_id="chat_456",
        thread_id=f"thread_chat_456_{run_id}",
        input_modality=InputModality.TEXT,
        raw_input="Составь отчёт по рынку электромобилей в Саудовской Аравии",
        transcript="Составь отчёт по рынку электромобилей в Саудовской Аравии",
        normalized_goal=sample_normalized_goal,
        execution_status=RunStatus.RECEIVED,
    )


@pytest.fixture
def sample_voice_run_state(run_id):
    return RunState(
        run_id=run_id,
        user_id="user_123",
        chat_id="chat_456",
        thread_id=f"thread_chat_456_{run_id}",
        input_modality=InputModality.VOICE,
        voice_file_url="https://api.telegram.org/file/voice_123",
        execution_status=RunStatus.RECEIVED,
    )


@pytest.fixture
def sample_tool_definitions():
    return [
        ToolDefinition(
            tool_name="web_search",
            category="retrieve",
            description="Search the web for information",
            input_schema={"query": "string"},
            output_schema={"results": "list[string]"},
            required_scopes=["web_access"],
        ),
        ToolDefinition(
            tool_name="google_docs_write",
            category="execution",
            description="Write content to Google Docs",
            input_schema={"title": "string", "content": "string"},
            output_schema={"url": "string"},
            required_scopes=["google_docs_write"],
        ),
        ToolDefinition(
            tool_name="request_user_input",
            category="human",
            description="Request input from user",
            input_schema={"question": "string", "response_type": "string"},
            output_schema={"response": "string"},
            required_scopes=[],
        ),
        ToolDefinition(
            tool_name="url_reader",
            category="retrieve",
            description="Read content from a URL",
            input_schema={"url": "string"},
            output_schema={"content": "string"},
            required_scopes=["web_access"],
        ),
    ]


@pytest.fixture
def sample_interrupt_payload():
    return InterruptPayload(
        response_type=ResponseType.CHOICE,
        question="Какой формат отчёта предпочитаете?",
        choices=["Полный отчёт", "Краткая сводка", "Презентация"],
        affected_state_fields=["deliverable"],
    )


@pytest.fixture
def sample_generated_files():
    return {
        "state.py": 'from typing import TypedDict\n\nclass WorkflowState(TypedDict, total=False):\n    input_text: str\n    result: str\n',
        "nodes.py": 'from state import WorkflowState\n\ndef step_1(state: WorkflowState) -> dict:\n    return {"result": "done"}\n',
        "graph.py": 'from langgraph.graph import StateGraph, START, END\nfrom state import WorkflowState\nfrom nodes import step_1\n\nbuilder = StateGraph(WorkflowState)\nbuilder.add_node("step_1", step_1)\nbuilder.add_edge(START, "step_1")\nbuilder.add_edge("step_1", END)\ngraph = builder.compile()\n',
        "run.py": 'from graph import graph\nresult = graph.invoke({"input_text": "test"})\nprint(result)\n',
    }


@pytest.fixture
def sample_generated_files_with_syntax_error():
    return {
        "state.py": "class WorkflowState: pass\n",
        "nodes.py": "def step_1(state):\n    return {1:}\n",  # SyntaxError: expression expected
        "graph.py": "print('graph')\n",
        "run.py": "print('ok')\n",
    }


# ─── Webhook Fixtures ───

@pytest.fixture
def voice_webhook_update():
    return WebhookUpdate(
        update_id=1001,
        message={
            "message_id": 42,
            "from": {"id": 123, "is_bot": False, "first_name": "Test"},
            "chat": {"id": 456, "type": "private"},
            "voice": {"file_id": "voice_abc123", "duration": 5},
        },
    )


@pytest.fixture
def text_webhook_update():
    return WebhookUpdate(
        update_id=1002,
        message={
            "message_id": 43,
            "from": {"id": 123, "is_bot": False, "first_name": "Test"},
            "chat": {"id": 456, "type": "private"},
            "text": "Составь отчёт по рынку",
        },
    )


@pytest.fixture
def command_webhook_update():
    return WebhookUpdate(
        update_id=1003,
        message={
            "message_id": 44,
            "from": {"id": 123, "is_bot": False, "first_name": "Test"},
            "chat": {"id": 456, "type": "private"},
            "text": "/status",
        },
    )


@pytest.fixture
def callback_webhook_update():
    return WebhookUpdate(
        update_id=1004,
        callback_query={
            "id": "cb_001",
            "from": {"id": 123, "is_bot": False, "first_name": "Test"},
            "message": {
                "message_id": 45,
                "chat": {"id": 456, "type": "private"},
            },
            "data": "run_abc:Полный отчёт",
        },
    )


@pytest.fixture
def empty_webhook_update():
    return WebhookUpdate(update_id=1005)


# ─── Service Fixtures ───

@pytest.fixture
def run_manager():
    return RunManager()


@pytest.fixture
def planner():
    return Planner()


@pytest.fixture
def decomposer():
    return Decomposer()


@pytest.fixture
def tool_registry(sample_tool_definitions):
    registry = ToolRegistry()
    for tool in sample_tool_definitions:
        registry.register(tool)
    return registry


@pytest.fixture
def step_critic():
    return StepCritic()


@pytest.fixture
def build_critic():
    return BuildCritic()


@pytest.fixture
def sandbox():
    return Sandbox(timeout=10)


@pytest.fixture
def repair_service(build_critic, sandbox):
    return RepairService(build_critic=build_critic, sandbox=sandbox)


@pytest.fixture
def workflow_compiler():
    return WorkflowCompiler()


@pytest.fixture
def runtime_executor(step_critic):
    return RuntimeExecutor(critic=step_critic)


@pytest.fixture
def artifact_service():
    return ArtifactService()


@pytest.fixture
def telegram_bot():
    return TelegramBot(token="test_token_123")


@pytest.fixture
def message_router(telegram_bot):
    return MessageRouter(bot=telegram_bot)


@pytest.fixture
def in_memory_queue():
    return InMemoryQueue()


# ─── Artifact Fixtures ───

@pytest.fixture
def sample_artifact():
    return Artifact(
        artifact_id="artifact_001",
        artifact_type="report",
        content={
            "title": "EV Market Report: Saudi Arabia",
            "body": "This report analyzes the electric vehicle market...",
            "sources": [
                "https://example.com/ev-report-1",
                "https://example.com/ev-report-2",
            ],
        },
        delivery_status="created",
    )


# ─── Critic Fixtures ───

@pytest.fixture
def passing_critic_result():
    return CriticResult(verdict=CriticVerdict.PASS, score=0.95)


@pytest.fixture
def failing_critic_result():
    return CriticResult(
        verdict=CriticVerdict.REPAIR,
        score=0.1,
        issues=["Syntax error in nodes.py"],
        error_class=ErrorClass.CODEGEN_ERROR,
        root_cause="SyntaxError: invalid syntax",
        fix_strategy=["Fix missing comma in dict literal"],
        files_to_change=["nodes.py"],
        tests_to_run=["compile", "import"],
    )
