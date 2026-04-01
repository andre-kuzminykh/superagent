"""Decomposes plan steps into atomic actions."""
from __future__ import annotations

from typing import Any

from app.models.state_models import (
    AtomicAction, ActionType, PlanStep, Plan,
)


class Decomposer:
    def __init__(self, llm_client: Any = None):
        self.llm_client = llm_client

    async def decompose_plan(self, plan: Plan) -> list[AtomicAction]:
        all_actions: list[AtomicAction] = []
        for step in plan.steps:
            if step.actions:
                all_actions.extend(step.actions)
            else:
                action = await self._decompose_step(step)
                all_actions.extend(action)
        return all_actions

    async def _decompose_step(self, step: PlanStep) -> list[AtomicAction]:
        return [
            AtomicAction(
                action_id=f"{step.step_id}_action_1",
                action_type=ActionType.LLM,
                description=step.description,
                success_criteria=step.success_criteria,
            )
        ]

    def validate_actions(self, actions: list[AtomicAction]) -> list[str]:
        errors = []
        ids = set()
        for action in actions:
            if action.action_id in ids:
                errors.append(f"Duplicate action_id: {action.action_id}")
            ids.add(action.action_id)
            if not action.description:
                errors.append(f"Action {action.action_id} has no description")
            if action.action_type == ActionType.TOOL and not action.tool_name:
                errors.append(f"Tool action {action.action_id} has no tool_name")
            for dep in action.dependencies:
                if dep not in ids:
                    errors.append(f"Action {action.action_id} depends on unknown action {dep}")
        return errors
