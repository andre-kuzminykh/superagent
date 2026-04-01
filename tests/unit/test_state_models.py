"""Unit tests for state models used by the Voice-first Telegram LangGraph Agent."""
from __future__ import annotations

import pytest
from datetime import datetime

from app.models.state_models import (
    RunState, RunStatus, InputModality, ExecutionMode, ActionType,
    CriticVerdict, ErrorClass, ResponseType,
    NormalizedGoal, AtomicAction, PlanStep, Plan, ToolDefinition, ToolBinding,
    InterruptPayload, CriticResult, RepairAttempt, Artifact,
)


# ─── RunState ───


class TestRunStateCreation:

    def test_run_state_defaults(self, run_id):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-01
        Automation ID: AT-FR-4-UNIT-01
        Test Level: Unit
        Description: RunState created with only run_id should populate all defaults correctly.
        """
        state = RunState(run_id=run_id)
        assert state.run_id == run_id
        assert state.user_id == ""
        assert state.chat_id == ""
        assert state.thread_id == ""
        assert state.input_modality == InputModality.TEXT
        assert state.raw_input == ""
        assert state.voice_file_url is None
        assert state.transcript == ""
        assert state.normalized_goal is None
        assert state.clarifications == []
        assert state.plan is None
        assert state.atomic_actions == []
        assert state.selected_tools == []
        assert state.tool_bindings == []
        assert state.workflow_spec == ""
        assert state.generated_files == {}
        assert state.execution_status == RunStatus.RECEIVED
        assert state.current_node == ""
        assert state.current_action_index == 0
        assert state.interrupt_payload is None
        assert state.critic_log == []
        assert state.repair_attempts == []
        assert state.artifacts == []
        assert state.final_summary == ""
        assert state.error_message == ""
        assert isinstance(state.created_at, datetime)
        assert isinstance(state.updated_at, datetime)

    def test_run_state_all_fields_populated(self, sample_run_state):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-02
        Automation ID: AT-FR-4-UNIT-02
        Test Level: Unit
        Description: RunState created with all key fields should retain all provided values.
        """
        state = sample_run_state
        assert state.user_id == "user_123"
        assert state.chat_id == "chat_456"
        assert state.input_modality == InputModality.TEXT
        assert state.normalized_goal is not None
        assert state.execution_status == RunStatus.RECEIVED


# ─── NormalizedGoal ───


class TestNormalizedGoal:

    def test_normalized_goal_validation(self, sample_normalized_goal):
        """
        Requirement ID: FR-3
        Test Case ID: TC-FR-3-01
        Automation ID: AT-FR-3-UNIT-01
        Test Level: Unit
        Description: NormalizedGoal with valid fields should be created successfully.
        """
        goal = sample_normalized_goal
        assert goal.goal != ""
        assert goal.deliverable == "Google Docs report"
        assert len(goal.constraints) == 2
        assert goal.ambiguities == []
        assert goal.deadline is None

    def test_normalized_goal_empty_ambiguities(self):
        """
        Requirement ID: FR-3
        Test Case ID: TC-FR-3-02
        Automation ID: AT-FR-3-UNIT-02
        Test Level: Unit
        Description: NormalizedGoal created without ambiguities defaults to empty list.
        """
        goal = NormalizedGoal(goal="Do something")
        assert goal.ambiguities == []
        assert goal.constraints == []
        assert goal.deliverable == ""


# ─── AtomicAction ───


class TestAtomicAction:

    def test_tool_action_requires_tool_name(self):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-01
        Automation ID: AT-FR-6-UNIT-01
        Test Level: Unit
        Description: An AtomicAction with action_type TOOL but no tool_name is a logical error detectable by Decomposer.validate_actions.
        """
        action = AtomicAction(
            action_id="a1",
            action_type=ActionType.TOOL,
            description="Search the web",
        )
        # Model allows creation but tool_name is None (validation is a business rule)
        assert action.tool_name is None
        assert action.action_type == ActionType.TOOL

    def test_atomic_action_with_dependencies(self, sample_atomic_actions):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-02
        Automation ID: AT-FR-6-UNIT-02
        Test Level: Unit
        Description: AtomicAction dependencies should reference other action IDs.
        """
        action_2 = sample_atomic_actions[1]
        assert action_2.dependencies == ["action_1"]
        action_4 = sample_atomic_actions[3]
        assert action_4.dependencies == ["action_3"]


