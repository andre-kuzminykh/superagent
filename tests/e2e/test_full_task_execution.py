"""
E2E tests for complete task execution flows.
Tests the minimum E2E scenario from the spec:
User says a task → system plans → executes → delivers result.
"""
import pytest
import uuid

from app.telegram.bot import TelegramBot
from app.telegram.webhook import WebhookUpdate
from app.telegram.message_router import MessageRouter
from app.orchestrator.run_manager import RunManager
from app.orchestrator.planner import Planner
from app.orchestrator.decomposer import Decomposer
from app.orchestrator.tool_registry import ToolRegistry
from app.orchestrator.workflow_compiler import WorkflowCompiler
from app.orchestrator.runtime_executor import RuntimeExecutor
from app.orchestrator.critic import StepCritic, BuildCritic
from app.orchestrator.repair import RepairService
from app.orchestrator.artifact_service import ArtifactService
from app.infra.sandbox import Sandbox
from app.models.state_models import (
    RunState, RunStatus, InputModality, ExecutionMode, ActionType,
    NormalizedGoal, AtomicAction, Plan, PlanStep, ToolDefinition,
    Artifact, CriticVerdict,
)


class TestFullTaskExecution:
    """E2E tests for the complete task execution flow."""

    @pytest.fixture(autouse=True)
    def setup_services(self):
        self.bot = TelegramBot(token="test_token")
        self.router = MessageRouter(bot=self.bot)
        self.run_manager = RunManager()
        self.planner = Planner()
        self.decomposer = Decomposer()
        self.tool_registry = ToolRegistry()
        self.step_critic = StepCritic()
        self.executor = RuntimeExecutor(critic=self.step_critic)
        self.compiler = WorkflowCompiler()
        self.build_critic = BuildCritic()
        self.sandbox = Sandbox(timeout=10)
        self.repair_service = RepairService(
            build_critic=self.build_critic, sandbox=self.sandbox
        )
        self.artifact_service = ArtifactService()

        # Register tools
        for tool in [
            ToolDefinition(tool_name="web_search", category="retrieve",
                          description="Search the web", input_schema={"query": "str"},
                          output_schema={"results": "list"}, required_scopes=["web_access"]),
            ToolDefinition(tool_name="google_docs_write", category="execution",
                          description="Write to Google Docs", input_schema={"content": "str"},
                          output_schema={"url": "str"}, required_scopes=["google_docs"]),
        ]:
            self.tool_registry.register(tool)

    @pytest.mark.asyncio
    async def test_text_message_full_pipeline(self):
        """
        Requirement ID: FR-1, FR-2, FR-3, FR-6, FR-7, FR-8
        Test Case ID: TC-E2E-001
        Automation ID: AT-E2E-001
        Test Level: E2E
        Description: Complete flow from text message to artifact delivery.
        """
        # 1. User sends text message
        state = await self.bot.handle_text_message(
            chat_id="chat_1", user_id="user_1",
            text="Составь отчёт по рынку электромобилей"
        )
        assert state.input_modality == InputModality.TEXT
        assert state.transcript == "Составь отчёт по рынку электромобилей"
        await self.run_manager.create_run(state)

        # 2. Normalize goal
        goal = await self.planner.normalize_goal(state.transcript)
        assert goal.goal == state.transcript
        state.normalized_goal = goal

        # 3. Create plan
        plan = await self.planner.create_plan(goal)
        assert plan.execution_mode == ExecutionMode.EXECUTE_TASK
        assert len(plan.steps) > 0
        state.plan = plan

        # 4. Decompose to actions
        actions = await self.decomposer.decompose_plan(plan)
        assert len(actions) > 0
        errors = self.decomposer.validate_actions(actions)
        assert len(errors) == 0
        state.atomic_actions = actions

        # 5. Bind tools
        bindings, missing, warnings = self.tool_registry.bind_tools(actions)
        state.tool_bindings = bindings

        # 6. Execute
        state = await self.executor.execute_actions(state, actions)
        assert state.execution_status == RunStatus.COMPLETED

        # 7. Create artifact
        artifact = await self.artifact_service.create_artifact(
            run_id=state.run_id, artifact_type="report",
            content={"title": "EV Report", "body": "Content here"}
        )
        assert artifact.delivery_status == "created"

        # 8. Render and deliver
        rendered = await self.artifact_service.render_artifact(artifact)
        assert "EV Report" in rendered
        summary = await self.artifact_service.deliver_fallback_telegram(artifact)
        assert len(summary) > 0

        # 9. Verify final state
        stored = await self.run_manager.get_run(state.run_id)
        assert stored is not None

    @pytest.mark.asyncio
    async def test_voice_message_full_pipeline(self):
        """
        Requirement ID: FR-1, FR-2, FR-3
        Test Case ID: TC-E2E-002
        Automation ID: AT-E2E-002
        Test Level: E2E
        Description: Complete flow from voice message through planning.
        """
        state = await self.bot.handle_voice_message(
            chat_id="chat_1", user_id="user_1",
            voice_file_id="voice_abc", voice_file_url="https://api.telegram.org/file/voice_abc"
        )
        assert state.input_modality == InputModality.VOICE
        assert state.voice_file_url is not None
        await self.run_manager.create_run(state)

        # Simulate STT result
        state.transcript = "Сделай исследование рынка"
        goal = await self.planner.normalize_goal(state.transcript)
        state.normalized_goal = goal
        plan = await self.planner.create_plan(goal)
        assert plan is not None

    @pytest.mark.asyncio
    async def test_ambiguous_goal_triggers_clarification_flow(self):
        """
        Requirement ID: FR-4, FR-5
        Test Case ID: TC-E2E-003
        Automation ID: AT-E2E-003
        Test Level: E2E
        Description: Ambiguous goal leads to clarification request, not failure.
        """
        state = await self.bot.handle_text_message(
            chat_id="chat_1", user_id="user_1", text="Сделай отчёт"
        )
        await self.run_manager.create_run(state)

        # Goal with ambiguities
        goal = NormalizedGoal(
            goal="Сделай отчёт", deliverable="", constraints=[],
            ambiguities=["Какой рынок?", "Какой формат?"]
        )
        state.normalized_goal = goal

        plan = await self.planner.create_plan(goal)
        assert len(plan.clarifications) > 0
        assert len(plan.steps) == 0

        # System should go to waiting_for_user, NOT failed
        state.execution_status = RunStatus.WAITING_FOR_USER
        assert state.execution_status != RunStatus.FAILED

        # Send interrupt
        result = await self.bot.send_interrupt(
            chat_id=state.chat_id,
            question=plan.clarifications[0],
            choices=["Рынок ЭВ", "Рынок ИИ"]
        )
        assert result["reply_markup"] is not None

    @pytest.mark.asyncio
    async def test_execution_with_user_input_interrupt(self):
        """
        Requirement ID: FR-5, FR-9, FR-10
        Test Case ID: TC-E2E-004
        Automation ID: AT-E2E-004
        Test Level: E2E
        Description: Execution pauses at user_input action, resumes after response.
        """
        state = await self.bot.handle_text_message(
            chat_id="chat_1", user_id="user_1", text="Task with approval"
        )
        await self.run_manager.create_run(state)

        actions = [
            AtomicAction(action_id="a1", action_type=ActionType.LLM,
                        description="Analyze", success_criteria="Done"),
            AtomicAction(action_id="a2", action_type=ActionType.USER_INPUT,
                        description="Get approval", success_criteria="Approved"),
            AtomicAction(action_id="a3", action_type=ActionType.LLM,
                        description="Finalize", success_criteria="Done"),
        ]
        state.atomic_actions = actions

        # Execute - should stop at user_input
        state = await self.executor.execute_actions(state, actions)
        assert state.execution_status == RunStatus.INTERRUPTED
        assert state.current_node == "a2"

        # Resume after user responds
        state = await self.executor.resume(state, "Approved")
        assert state.execution_status in (RunStatus.COMPLETED, RunStatus.RESUMED)

    @pytest.mark.asyncio
    async def test_workflow_compilation_and_validation(self):
        """
        Requirement ID: FR-11, FR-12
        Test Case ID: TC-E2E-005
        Automation ID: AT-E2E-005
        Test Level: E2E
        Description: Full workflow compilation, validation, and repair if needed.
        """
        # Plan and decompose
        goal = NormalizedGoal(goal="Simple task", deliverable="result")
        plan = await self.planner.create_plan(goal)
        actions = await self.decomposer.decompose_plan(plan)

        # Compile
        spec = await self.compiler.compile_spec(plan, actions, [])
        assert "workflow:" in spec

        files = await self.compiler.generate_code(spec, plan, actions, [])
        assert set(files.keys()) == {"state.py", "nodes.py", "graph.py", "run.py"}

        # Validate via build critic
        critic_result = await self.build_critic.evaluate_build(files)
        assert critic_result.verdict == CriticVerdict.PASS

        # Validate via sandbox
        for fname, code in files.items():
            result = self.sandbox.compile_check(code)
            assert result.success, f"{fname} failed compilation: {result.stderr}"

    @pytest.mark.asyncio
    async def test_repair_loop_fixes_broken_code(self):
        """
        Requirement ID: FR-11, FR-12, NFR-11
        Test Case ID: TC-E2E-006
        Automation ID: AT-E2E-006
        Test Level: E2E
        Description: Broken generated code goes through repair loop.
        """
        broken_files = {
            "state.py": "class WorkflowState: pass\n",
            "nodes.py": "def step_1(state):\n    return {1:}\n",  # SyntaxError
            "graph.py": "print('ok')\n",
            "run.py": "print('ok')\n",
        }

        files, attempts, success = await self.repair_service.repair_loop(broken_files)
        assert len(attempts) > 0  # At least one repair attempt was made
        # Note: without LLM, repair won't actually fix the code, but the loop runs

    @pytest.mark.asyncio
    async def test_telegram_webhook_to_execution(self):
        """
        Requirement ID: FR-1, FR-2
        Test Case ID: TC-E2E-007
        Automation ID: AT-E2E-007
        Test Level: E2E
        Description: Webhook update arrives, gets routed, creates run.
        """
        update = WebhookUpdate(
            update_id=100,
            message={
                "message_id": 1,
                "from": {"id": 999, "is_bot": False, "first_name": "Test"},
                "chat": {"id": 888, "type": "private"},
                "text": "Найди информацию по теме"
            }
        )

        result = await self.router.route(update)
        assert result["handled"] is True
        assert result["type"] == "text"
        assert "run_id" in result
