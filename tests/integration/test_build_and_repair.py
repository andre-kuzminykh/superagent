"""Integration tests for build critic and repair loop.

Tests the pipeline: generated code -> build critic -> repair loop -> validated output.
"""
from __future__ import annotations

import pytest

from app.models.state_models import CriticVerdict, ErrorClass


pytestmark = pytest.mark.asyncio


class TestValidFilesPassBuildCritic:

    async def test_valid_files_pass_build_critic(
        self, build_critic, sample_generated_files,
    ):
        """
        Requirement ID: FR-11
        Test Case ID: TC-FR-11-INT-01
        Automation ID: AT-FR-11-INT-01
        Test Level: Integration
        Description: When all generated files are syntactically valid and complete,
        BuildCritic returns PASS and no repair is needed.
        """
        result = await build_critic.evaluate_build(files=sample_generated_files)

        assert result.verdict == CriticVerdict.PASS
        assert result.score == 1.0
        assert result.issues == []


class TestSyntaxErrorTriggersRepair:

    async def test_syntax_error_triggers_repair(self, build_critic):
        """
        Requirement ID: FR-12
        Test Case ID: TC-FR-12-INT-04
        Automation ID: AT-FR-12-INT-04
        Test Level: Integration
        Description: When files contain a syntax error, BuildCritic detects it
        and returns a REPAIR verdict with the offending file listed.
        """
        files_with_error = {
            "state.py": "from typing import TypedDict\n\nclass WorkflowState(TypedDict, total=False):\n    input_text: str\n",
            "nodes.py": "def step_1(state):\n    return {\"result\": \n",  # Unterminated dict
            "graph.py": "from langgraph.graph import StateGraph\n",
            "run.py": 'print("ok")\n',
        }

        result = await build_critic.evaluate_build(files=files_with_error)

        assert result.verdict == CriticVerdict.REPAIR
        assert result.score == 0.0
        assert result.error_class == ErrorClass.CODEGEN_ERROR
        assert len(result.issues) >= 1
        assert any("nodes.py" in issue for issue in result.issues)
        assert "nodes.py" in result.files_to_change


class TestRepairLoopWithValidFilesSucceeds:

    async def test_repair_loop_with_valid_files_succeeds(
        self, repair_service, sample_generated_files,
    ):
        """
        Requirement ID: NFR-10
        Test Case ID: TC-NFR-10-INT-01
        Automation ID: AT-NFR-10-INT-01
        Test Level: Integration
        Description: When repair_loop is called with valid files, it succeeds
        immediately with no repair attempts needed.
        """
        files, attempts, success = await repair_service.repair_loop(
            files=sample_generated_files,
        )

        assert success is True
        assert len(attempts) == 0
        assert set(files.keys()) == {"state.py", "nodes.py", "graph.py", "run.py"}


class TestRepairLoopRecordsAttempts:

    async def test_repair_loop_records_attempts(self, repair_service):
        """
        Requirement ID: NFR-11
        Test Case ID: TC-NFR-11-INT-01
        Automation ID: AT-NFR-11-INT-01
        Test Level: Integration
        Description: When the repair loop processes files with issues, the attempts
        list is populated with RepairAttempt records tracking each iteration.
        """
        files_with_error = {
            "state.py": "from typing import TypedDict\n\nclass WorkflowState(TypedDict, total=False):\n    input_text: str\n",
            "nodes.py": "def step_1(state):\n    return {\"result\": \n",  # Unterminated dict
            "graph.py": "from langgraph.graph import StateGraph\n",
            "run.py": 'print("ok")\n',
        }

        files, attempts, success = await repair_service.repair_loop(
            files=files_with_error,
        )

        assert len(attempts) > 0
        for attempt in attempts:
            assert attempt.attempt_number >= 1
            assert attempt.error_class is not None


class TestSandboxValidatesCompilation:

    async def test_sandbox_validates_compilation(
        self, sandbox, sample_generated_files,
    ):
        """
        Requirement ID: FR-12
        Test Case ID: TC-FR-12-INT-05
        Automation ID: AT-FR-12-INT-05
        Test Level: Integration
        Description: Sandbox.compile_check on each generated file returns success
        for syntactically valid Python code.
        """
        for filename, code in sample_generated_files.items():
            result = sandbox.compile_check(code)
            assert result.success, (
                f"compile_check failed for {filename}: {result.stderr}"
            )
            assert result.return_code == 0
