"""Unit tests for StepCritic and BuildCritic."""
from __future__ import annotations

import pytest

from app.models.state_models import (
    AtomicAction, ActionType, CriticVerdict, ErrorClass,
)


# ─── StepCritic Tests ───


@pytest.mark.asyncio
async def test_step_critic_pass_on_valid_result(step_critic, sample_run_state):
    """
    Requirement ID: FR-008
    Test Case ID: TC-FR-008-01
    Automation ID: AT-FR-008-UNIT-01
    Test Level: Unit
    Description: StepCritic returns PASS with score >= 0.5 when action result contains valid output.
    """
    action = AtomicAction(
        action_id="a1",
        action_type=ActionType.LLM,
        description="Generate summary",
        success_criteria="Non-empty summary",
    )
    result = {"output": "Here is the summary of findings."}

    critic_result = await step_critic.evaluate_step(action, result, sample_run_state)

    assert critic_result.verdict == CriticVerdict.PASS
    assert critic_result.score >= 0.5


@pytest.mark.asyncio
async def test_step_critic_retry_on_error(step_critic, sample_run_state):
    """
    Requirement ID: FR-008
    Test Case ID: TC-FR-008-02
    Automation ID: AT-FR-008-UNIT-02
    Test Level: Unit
    Description: StepCritic returns RETRY when result contains an error key.
    """
    action = AtomicAction(
        action_id="a1",
        action_type=ActionType.TOOL,
        description="Search web",
        tool_name="web_search",
    )
    result = {"error": "ConnectionTimeout: request timed out"}

    critic_result = await step_critic.evaluate_step(action, result, sample_run_state)

    assert critic_result.verdict == CriticVerdict.RETRY
    assert critic_result.score == 0.0
    assert len(critic_result.issues) > 0


@pytest.mark.asyncio
async def test_step_critic_low_score_on_empty_output(step_critic, sample_run_state):
    """
    Requirement ID: FR-008
    Test Case ID: TC-FR-008-03
    Automation ID: AT-FR-008-UNIT-03
    Test Level: Unit
    Description: StepCritic assigns score < 0.5 and returns RETRY when output is empty.
    """
    action = AtomicAction(
        action_id="a1",
        action_type=ActionType.LLM,
        description="Generate report",
    )
    result = {"output": ""}

    critic_result = await step_critic.evaluate_step(action, result, sample_run_state)

    assert critic_result.score < 0.5
    assert critic_result.verdict == CriticVerdict.RETRY


@pytest.mark.asyncio
async def test_step_critic_pass_with_output_present(step_critic, sample_run_state):
    """
    Requirement ID: FR-008
    Test Case ID: TC-FR-008-04
    Automation ID: AT-FR-008-UNIT-04
    Test Level: Unit
    Description: StepCritic returns PASS when result has non-empty output.
    """
    action = AtomicAction(
        action_id="a1",
        action_type=ActionType.LLM,
        description="Synthesize data",
    )
    result = {"output": "Synthesized data with 5 key points."}

    critic_result = await step_critic.evaluate_step(action, result, sample_run_state)

    assert critic_result.verdict == CriticVerdict.PASS
    assert critic_result.score >= 0.5


# ─── BuildCritic Tests ───


@pytest.mark.asyncio
async def test_build_critic_pass_on_valid_files(build_critic, sample_generated_files):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-01
    Automation ID: AT-FR-012-UNIT-01
    Test Level: Unit
    Description: BuildCritic returns PASS when all 4 required files are present and syntactically valid.
    """
    critic_result = await build_critic.evaluate_build(files=sample_generated_files)

    assert critic_result.verdict == CriticVerdict.PASS
    assert critic_result.score == 1.0


@pytest.mark.asyncio
async def test_build_critic_repair_on_missing_files(build_critic):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-01
    Automation ID: AT-FR-011-UNIT-01
    Test Level: Unit
    Description: BuildCritic returns REPAIR with CODEGEN_ERROR when required files are missing.
    """
    incomplete_files = {
        "state.py": "class State: pass\n",
        "nodes.py": "def step(): pass\n",
    }

    critic_result = await build_critic.evaluate_build(files=incomplete_files)

    assert critic_result.verdict == CriticVerdict.REPAIR
    assert critic_result.error_class == ErrorClass.CODEGEN_ERROR
    assert critic_result.score == 0.0


