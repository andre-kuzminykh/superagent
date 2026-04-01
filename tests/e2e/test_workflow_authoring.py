"""
E2E tests for Workflow Authoring Mode.
Tests the flow: TO-BE process → spec → code → validate → execute.
"""
import pytest

from app.orchestrator.planner import Planner
from app.orchestrator.decomposer import Decomposer
from app.orchestrator.workflow_compiler import WorkflowCompiler
from app.orchestrator.critic import BuildCritic
from app.orchestrator.repair import RepairService
from app.infra.sandbox import Sandbox
from app.models.state_models import (
    NormalizedGoal, ExecutionMode, ActionType, AtomicAction, CriticVerdict,
)


class TestWorkflowAuthoring:
    """E2E tests for the workflow authoring mode."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.planner = Planner()
        self.decomposer = Decomposer()
        self.compiler = WorkflowCompiler()
        self.build_critic = BuildCritic()
        self.sandbox = Sandbox(timeout=10)
        self.repair_service = RepairService(
            build_critic=self.build_critic, sandbox=self.sandbox
        )

    @pytest.mark.asyncio
    async def test_workflow_mode_detected(self):
        """
        Requirement ID: FR-6
        Test Case ID: TC-E2E-WF-001
        Automation ID: AT-E2E-WF-001
        Test Level: E2E
        Description: TO-BE process description triggers workflow authoring mode.
        """
        goal = NormalizedGoal(
            goal="Автоматизация процесса TO-BE: обработка заявок",
            deliverable="Reusable workflow",
        )
        plan = await self.planner.create_plan(goal)
        assert plan.execution_mode == ExecutionMode.AUTHOR_WORKFLOW

    @pytest.mark.asyncio
    async def test_workflow_spec_generation(self):
        """
        Requirement ID: FR-6, FR-12
        Test Case ID: TC-E2E-WF-002
        Automation ID: AT-E2E-WF-002
        Test Level: E2E
        Description: Workflow authoring produces valid spec and compilable code.
        """
        goal = NormalizedGoal(goal="automation workflow", deliverable="workflow files")
        plan = await self.planner.create_plan(goal)
        actions = await self.decomposer.decompose_plan(plan)

        spec = await self.compiler.compile_spec(plan, actions, [])
        assert "workflow:" in spec

        files = await self.compiler.generate_code(spec, plan, actions, [])
        for fname, code in files.items():
            result = self.sandbox.compile_check(code)
            assert result.success, f"{fname}: {result.stderr}"

    @pytest.mark.asyncio
    async def test_workflow_validation_pipeline(self):
        """
        Requirement ID: FR-11, FR-12
        Test Case ID: TC-E2E-WF-003
        Automation ID: AT-E2E-WF-003
        Test Level: E2E
        Description: Generated workflow passes build critic validation.
        """
        goal = NormalizedGoal(goal="process automation", deliverable="workflow")
        plan = await self.planner.create_plan(goal)
        actions = await self.decomposer.decompose_plan(plan)
        files = await self.compiler.generate_code("", plan, actions, [])

        result = await self.build_critic.evaluate_build(files)
        assert result.verdict == CriticVerdict.PASS
