"""Integration tests for runtime execution with step critic.

Tests the pipeline: actions -> runtime executor with critic -> critic evaluates each step.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock

from app.models.state_models import (
    ActionType, AtomicAction, CriticResult, CriticVerdict,
    InputModality, RunState, RunStatus,
)
from app.orchestrator.critic import StepCritic
from app.orchestrator.runtime_executor import RuntimeExecutor


pytestmark = pytest.mark.asyncio


def _make_llm_actions(count: int) -> list[AtomicAction]:
    """Helper to create a list of LLM-type actions."""
    return [
        AtomicAction(
            action_id=f"action_{i}",
            action_type=ActionType.LLM,
            description=f"LLM task {i}",
            success_criteria=f"Task {i} done",
        )
        for i in range(1, count + 1)
    ]


def _make_run_state() -> RunState:
    """Helper to create a minimal RunState for execution."""
    return RunState(
        run_id="test-run-001",
        user_id="user_1",
        chat_id="chat_1",
        thread_id="thread_1",
        input_modality=InputModality.TEXT,
        raw_input="test input",
        transcript="test input",
    )


class TestExecuteAllLlmActionsPass:

    async def test_execute_all_llm_actions_pass(self, runtime_executor):
        """
        Requirement ID: FR-5
        Test Case ID: TC-FR-5-INT-01
        Automation ID: AT-FR-5-INT-01
        Test Level: Integration
        Description: When all actions are LLM type and produce valid output,
        the executor completes and critic log has all PASS verdicts.
        """
        state = _make_run_state()
        actions = _make_llm_actions(3)

        result_state = await runtime_executor.execute_actions(state, actions)

        assert result_state.execution_status == RunStatus.COMPLETED
        assert len(result_state.critic_log) == 3
        assert all(
            cr.verdict == CriticVerdict.PASS for cr in result_state.critic_log
        )


class TestExecuteWithUserInputInterrupts:

    async def test_execute_with_user_input_interrupts(self, runtime_executor):
        """
        Requirement ID: FR-5
        Test Case ID: TC-FR-5-INT-02
        Automation ID: AT-FR-5-INT-02
        Test Level: Integration
        Description: When an action list contains a USER_INPUT action in the middle,
        execution is INTERRUPTED at that point and does not proceed further.
        """
        state = _make_run_state()
        actions = [
            AtomicAction(
                action_id="action_1",
                action_type=ActionType.LLM,
                description="Prepare data",
                success_criteria="Data prepared",
            ),
            AtomicAction(
                action_id="action_2",
                action_type=ActionType.USER_INPUT,
                description="Ask user for clarification",
                success_criteria="User responded",
            ),
            AtomicAction(
                action_id="action_3",
                action_type=ActionType.LLM,
                description="Continue processing",
                success_criteria="Processing done",
            ),
        ]

        result_state = await runtime_executor.execute_actions(state, actions)

        assert result_state.execution_status == RunStatus.INTERRUPTED
        assert result_state.current_action_index == 1
        # Only one action executed before interrupt, so only one critic entry
        assert len(result_state.critic_log) == 1


class TestCriticRetryThenPass:

    async def test_critic_retry_then_pass(self):
        """
        Requirement ID: FR-8
        Test Case ID: TC-FR-8-INT-01
        Automation ID: AT-FR-8-INT-01
        Test Level: Integration
        Description: When the critic returns RETRY on the first evaluation and
        PASS on the second, the executor completes successfully.
        """
        mock_critic = StepCritic()
        call_count = 0

        async def mock_evaluate(action, result, state):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return CriticResult(verdict=CriticVerdict.RETRY, score=0.3)
            return CriticResult(verdict=CriticVerdict.PASS, score=0.9)

        mock_critic.evaluate_step = mock_evaluate
        executor = RuntimeExecutor(critic=mock_critic)

        state = _make_run_state()
        actions = _make_llm_actions(1)

        result_state = await executor.execute_actions(state, actions)

        assert result_state.execution_status == RunStatus.COMPLETED
        assert call_count >= 2


class TestCriticEscalateStopsExecution:

    async def test_critic_escalate_stops_execution(self):
        """
        Requirement ID: FR-9
        Test Case ID: TC-FR-9-INT-01
        Automation ID: AT-FR-9-INT-01
        Test Level: Integration
        Description: When the critic returns ESCALATE, the executor sets the
        run status to ESCALATED and stops execution immediately.
        """
        mock_critic = StepCritic()

        async def mock_evaluate(action, result, state):
            return CriticResult(
                verdict=CriticVerdict.ESCALATE,
                score=0.0,
                root_cause="Critical failure detected",
            )

        mock_critic.evaluate_step = mock_evaluate
        executor = RuntimeExecutor(critic=mock_critic)

        state = _make_run_state()
        actions = _make_llm_actions(3)

        result_state = await executor.execute_actions(state, actions)

        assert result_state.execution_status == RunStatus.ESCALATED
        assert result_state.error_message == "Critical failure detected"


class TestExecutionLogsAllSteps:

    async def test_execution_logs_all_steps(self, runtime_executor):
        """
        Requirement ID: NFR-7
        Test Case ID: TC-NFR-7-INT-01
        Automation ID: AT-NFR-7-INT-01
        Test Level: Integration
        Description: After execution of multiple actions, the critic_log contains
        entries for each non-USER_INPUT action that was executed.
        """
        state = _make_run_state()
        actions = [
            AtomicAction(
                action_id="a1",
                action_type=ActionType.LLM,
                description="Step 1",
                success_criteria="done",
            ),
            AtomicAction(
                action_id="a2",
                action_type=ActionType.TOOL,
                description="Step 2",
                tool_name="web_search",
                success_criteria="done",
            ),
            AtomicAction(
                action_id="a3",
                action_type=ActionType.LLM,
                description="Step 3",
                success_criteria="done",
            ),
        ]

        result_state = await runtime_executor.execute_actions(state, actions)

        assert result_state.execution_status == RunStatus.COMPLETED
        assert len(result_state.critic_log) == len(actions)
        for entry in result_state.critic_log:
            assert entry.verdict in (
                CriticVerdict.PASS, CriticVerdict.RETRY, CriticVerdict.REPAIR,
            )