# ─── Plan ───


class TestPlan:

    def test_plan_with_clarifications_blocks_execution(self, sample_normalized_goal_with_ambiguities):
        """
        Requirement ID: FR-3
        Test Case ID: TC-FR-3-03
        Automation ID: AT-FR-3-UNIT-03
        Test Level: Unit
        Description: A Plan with non-empty clarifications should have no steps, indicating execution is blocked until ambiguities are resolved.
        """
        plan = Plan(
            execution_mode=ExecutionMode.EXECUTE_TASK,
            steps=[],
            required_tools=[],
            clarifications=sample_normalized_goal_with_ambiguities.ambiguities,
        )
        assert len(plan.clarifications) == 2
        assert plan.steps == []


# ─── CriticResult ───


class TestCriticResult:

    def test_critic_result_pass(self):
        """
        Requirement ID: FR-10
        Test Case ID: TC-FR-10-01
        Automation ID: AT-FR-10-UNIT-01
        Test Level: Unit
        Description: CriticResult with PASS verdict should have a high score and no issues.
        """
        result = CriticResult(verdict=CriticVerdict.PASS, score=0.95)
        assert result.verdict == CriticVerdict.PASS
        assert result.score == 0.95
        assert result.issues == []

    def test_critic_result_repair(self, failing_critic_result):
        """
        Requirement ID: FR-10
        Test Case ID: TC-FR-10-02
        Automation ID: AT-FR-10-UNIT-02
        Test Level: Unit
        Description: CriticResult with REPAIR verdict should carry error details and fix strategy.
        """
        result = failing_critic_result
        assert result.verdict == CriticVerdict.REPAIR
        assert result.error_class == ErrorClass.CODEGEN_ERROR
        assert len(result.issues) > 0
        assert len(result.fix_strategy) > 0
        assert len(result.files_to_change) > 0

    def test_critic_result_escalate(self):
        """
        Requirement ID: FR-10
        Test Case ID: TC-FR-10-03
        Automation ID: AT-FR-10-UNIT-03
        Test Level: Unit
        Description: CriticResult with ESCALATE verdict indicates the system cannot auto-repair.
        """
        result = CriticResult(
            verdict=CriticVerdict.ESCALATE,
            score=0.0,
            issues=["Unrecoverable error"],
            root_cause="Unknown failure mode",
        )
        assert result.verdict == CriticVerdict.ESCALATE
        assert result.score == 0.0


# ─── InterruptPayload ───


class TestInterruptPayload:

    def test_interrupt_payload_with_choices(self, sample_interrupt_payload):
        """
        Requirement ID: FR-9
        Test Case ID: TC-FR-9-01
        Automation ID: AT-FR-9-UNIT-01
        Test Level: Unit
        Description: InterruptPayload with CHOICE response type should carry a list of choices.
        """
        payload = sample_interrupt_payload
        assert payload.response_type == ResponseType.CHOICE
        assert len(payload.choices) == 3
        assert payload.question != ""
        assert payload.tool_name == "request_user_input"

    def test_interrupt_payload_text_response(self):
        """
        Requirement ID: FR-9
        Test Case ID: TC-FR-9-02
        Automation ID: AT-FR-9-UNIT-02
        Test Level: Unit
        Description: InterruptPayload with TEXT response type should have empty choices.
        """
        payload = InterruptPayload(
            response_type=ResponseType.TEXT,
            question="Please describe the desired format",
        )
        assert payload.response_type == ResponseType.TEXT
        assert payload.choices == []


# ─── Artifact ───


class TestArtifact:

    def test_artifact_creation(self, sample_artifact):
        """
        Requirement ID: FR-10
        Test Case ID: TC-FR-10-04
        Automation ID: AT-FR-10-UNIT-04
        Test Level: Unit
        Description: Artifact should store content dict and default delivery_status.
        """
        art = sample_artifact
        assert art.artifact_id == "artifact_001"
        assert art.artifact_type == "report"
        assert "title" in art.content
        assert art.delivery_status == "created"
        assert art.artifact_url is None

    def test_artifact_default_status(self):
        """
        Requirement ID: FR-10
        Test Case ID: TC-FR-10-05
        Automation ID: AT-FR-10-UNIT-05
        Test Level: Unit
        Description: Artifact created without delivery_status defaults to 'pending'.
        """
        art = Artifact(artifact_id="a1", artifact_type="memo")
        assert art.delivery_status == "pending"
        assert art.content == {}


