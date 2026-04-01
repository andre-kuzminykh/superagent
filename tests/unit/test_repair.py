"""Unit tests for RepairService."""
from __future__ import annotations

import pytest

from app.models.state_models import ErrorClass


@pytest.fixture
def files_with_real_syntax_error():
    """Files where nodes.py has a genuine SyntaxError."""
    return {
        "state.py": "class WorkflowState: pass\n",
        "nodes.py": "def step_1(state):\n    return {1:}\n",  # SyntaxError: expression expected
        "graph.py": "print('graph')\n",
        "run.py": "print('ok')\n",
    }


# ─── RepairService Tests ───


@pytest.mark.asyncio
async def test_repair_loop_passes_immediately_on_valid_files(
    repair_service, sample_generated_files
):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-09
    Automation ID: AT-FR-011-UNIT-09
    Test Level: Unit
    Description: repair_loop returns success=True with no attempts when files are already valid.
    """
    files, attempts, success = await repair_service.repair_loop(
        files=sample_generated_files
    )

    assert success is True
    assert len(attempts) == 0
    assert set(files.keys()) == {"state.py", "nodes.py", "graph.py", "run.py"}


@pytest.mark.asyncio
async def test_repair_loop_detects_syntax_errors(
    repair_service, files_with_real_syntax_error
):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-03
    Automation ID: AT-FR-012-UNIT-03
    Test Level: Unit
    Description: repair_loop creates repair attempts when files contain syntax errors.
    """
    files, attempts, success = await repair_service.repair_loop(
        files=files_with_real_syntax_error
    )

    assert len(attempts) > 0


@pytest.mark.asyncio
async def test_repair_loop_max_attempts(
    repair_service, files_with_real_syntax_error
):
    """
    Requirement ID: NFR-011
    Test Case ID: TC-NFR-011-01
    Automation ID: AT-NFR-011-UNIT-01
    Test Level: Unit
    Description: repair_loop respects max_attempts and returns success=False when exhausted.
    """
    files, attempts, success = await repair_service.repair_loop(
        files=files_with_real_syntax_error
    )

    assert len(attempts) <= repair_service.max_attempts
    # Since _apply_repair is a placeholder that doesn't truly fix the code,
    # the loop should exhaust all attempts and return success=False.
    assert success is False


@pytest.mark.asyncio
async def test_repair_validates_after_each_patch(
    repair_service, files_with_real_syntax_error
):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-04
    Automation ID: AT-FR-012-UNIT-04
    Test Level: Unit
    Description: Each repair attempt records a validation_result string.
    """
    files, attempts, success = await repair_service.repair_loop(
        files=files_with_real_syntax_error
    )

    for attempt in attempts:
        assert attempt.validation_result != ""


@pytest.mark.asyncio
async def test_repair_attempt_records_error_class(
    repair_service, files_with_real_syntax_error
):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-10
    Automation ID: AT-FR-011-UNIT-10
    Test Level: Unit
    Description: Each repair attempt records the correct error_class from the critic.
    """
    files, attempts, success = await repair_service.repair_loop(
        files=files_with_real_syntax_error
    )

    assert len(attempts) > 0
    for attempt in attempts:
        assert attempt.error_class in list(ErrorClass)
