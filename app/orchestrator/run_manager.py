"""Manages the lifecycle of a single run."""
from __future__ import annotations

from typing import Any
from app.models.state_models import RunState, RunStatus


class RunManager:
    def __init__(self):
        self._runs: dict[str, RunState] = {}

    async def create_run(self, state: RunState) -> RunState:
        state.execution_status = RunStatus.RECEIVED
        self._runs[state.run_id] = state
        return state

    async def get_run(self, run_id: str) -> RunState | None:
        return self._runs.get(run_id)

    async def update_run(self, run_id: str, **updates: Any) -> RunState | None:
        state = self._runs.get(run_id)
        if state is None:
            return None
        for key, value in updates.items():
            if hasattr(state, key):
                setattr(state, key, value)
        return state

    async def set_status(self, run_id: str, status: RunStatus) -> RunState | None:
        return await self.update_run(run_id, execution_status=status)

    async def list_runs(self, user_id: str | None = None) -> list[RunState]:
        runs = list(self._runs.values())
        if user_id:
            runs = [r for r in runs if r.user_id == user_id]
        return runs

    async def delete_run(self, run_id: str) -> bool:
        if run_id in self._runs:
            del self._runs[run_id]
            return True
        return False
