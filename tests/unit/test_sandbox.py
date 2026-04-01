"""Unit tests for Sandbox."""
from __future__ import annotations

import os
import pytest


# ─── Sandbox Tests ───


def test_compile_check_valid_code(sandbox):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-09
    Automation ID: AT-FR-012-UNIT-09
    Test Level: Unit
    Description: compile_check returns success=True for syntactically valid Python code.
    """
    code = "x = 1 + 2\nprint(x)\n"
    result = sandbox.compile_check(code)

    assert result.success is True
    assert result.return_code == 0


def test_compile_check_invalid_code(sandbox):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-10
    Automation ID: AT-FR-012-UNIT-10
    Test Level: Unit
    Description: compile_check returns success=False for code with syntax errors.
    """
    code = "def foo(\n"
    result = sandbox.compile_check(code)

    assert result.success is False
    assert result.return_code == 1
    assert result.stderr != ""


def test_run_code_valid(sandbox):
    """
    Requirement ID: NFR-010
    Test Case ID: TC-NFR-010-01
    Automation ID: AT-NFR-010-UNIT-01
    Test Level: Unit
    Description: run_code returns success=True and captures stdout for valid code.
    """
    code = 'print("hello sandbox")\n'
    result = sandbox.run_code(code)

    assert result.success is True
    assert "hello sandbox" in result.stdout


def test_run_code_runtime_error(sandbox):
    """
    Requirement ID: NFR-010
    Test Case ID: TC-NFR-010-02
    Automation ID: AT-NFR-010-UNIT-02
    Test Level: Unit
    Description: run_code returns success=False when code raises a runtime exception.
    """
    code = 'raise ValueError("test error")\n'
    result = sandbox.run_code(code)

    assert result.success is False
    assert result.return_code != 0


def test_run_code_timeout():
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-11
    Automation ID: AT-FR-012-UNIT-11
    Test Level: Unit
    Description: run_code returns success=False with timeout message for infinite loops.
    """
    from app.infra.sandbox import Sandbox

    short_timeout_sandbox = Sandbox(timeout=2)
    code = "while True: pass\n"
    result = short_timeout_sandbox.run_code(code)

    assert result.success is False
    assert "timed out" in result.stderr.lower()
    assert result.return_code == -1


def test_restricted_env_removes_secrets(sandbox):
    """
    Requirement ID: NFR-010
    Test Case ID: TC-NFR-010-03
    Automation ID: AT-NFR-010-UNIT-03
    Test Level: Unit
    Description: _restricted_env removes sensitive environment variable keys.
    """
    sensitive_keys = [
        "OPENAI_API_KEY",
        "GOOGLE_CREDENTIALS_PATH",
        "DATABASE_URL",
        "TELEGRAM_BOT_TOKEN",
    ]
    # Set them temporarily
    original_values = {}
    for key in sensitive_keys:
        original_values[key] = os.environ.get(key)
        os.environ[key] = "test_secret_value"

    try:
        env = sandbox._restricted_env()
        for key in sensitive_keys:
            assert key not in env
    finally:
        # Restore original values
        for key in sensitive_keys:
            if original_values[key] is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = original_values[key]