@pytest.mark.asyncio
async def test_build_critic_repair_on_syntax_error(build_critic):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-02
    Automation ID: AT-FR-012-UNIT-02
    Test Level: Unit
    Description: BuildCritic returns REPAIR when a file has a syntax error.
    """
    broken_nodes = "def step_1(state):\n    return {1:}\n"
    files_with_real_syntax_error = {
        "state.py": "class WorkflowState: pass\n",
        "nodes.py": broken_nodes,
        "graph.py": "print('graph')\n",
        "run.py": "print('ok')\n",
    }
    critic_result = await build_critic.evaluate_build(
        files=files_with_real_syntax_error
    )

    assert critic_result.verdict == CriticVerdict.REPAIR
    assert critic_result.error_class == ErrorClass.CODEGEN_ERROR
    assert len(critic_result.issues) > 0


@pytest.mark.asyncio
async def test_build_critic_repair_on_traceback(build_critic, sample_generated_files):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-02
    Automation ID: AT-FR-011-UNIT-02
    Test Level: Unit
    Description: BuildCritic returns REPAIR when a traceback is provided.
    """
    traceback = "Traceback (most recent call last):\n  File 'run.py'\nRuntimeError: failed"

    critic_result = await build_critic.evaluate_build(
        files=sample_generated_files, traceback=traceback
    )

    assert critic_result.verdict == CriticVerdict.REPAIR
    assert critic_result.score < 1.0
    assert len(critic_result.issues) > 0


# ─── _classify_traceback Tests ───


def test_classify_traceback_syntax(build_critic):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-03
    Automation ID: AT-FR-011-UNIT-03
    Test Level: Unit
    Description: _classify_traceback returns CODEGEN_ERROR for SyntaxError tracebacks.
    """
    result = build_critic._classify_traceback("SyntaxError: invalid syntax at line 5")
    assert result == ErrorClass.CODEGEN_ERROR


def test_classify_traceback_import(build_critic):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-04
    Automation ID: AT-FR-011-UNIT-04
    Test Level: Unit
    Description: _classify_traceback returns CODEGEN_ERROR for ImportError tracebacks.
    """
    result = build_critic._classify_traceback("ImportError: No module named 'missing_module'")
    assert result == ErrorClass.CODEGEN_ERROR


def test_classify_traceback_routing(build_critic):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-05
    Automation ID: AT-FR-011-UNIT-05
    Test Level: Unit
    Description: _classify_traceback returns ROUTING_ERROR for routing-related tracebacks.
    """
    result = build_critic._classify_traceback("Error: routing failed for node 'step_2'")
    assert result == ErrorClass.ROUTING_ERROR


def test_classify_traceback_recursion(build_critic):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-06
    Automation ID: AT-FR-011-UNIT-06
    Test Level: Unit
    Description: _classify_traceback returns INFINITE_LOOP_RISK for recursion tracebacks.
    """
    result = build_critic._classify_traceback("RecursionError: maximum recursion depth exceeded")
    assert result == ErrorClass.INFINITE_LOOP_RISK


def test_classify_traceback_tool(build_critic):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-07
    Automation ID: AT-FR-011-UNIT-07
    Test Level: Unit
    Description: _classify_traceback returns TOOL_CONTRACT_ERROR for tool-related tracebacks.
    """
    result = build_critic._classify_traceback("Error: tool 'web_search' returned invalid schema")
    assert result == ErrorClass.TOOL_CONTRACT_ERROR


def test_classify_traceback_default(build_critic):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-08
    Automation ID: AT-FR-011-UNIT-08
    Test Level: Unit
    Description: _classify_traceback returns RUNTIME_ERROR for unknown tracebacks.
    """
    result = build_critic._classify_traceback("ValueError: something unexpected happened")
    assert result == ErrorClass.RUNTIME_ERROR
