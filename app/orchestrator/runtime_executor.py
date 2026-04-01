"""Executes compiled LangGraph workflows."""
from __future__ import annotations

from typing import Any

from app.models.state_models import (
    RunState, RunStatus, AtomicAction, ActionType,
    CriticResult, CriticVerdict,
)


class RuntimeExecutor:
    def __init__(self, critic: Any = None, max_retries: int = 2):
        self.critic = critic
        self.max_retries = max_retries

    async def execute_actions(
        self, state: RunState, actions: list[AtomicAction]
    ) -> RunState:
        state.execution_status = RunStatus.EXECUTING
        state.current_action_index = 0

        for i, action in enumerate(actions):
            state.current_action_index = i
            state.current_node = action.action_id

            if action.action_type == ActionType.USER_INPUT:
                state.execution_status = RunStatus.INTERRUPTED
                return state

            result = await self._execute_single(action, state)

            if self.critic:
                critic_result = await self.critic.evaluate_step(
                    action=action, result=result, state=state
                )
                state.critic_log.append(critic_result)

                if critic_result.verdict == CriticVerdict.RETRY:
                    for retry in range(self.max_retries):
                        result = await self._execute_single(action, state)
                        critic_result = await self.critic.evaluate_step(
                            action=action, result=result, state=state
                        )
                        state.critic_log.append(critic_result)
                        if critic_result.verdict == CriticVerdict.PASS:
                            break

                if critic_result.verdict == CriticVerdict.ESCALATE:
                    state.execution_status = RunStatus.ESCALATED
                    state.error_message = critic_result.root_cause
                    return state

                if critic_result.verdict == CriticVerdict.REPAIR:
                    state.execution_status = RunStatus.FAILED
                    state.error_message = critic_result.root_cause
                    return state

        state.execution_status = RunStatus.COMPLETED
        return state

    async def _execute_single(self, action: AtomicAction, state: RunState) -> dict[str, Any]:
        try:
            if action.action_type == ActionType.LLM:
                return {"output": f"LLM result for: {action.description}"}
            elif action.action_type == ActionType.TOOL:
                return {"output": f"Tool result: {action.tool_name}"}
            elif action.action_type == ActionType.CODE:
                return {"output": "Code execution result"}
            else:
                return {"output": "Unknown action type"}
        except Exception as e:
            return {"error": str(e)}

    async def resume(self, state: RunState, user_response: str) -> RunState:
        state.execution_status = RunStatus.RESUMED
        remaining_actions = state.atomic_actions[state.current_action_index + 1:]
        return await self.execute_actions(state, remaining_actions)