# ─── RepairAttempt ───


class TestRepairAttempt:

    def test_repair_attempt_tracking(self):
        """
        Requirement ID: FR-10
        Test Case ID: TC-FR-10-06
        Automation ID: AT-FR-10-UNIT-06
        Test Level: Unit
        Description: RepairAttempt should track attempt number, error class, and success flag.
        """
        attempt = RepairAttempt(
            attempt_number=1,
            error_class=ErrorClass.CODEGEN_ERROR,
            patch_plan=["Fix missing comma"],
            patched_files={"nodes.py": 'return {"result": "done"}'},
            validation_result="pass",
            success=True,
        )
        assert attempt.attempt_number == 1
        assert attempt.error_class == ErrorClass.CODEGEN_ERROR
        assert attempt.success is True
        assert len(attempt.patched_files) == 1


# ─── Enum coverage ───


class TestEnumValues:

    def test_run_status_enum_values(self):
        """
        Requirement ID: FR-4
        Test Case ID: TC-FR-4-03
        Automation ID: AT-FR-4-UNIT-03
        Test Level: Unit
        Description: RunStatus enum should contain all defined lifecycle states.
        """
        expected = {
            "received", "transcribed", "understood", "planned",
            "waiting_for_user", "tools_bound", "graph_built",
            "executing", "interrupted", "resumed",
            "artifact_ready", "delivered", "completed",
            "failed", "escalated",
        }
        actual = {s.value for s in RunStatus}
        assert actual == expected

    def test_action_type_enum_values(self):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-03
        Automation ID: AT-FR-6-UNIT-03
        Test Level: Unit
        Description: ActionType enum should include llm, tool, code, and user_input.
        """
        expected = {"llm", "tool", "code", "user_input"}
        actual = {a.value for a in ActionType}
        assert actual == expected

    def test_input_modality_enum_values(self):
        """
        Requirement ID: FR-1
        Test Case ID: TC-FR-1-01
        Automation ID: AT-FR-1-UNIT-01
        Test Level: Unit
        Description: InputModality enum should support voice and text.
        """
        assert InputModality.VOICE.value == "voice"
        assert InputModality.TEXT.value == "text"
        assert len(InputModality) == 2

    def test_execution_mode_enum_values(self):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-04
        Automation ID: AT-FR-6-UNIT-04
        Test Level: Unit
        Description: ExecutionMode enum should support execute_task and author_workflow.
        """
        assert ExecutionMode.EXECUTE_TASK.value == "execute_task"
        assert ExecutionMode.AUTHOR_WORKFLOW.value == "author_workflow"
        assert len(ExecutionMode) == 2

    def test_error_class_enum_values(self):
        """
        Requirement ID: FR-10
        Test Case ID: TC-FR-10-07
        Automation ID: AT-FR-10-UNIT-07
        Test Level: Unit
        Description: ErrorClass enum should contain all defined error categories.
        """
        expected = {
            "spec_error", "codegen_error", "routing_error",
            "tool_contract_error", "runtime_error", "infinite_loop_risk",
        }
        actual = {e.value for e in ErrorClass}
        assert actual == expected

    def test_critic_verdict_enum_values(self):
        """
        Requirement ID: FR-10
        Test Case ID: TC-FR-10-08
        Automation ID: AT-FR-10-UNIT-08
        Test Level: Unit
        Description: CriticVerdict enum should contain pass, retry, repair, escalate.
        """
        expected = {"pass", "retry", "repair", "escalate"}
        actual = {v.value for v in CriticVerdict}
        assert actual == expected

    def test_response_type_enum_values(self):
        """
        Requirement ID: FR-10
        Test Case ID: TC-FR-10-09
        Automation ID: AT-FR-10-UNIT-09
        Test Level: Unit
        Description: ResponseType enum should contain choice, text, file.
        """
        expected = {"choice", "text", "file"}
        actual = {r.value for r in ResponseType}
        assert actual == expected

    def test_user_input_action_type_exists(self):
        """
        Requirement ID: FR-5
        Test Case ID: TC-FR-5-01
        Automation ID: AT-FR-5-UNIT-01
        Test Level: Unit
        Description: ActionType should include USER_INPUT to support human-in-the-loop actions.
        """
        assert ActionType.USER_INPUT.value == "user_input"
