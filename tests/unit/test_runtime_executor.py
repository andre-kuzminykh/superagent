"""Unit tests for RuntimeExecutor."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch

from app.models.state_models import (
    AtomicAction, ActionType, RunStatus,
    CriticResult, CriticVerdict, ErrorClass,
)


# ─── RuntimeExecutor Tests ───


@pytest.mark.asyncio
async def test_execute_actions_completes(runtime_executor, sample_run_state):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-01
    Automation ID: AT-FR-005-UNIT-01
    Test Level: Unit
    Description: execute_actions sets status to COMPLETED when all LLM actions succeed.
    """
    actions = [
        AtomicAction(action_id="a1", action_type=ActionType.LLM, description="Step 1"),
        AtomicAction(action_id="a2", action_type=ActionType.LLM, description="Step 2"),
    ]

    result_state = await runtime_executor.execute_actions(sample_run_state, actions)

    assert result_state.execution_status == RunStatus.COMPLETED


@pytest.mark.asyncio
async def test_execute_actions_interrupts_on_user_input(runtime_executor, sample_run_state):
    """
    Requirement ID: FR-009
    Test Case ID: TC-FR-009-01
    Automation ID: AT-FR-009-UNIT-01
    Test Level: Unit
    Description: execute_actions sets status to INTERRUPTED when a USER_INPUT action is encountered.
    """
    actions = [
        AtomicAction(action_id="a1", action_type=ActionType.LLM, description="Step 1"),
        AtomicAction(
            action_id="a2",
            action_type=ActionType.USER_INPUT,
            description="Ask user for clarification",
        ),
        AtomicAction(action_id="a3", action_type=ActionType.LLM, description="Step 3"),
    ]

    result_state = await runtime_executor.execute_actions(sample_run_state, actions)

    assert result_state.execution_status == RunStatus.INTERRUPTED


@pytest.mark.asyncio
async def test_execute_actions_escalates_on_critic_escalate(sample_run_state):
    """
    Requirement ID: FR-010
    Test Case ID: TC-FR-010-01
    Automation ID: AT-FR-010-UNIT-01
    Test Level: Unit
    Description: execute_actions sets status to ESCALATED when critic returns ESCALATE verdict.
    """
    from app.orchestrator.runtime_executor import RuntimeExecutor

    mock_critic = AsyncMock()
    mock_critic.evaluate_step = AsyncMock(return_value=CriticResult(
        verdict=CriticVerdict.ESCALATE,
        score=0.0,
        root_cause="Unrecoverable error in tool execution",
    ))
    executor = RuntimeExecutor(critic=mock_critic)

    actions = [
        AtomicAction(action_id="a1", action_type=ActionType.TOOL, description="Call tool",
                     tool_name="web_search"),
    ]

    result_state = await executor.execute_actions(sample_run_state, actions)

    assert result_state.execution_status == RunStatus.ESCALATED
    assert result_state.error_message != ""


@pytest.mark.asyncio
async def test_execute_actions_fails_on_critic_repair(sample_run_state):
    """
    Requirement ID: FR-010
    Test Case ID: TC-FR-010-02
    Automation ID: AT-FR-010-UNIT-02
    Test Level: Unit
    Description: execute_actions sets status to FAILED when critic returns REPAIR verdict.
    """
    from app.orchestrator.runtime_executor import RuntimeExecutor

    mock_critic = AsyncMock()
    mock_critic.evaluate_step = AsyncMock(return_value=CriticResult(
        verdict=CriticVerdict.REPAIR,
        score=0.1,
        root_cause="Generated code has structural issues",
        error_class=ErrorClass.CODEGEN_ERROR,
    ))
    executor = RuntimeExecutor(critic=mock_critic)

    actions = [
        AtomicAction(action_id="a1", action_type=ActionType.LLM, description="Generate code"),
    ]

    result_state = await executor.execute_actions(sample_run_state, actions)

    assert result_state.execution_status == RunStatus.FAILED


@pytest.mark.asyncio
async def test_execute_actions_retries_on_critic_retry(sample_run_state):
    """
    Requirement ID: FR-005
    Test Case ID: TC-FR-005-02
    Automation ID: AT-FR-005-UNIT-02
    Test Level: Unit
    Description: execute_actions retries on RETRY verdict and completes when critic passes.
    """
    from app.orchestrator.runtime_executor import RuntimeExecutor

    retry_result = CriticResult(verdict=CriticVerdict.RETRY, score=0.2, issues=["Flaky"])
    pass_result = CriticResult(verdict=CriticVerdict.PASS, score=0.9)

    mock_critic = AsyncMock()
    mock_critic.evaluate_step = AsyncMock(side_effect=[retry_result, pass_result])
    executor = RuntimeExecutor(critic=mock_critic)

    actions = [
        AtomicAction(action_id="a1", action_type=ActionType.LLM, description="Step 1"),
    ]

    result_state = await executor.execute_actions(sample_run_state, actions)

    assert result_state.execution_status == RunStatus.COMPLETED
    assert len(result_state.critic_log) == 2


@pytest.mark.asyncio
async def test_resume_continues_from_next_action(runtime_executor, sample_run_state):
    """
    Requirement ID: FR-009
    Test Case ID: TC-FR-009-02
    Automation ID: AT-FR-009-UNIT-02
    Test Level: Unit
    Description: resume skips already-completed actions and continues from the next one.
    """
    actions = [
        AtomicAction(action_id="a1", action_type=ActionType.LLM, description="Step 1"),
        AtomicAction(
            action_id="a2",
            action_type=ActionType.USER_INPUT,
            description="Ask user",
        ),
        AtomicAction(action_id="a3", action_type=ActionType.LLM, description="Step 3"),
    ]

    sample_run_state.atomic_actions = actions
    # Simulate having been interrupted at action index 1
    sample_run_state.current_action_index = 1
    sample_run_state.execution_status = RunStatus.INTERRUPTED

    result_state = await runtime_executor.resume(sample_run_state, "user response")

    assert result_state.execution_status == RunStatus.COMPLETED
