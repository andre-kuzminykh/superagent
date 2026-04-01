"""Unit tests for the Decomposer service."""
from __future__ import annotations

import pytest

from app.models.state_models import (
    AtomicAction, ActionType, PlanStep, Plan, ExecutionMode,
)
from app.orchestrator.decomposer import Decomposer


class TestDecomposePlan:

    @pytest.mark.asyncio
    async def test_decompose_plan_returns_actions_from_steps(self, decomposer, sample_plan):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-10
        Automation ID: AT-FR-6-UNIT-10
        Test Level: Unit
        Description: decompose_plan should collect all AtomicActions from plan steps.
        """
        actions = await decomposer.decompose_plan(sample_plan)
        assert len(actions) == 4
        assert all(isinstance(a, AtomicAction) for a in actions)

    @pytest.mark.asyncio
    async def test_decompose_plan_handles_steps_without_actions(self, decomposer):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-11
        Automation ID: AT-FR-6-UNIT-11
        Test Level: Unit
        Description: decompose_plan should auto-generate actions for steps that have no explicit actions.
        """
        plan = Plan(
            execution_mode=ExecutionMode.EXECUTE_TASK,
            steps=[
                PlanStep(
                    step_id="step_empty",
                    description="Do something",
                    actions=[],
                    success_criteria="Done",
                )
            ],
        )
        actions = await decomposer.decompose_plan(plan)
        assert len(actions) == 1
        assert actions[0].action_id == "step_empty_action_1"
        assert actions[0].action_type == ActionType.LLM


class TestValidateActions:

    def test_validate_actions_passes_for_valid(self, decomposer, sample_atomic_actions):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-12
        Automation ID: AT-FR-6-UNIT-12
        Test Level: Unit
        Description: validate_actions should return no errors for a valid ordered action list.
        """
        errors = decomposer.validate_actions(sample_atomic_actions)
        assert errors == []

    def test_validate_actions_catches_duplicate_ids(self, decomposer):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-13
        Automation ID: AT-FR-6-UNIT-13
        Test Level: Unit
        Description: validate_actions should detect duplicate action_id values.
        """
        actions = [
            AtomicAction(action_id="a1", action_type=ActionType.LLM, description="First"),
            AtomicAction(action_id="a1", action_type=ActionType.LLM, description="Dupe"),
        ]
        errors = decomposer.validate_actions(actions)
        assert any("Duplicate" in e for e in errors)

    def test_validate_actions_catches_empty_description(self, decomposer):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-14
        Automation ID: AT-FR-6-UNIT-14
        Test Level: Unit
        Description: validate_actions should detect actions with empty descriptions.
        """
        actions = [
            AtomicAction(action_id="a1", action_type=ActionType.LLM, description=""),
        ]
        errors = decomposer.validate_actions(actions)
        assert any("no description" in e for e in errors)

    def test_validate_actions_catches_tool_without_tool_name(self, decomposer):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-15
        Automation ID: AT-FR-6-UNIT-15
        Test Level: Unit
        Description: validate_actions should detect TOOL actions missing a tool_name.
        """
        actions = [
            AtomicAction(action_id="a1", action_type=ActionType.TOOL, description="Search web"),
        ]
        errors = decomposer.validate_actions(actions)
        assert any("no tool_name" in e for e in errors)

    def test_validate_actions_catches_missing_dependency(self, decomposer):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-16
        Automation ID: AT-FR-6-UNIT-16
        Test Level: Unit
        Description: validate_actions should detect dependencies referencing non-existent action IDs.
        """
        actions = [
            AtomicAction(
                action_id="a1",
                action_type=ActionType.LLM,
                description="Do something",
                dependencies=["nonexistent"],
            ),
        ]
        errors = decomposer.validate_actions(actions)
        assert any("unknown action" in e for e in errors)
