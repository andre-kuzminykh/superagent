"""
Non-functional tests: performance, security, reliability.
"""
import pytest
import time
import asyncio
import os

from app.telegram.bot import TelegramBot
from app.orchestrator.planner import Planner
from app.orchestrator.run_manager import RunManager
from app.orchestrator.runtime_executor import RuntimeExecutor
from app.orchestrator.critic import StepCritic, BuildCritic
from app.orchestrator.repair import RepairService
from app.infra.sandbox import Sandbox
from app.infra.settings import Settings
from app.models.state_models import (
    RunState, RunStatus, InputModality, NormalizedGoal,
    AtomicAction, ActionType, CriticVerdict,
)


class TestPerformance:
    """Performance-related non-functional tests."""

    @pytest.mark.asyncio
    async def test_first_response_latency(self):
        """
        Requirement ID: NFR-1
        Test Case ID: TC-NFR-001-PERF-01
        Automation ID: AT-NFR-001-PERF-01
        Test Level: Performance
        Description: First response to user must be within 5 seconds.
        """
        bot = TelegramBot(token="test")
        start = time.monotonic()
        state = await bot.handle_text_message("chat_1", "user_1", "Test task")
        elapsed = time.monotonic() - start
        assert elapsed < 5.0, f"First response took {elapsed:.2f}s, expected < 5s"
        assert state.run_id is not None

    @pytest.mark.asyncio
    async def test_planning_latency(self):
        """
        Requirement ID: NFR-1
        Test Case ID: TC-NFR-001-PERF-02
        Automation ID: AT-NFR-001-PERF-02
        Test Level: Performance
        Description: Planning step completes quickly for in-memory planner.
        """
        planner = Planner()
        start = time.monotonic()
        goal = await planner.normalize_goal("Test task description")
        plan = await planner.create_plan(goal)
        elapsed = time.monotonic() - start
        assert elapsed < 1.0
        assert plan is not None

    @pytest.mark.asyncio
    async def test_concurrent_runs(self):
        """
        Requirement ID: NFR-1
        Test Case ID: TC-NFR-001-PERF-03
        Automation ID: AT-NFR-001-PERF-03
        Test Level: Performance
        Description: System handles 10 concurrent runs without degradation.
        """
        manager = RunManager()
        bot = TelegramBot(token="test")

        async def create_run(i):
            state = await bot.handle_text_message(f"chat_{i}", f"user_{i}", f"Task {i}")
            return await manager.create_run(state)

        start = time.monotonic()
        runs = await asyncio.gather(*[create_run(i) for i in range(10)])
        elapsed = time.monotonic() - start

        assert len(runs) == 10
        assert elapsed < 2.0
        assert all(r.execution_status == RunStatus.RECEIVED for r in runs)


class TestSecurity:
    """Security-related non-functional tests."""

    def test_sandbox_removes_sensitive_env_vars(self):
        """
        Requirement ID: NFR-10
        Test Case ID: TC-NFR-010-SEC-01
        Automation ID: AT-NFR-010-SEC-01
        Test Level: Security
        Description: Sandbox execution environment strips sensitive keys.
        """
        sandbox = Sandbox()
        env = sandbox._restricted_env()
        sensitive_keys = ["OPENAI_API_KEY", "GOOGLE_CREDENTIALS_PATH", "DATABASE_URL", "TELEGRAM_BOT_TOKEN"]
        for key in sensitive_keys:
            assert key not in env, f"Sensitive key {key} found in sandbox env"

    def test_sandbox_timeout_prevents_infinite_loops(self):
        """
        Requirement ID: NFR-10
        Test Case ID: TC-NFR-010-SEC-02
        Automation ID: AT-NFR-010-SEC-02
        Test Level: Security
        Description: Sandbox kills long-running code after timeout.
        """
        sandbox = Sandbox(timeout=2)
        result = sandbox.run_code("while True: pass")
        assert not result.success
        assert "timed out" in result.stderr.lower()

    def test_settings_does_not_expose_defaults_with_real_secrets(self):
        """
        Requirement ID: NFR-10
        Test Case ID: TC-NFR-010-SEC-03
        Automation ID: AT-NFR-010-SEC-03
        Test Level: Security
        Description: Default settings contain no real secret values.
        """
        settings = Settings()
        assert settings.telegram_bot_token == ""
        assert settings.openai_api_key == ""
        assert settings.google_credentials_path == ""


class TestReliability:
    """Reliability-related non-functional tests."""

    @pytest.mark.asyncio
    async def test_idempotent_run_creation(self):
        """
        Requirement ID: NFR-2
        Test Case ID: TC-NFR-002-REL-01
        Automation ID: AT-NFR-002-REL-01
        Test Level: Integration
        Description: Creating a run with same data produces consistent state.
        """
        manager = RunManager()
        state = RunState(
            run_id="fixed_id", user_id="u1", chat_id="c1",
            thread_id="t1", transcript="Test"
        )
        created1 = await manager.create_run(state)
        created2 = await manager.get_run("fixed_id")
        assert created1.run_id == created2.run_id
        assert created1.transcript == created2.transcript

    @pytest.mark.asyncio
    async def test_stt_error_fallback(self):
        """
        Requirement ID: NFR-3
        Test Case ID: TC-NFR-003-REL-01
        Automation ID: AT-NFR-003-REL-01
        Test Level: Integration
        Description: STT failure does not crash the run; falls back gracefully.
        """
        bot = TelegramBot(token="test")
        state = await bot.handle_voice_message(
            chat_id="c1", user_id="u1",
            voice_file_id="bad_file", voice_file_url=""
        )
        # Run should be created even with empty voice URL
        assert state.run_id is not None
        assert state.execution_status == RunStatus.RECEIVED

    @pytest.mark.asyncio
    async def test_repair_loop_deterministic_logging(self):
        """
        Requirement ID: NFR-11
        Test Case ID: TC-NFR-011-REL-01
        Automation ID: AT-NFR-011-REL-01
        Test Level: Integration
        Description: Repair loop produces deterministic, reproducible logs.
        """
        build_critic = BuildCritic()
        sandbox = Sandbox(timeout=10)
        repair = RepairService(build_critic=build_critic, sandbox=sandbox)

        files = {
            "state.py": "x: int = 1\n",
            "nodes.py": "def f(): pass\n",
            "graph.py": "print('ok')\n",
            "run.py": "print('ok')\n",
        }

        _, attempts1, _ = await repair.repair_loop(files)
        _, attempts2, _ = await repair.repair_loop(files)

        # Same input → same number of attempts
        assert len(attempts1) == len(attempts2)

    @pytest.mark.asyncio
    async def test_max_repair_attempts_respected(self):
        """
        Requirement ID: FR-11
        Test Case ID: TC-FR-011-REL-01
        Automation ID: AT-FR-011-REL-01
        Test Level: Integration
        Description: Repair loop does not exceed max attempts.
        """
        repair = RepairService(max_attempts=3)
        broken = {
            "state.py": "valid = True\n",
            "nodes.py": "def f(:\n",  # SyntaxError
            "graph.py": "ok = 1\n",
            "run.py": "ok = 1\n",
        }
        _, attempts, success = await repair.repair_loop(broken)
        assert len(attempts) <= 3
