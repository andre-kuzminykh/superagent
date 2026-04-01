"""Unit tests for the RunManager service."""
from __future__ import annotations

import pytest

from app.models.state_models import RunState, RunStatus, InputModality
from app.orchestrator.run_manager import RunManager


class TestCreateRun:

    @pytest.mark.asyncio
    async def test_create_run_sets_received_status(self, run_manager, run_id):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-04
        Automation ID: AT-FR-4-UNIT-04
        Test Level: Unit
        Description: create_run must set execution_status to RECEIVED regardless of the input state.
        """
        state = RunState(run_id=run_id, execution_status=RunStatus.PLANNED)
        result = await run_manager.create_run(state)
        assert result.execution_status == RunStatus.RECEIVED

    @pytest.mark.asyncio
    async def test_create_run_stores_run(self, run_manager, run_id):
        """
        Requirement ID: FR-1
        Test Case ID: TC-FR-1-02
        Automation ID: AT-FR-1-UNIT-02
        Test Level: Unit
        Description: After create_run, the run should be retrievable from the manager.
        """
        state = RunState(run_id=run_id, user_id="u1")
        await run_manager.create_run(state)
        stored = await run_manager.get_run(run_id)
        assert stored is not None
        assert stored.run_id == run_id
        assert stored.user_id == "u1"


class TestGetRun:

    @pytest.mark.asyncio
    async def test_get_run_returns_correct_run(self, run_manager, run_id):
        """
        Requirement ID: FR-2
        Test Case ID: TC-FR-2-01
        Automation ID: AT-FR-2-UNIT-01
        Test Level: Unit
        Description: get_run should return the exact RunState that was created.
        """
        state = RunState(run_id=run_id, user_id="u1")
        await run_manager.create_run(state)
        result = await run_manager.get_run(run_id)
        assert result is state

    @pytest.mark.asyncio
    async def test_get_run_returns_none_for_unknown(self, run_manager):
        """
        Requirement ID: FR-2
        Test Case ID: TC-FR-2-02
        Automation ID: AT-FR-2-UNIT-02
        Test Level: Unit
        Description: get_run with a non-existent run_id should return None.
        """
        result = await run_manager.get_run("nonexistent_id")
        assert result is None


class TestUpdateRun:

    @pytest.mark.asyncio
    async def test_update_run_modifies_fields(self, run_manager, run_id):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-05
        Automation ID: AT-FR-4-UNIT-05
        Test Level: Unit
        Description: update_run should modify specified fields on an existing run.
        """
        state = RunState(run_id=run_id)
        await run_manager.create_run(state)
        updated = await run_manager.update_run(
            run_id, transcript="Hello world", current_node="planner"
        )
        assert updated is not None
        assert updated.transcript == "Hello world"
        assert updated.current_node == "planner"

    @pytest.mark.asyncio
    async def test_update_run_returns_none_for_unknown(self, run_manager):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-06
        Automation ID: AT-FR-4-UNIT-06
        Test Level: Unit
        Description: update_run for a non-existent run_id should return None.
        """
        result = await run_manager.update_run("nonexistent", transcript="x")
        assert result is None


class TestSetStatus:

    @pytest.mark.asyncio
    async def test_set_status_changes_execution_status(self, run_manager, run_id):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-07
        Automation ID: AT-FR-4-UNIT-07
        Test Level: Unit
        Description: set_status should transition the run to the specified RunStatus.
        """
        state = RunState(run_id=run_id)
        await run_manager.create_run(state)
        result = await run_manager.set_status(run_id, RunStatus.TRANSCRIBED)
        assert result is not None
        assert result.execution_status == RunStatus.TRANSCRIBED


class TestListRuns:

    @pytest.mark.asyncio
    async def test_list_runs_returns_all(self, run_manager):
        """
        Requirement ID: NFR-2
        Test Case ID: TC-NFR-2-01
        Automation ID: AT-NFR-2-UNIT-01
        Test Level: Unit
        Description: list_runs without filter should return all runs.
        """
        await run_manager.create_run(RunState(run_id="r1", user_id="u1"))
        await run_manager.create_run(RunState(run_id="r2", user_id="u2"))
        runs = await run_manager.list_runs()
        assert len(runs) == 2

    @pytest.mark.asyncio
    async def test_list_runs_filters_by_user_id(self, run_manager):
        """
        Requirement ID: NFR-2
        Test Case ID: TC-NFR-2-02
        Automation ID: AT-NFR-2-UNIT-02
        Test Level: Unit
        Description: list_runs with user_id filter should return only that user's runs.
        """
        await run_manager.create_run(RunState(run_id="r1", user_id="u1"))
        await run_manager.create_run(RunState(run_id="r2", user_id="u2"))
        await run_manager.create_run(RunState(run_id="r3", user_id="u1"))
        runs = await run_manager.list_runs(user_id="u1")
        assert len(runs) == 2
        assert all(r.user_id == "u1" for r in runs)


class TestDeleteRun:

    @pytest.mark.asyncio
    async def test_delete_run_removes_run(self, run_manager, run_id):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-08
        Automation ID: AT-FR-4-UNIT-08
        Test Level: Unit
        Description: delete_run should remove the run and return True.
        """
        await run_manager.create_run(RunState(run_id=run_id))
        result = await run_manager.delete_run(run_id)
        assert result is True
        assert await run_manager.get_run(run_id) is None

    @pytest.mark.asyncio
    async def test_delete_run_returns_false_for_unknown(self, run_manager):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-09
        Automation ID: AT-FR-4-UNIT-09
        Test Level: Unit
        Description: delete_run for a non-existent run_id should return False.
        """
        result = await run_manager.delete_run("nonexistent")
        assert result is False


class TestConcurrentRuns:

    @pytest.mark.asyncio
    async def test_multiple_runs_managed_concurrently(self, run_manager):
        """
        Requirement ID: NFR-2
        Test Case ID: TC-NFR-2-03
        Automation ID: AT-NFR-2-UNIT-03
        Test Level: Unit
        Description: RunManager should correctly isolate multiple concurrent runs.
        """
        s1 = RunState(run_id="r1", user_id="u1")
        s2 = RunState(run_id="r2", user_id="u2")
        await run_manager.create_run(s1)
        await run_manager.create_run(s2)

        await run_manager.set_status("r1", RunStatus.EXECUTING)
        await run_manager.set_status("r2", RunStatus.PLANNED)

        r1 = await run_manager.get_run("r1")
        r2 = await run_manager.get_run("r2")
        assert r1 is not None and r1.execution_status == RunStatus.EXECUTING
        assert r2 is not None and r2.execution_status == RunStatus.PLANNED
