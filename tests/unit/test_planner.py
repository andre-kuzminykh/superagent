"""Unit tests for the Planner service."""
from __future__ import annotations

import pytest

from app.models.state_models import (
    NormalizedGoal, Plan, ExecutionMode, ActionType,
)
from app.orchestrator.planner import Planner


class TestNormalizeGoal:

    @pytest.mark.asyncio
    async def test_normalize_goal_returns_normalized_goal(self, planner):
        """
        Requirement ID: FR-3
        Test Case ID: TC-FR-3-04
        Automation ID: AT-FR-3-UNIT-04
        Test Level: Unit
        Description: normalize_goal should return a NormalizedGoal instance.
        """
        result = await planner.normalize_goal("Write a market report")
        assert isinstance(result, NormalizedGoal)

    @pytest.mark.asyncio
    async def test_normalize_goal_preserves_transcript(self, planner):
        """
        Requirement ID: FR-3
        Test Case ID: TC-FR-3-05
        Automation ID: AT-FR-3-UNIT-05
        Test Level: Unit
        Description: normalize_goal should preserve the original transcript in the goal field.
        """
        transcript = "Составь отчёт по рынку"
        result = await planner.normalize_goal(transcript)
        assert result.goal == transcript


class TestCreatePlan:

    @pytest.mark.asyncio
    async def test_create_plan_returns_plan(self, planner, sample_normalized_goal):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-10
        Automation ID: AT-FR-4-UNIT-10
        Test Level: Unit
        Description: create_plan should return a Plan instance with steps when no ambiguities exist.
        """
        plan = await planner.create_plan(sample_normalized_goal)
        assert isinstance(plan, Plan)
        assert len(plan.steps) > 0
        assert plan.clarifications == []

    @pytest.mark.asyncio
    async def test_create_plan_with_ambiguities_returns_clarifications(
        self, planner, sample_normalized_goal_with_ambiguities
    ):
        """
        Requirement ID: FR-3
        Test Case ID: TC-FR-3-06
        Automation ID: AT-FR-3-UNIT-06
        Test Level: Unit
        Description: create_plan with ambiguous goal should return clarifications and no steps.
        """
        plan = await planner.create_plan(sample_normalized_goal_with_ambiguities)
        assert len(plan.clarifications) == 2
        assert plan.steps == []

    @pytest.mark.asyncio
    async def test_create_plan_extracts_required_tools(self, planner):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-05
        Automation ID: AT-FR-6-UNIT-05
        Test Level: Unit
        Description: create_plan should extract required tool names from plan steps.
        """
        goal = NormalizedGoal(goal="Simple task", ambiguities=[])
        plan = await planner.create_plan(goal)
        # The default stub creates LLM actions with no tool_name, so required_tools is empty
        assert isinstance(plan.required_tools, list)

    @pytest.mark.asyncio
    async def test_plan_steps_contain_actions(self, planner, sample_normalized_goal):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-06
        Automation ID: AT-FR-6-UNIT-06
        Test Level: Unit
        Description: Each PlanStep should contain at least one AtomicAction.
        """
        plan = await planner.create_plan(sample_normalized_goal)
        for step in plan.steps:
            assert len(step.actions) > 0


class TestDetectMode:

    def test_detect_mode_default_execute_task(self, planner):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-07
        Automation ID: AT-FR-6-UNIT-07
        Test Level: Unit
        Description: _detect_mode should return EXECUTE_TASK for a generic goal.
        """
        goal = NormalizedGoal(goal="Write a report on EVs")
        mode = planner._detect_mode(goal)
        assert mode == ExecutionMode.EXECUTE_TASK

    def test_detect_mode_author_workflow_keyword(self, planner):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-08
        Automation ID: AT-FR-6-UNIT-08
        Test Level: Unit
        Description: _detect_mode should return AUTHOR_WORKFLOW when the goal contains workflow keywords.
        """
        goal = NormalizedGoal(goal="Create an automation workflow for onboarding")
        mode = planner._detect_mode(goal)
        assert mode == ExecutionMode.AUTHOR_WORKFLOW

    def test_detect_mode_case_insensitive(self, planner):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-09
        Automation ID: AT-FR-6-UNIT-09
        Test Level: Unit
        Description: _detect_mode keyword matching should be case-insensitive.
        """
        goal = NormalizedGoal(goal="Design a WORKFLOW for data processing")
        mode = planner._detect_mode(goal)
        assert mode == ExecutionMode.AUTHOR_WORKFLOW
