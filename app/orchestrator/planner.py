"""Plans and decomposes user goals into atomic actions."""
from __future__ import annotations

from typing import Any

from app.models.state_models import (
    NormalizedGoal, Plan, PlanStep, AtomicAction,
    ActionType, ExecutionMode, RunState, RunStatus,
)


class Planner:
    def __init__(self, llm_client: Any = None):
        self.llm_client = llm_client

    async def normalize_goal(self, transcript: str) -> NormalizedGoal:
        # In production, this calls LLM to extract structured goal
        return NormalizedGoal(
            goal=transcript,
            deliverable="",
            constraints=[],
            ambiguities=[],
        )

    async def create_plan(
        self,
        goal: NormalizedGoal,
        available_capabilities: list[str] | None = None,
    ) -> Plan:
        # Determine execution mode
        mode = self._detect_mode(goal)

        if goal.ambiguities:
            return Plan(
                execution_mode=mode,
                steps=[],
                required_tools=[],
                clarifications=goal.ambiguities,
            )

        steps = await self._build_steps(goal, available_capabilities or [])
        required_tools = self._extract_required_tools(steps)

        return Plan(
            execution_mode=mode,
            steps=steps,
            required_tools=required_tools,
            clarifications=[],
        )

    def _detect_mode(self, goal: NormalizedGoal) -> ExecutionMode:
        workflow_keywords = ["процесс", "workflow", "автоматизация", "automation", "TO-BE"]
        if any(kw.lower() in goal.goal.lower() for kw in workflow_keywords):
            return ExecutionMode.AUTHOR_WORKFLOW
        return ExecutionMode.EXECUTE_TASK

    async def _build_steps(
        self, goal: NormalizedGoal, capabilities: list[str]
    ) -> list[PlanStep]:
        # Simplified: in production, LLM decomposes the goal
        return [
            PlanStep(
                step_id="step_1",
                description=f"Execute: {goal.goal}",
                actions=[
                    AtomicAction(
                        action_id="action_1",
                        action_type=ActionType.LLM,
                        description=goal.goal,
                        success_criteria="Task completed",
                    )
                ],
                success_criteria="Step completed successfully",
            )
        ]

    def _extract_required_tools(self, steps: list[PlanStep]) -> list[str]:
        tools = []
        for step in steps:
            for action in step.actions:
                if action.tool_name and action.tool_name not in tools:
                    tools.append(action.tool_name)
        return tools
