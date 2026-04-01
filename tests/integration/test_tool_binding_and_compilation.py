"""Integration tests for tool binding and workflow compilation.

Tests the pipeline: plan + actions -> tool retrieval -> tool binding -> workflow compilation.
"""
from __future__ import annotations

import pytest

from app.models.state_models import (
    ActionType, AtomicAction, ExecutionMode, NormalizedGoal,
    Plan, PlanStep, ToolBinding, ToolDefinition,
)


pytestmark = pytest.mark.asyncio


class TestActionsBoundToTools:

    async def test_actions_bound_to_tools(
        self, tool_registry, sample_atomic_actions,
    ):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-INT-01
        Automation ID: AT-FR-7-INT-01
        Test Level: Integration
        Description: Register tools in the registry, then bind_tools with actions
        that reference those tools. Bindings are created for all TOOL-type actions.
        """
        tool_actions = [
            a for a in sample_atomic_actions if a.action_type == ActionType.TOOL
        ]
        assert len(tool_actions) >= 1

        bindings, missing_scopes, warnings = tool_registry.bind_tools(
            sample_atomic_actions, user_scopes=["web_access", "google_docs_write"]
        )

        assert len(bindings) == len(tool_actions)
        for binding in bindings:
            assert binding.tool_name
            assert binding.action_id


class TestMissingToolProducesWarning:

    async def test_missing_tool_produces_warning(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-INT-02
        Automation ID: AT-FR-7-INT-02
        Test Level: Integration
        Description: When an action references an unknown tool, bind_tools
        produces a warning instead of a binding.
        """
        actions = [
            AtomicAction(
                action_id="a_unknown",
                action_type=ActionType.TOOL,
                description="Use unknown tool",
                tool_name="nonexistent_tool",
                success_criteria="done",
            ),
        ]

        bindings, missing_scopes, warnings = tool_registry.bind_tools(actions)
        assert len(bindings) == 0
        assert len(warnings) >= 1
        assert "a_unknown" in warnings[0]


class TestMissingScopeReported:

    async def test_missing_scope_reported(self, tool_registry):
        """
        Requirement ID: FR-6
        Test Case ID: TC-FR-6-INT-02
        Automation ID: AT-FR-6-INT-02
        Test Level: Integration
        Description: When a tool requires a scope the user does not have,
        missing_scopes is returned from bind_tools.
        """
        actions = [
            AtomicAction(
                action_id="a_web",
                action_type=ActionType.TOOL,
                description="Search the web",
                tool_name="web_search",
                success_criteria="results found",
            ),
        ]

        # User has no scopes at all
        bindings, missing_scopes, warnings = tool_registry.bind_tools(
            actions, user_scopes=[]
        )

        assert len(bindings) == 1
        assert "web_access" in missing_scopes


class TestCompileSpecFromBoundPlan:

    async def test_compile_spec_from_bound_plan(
        self, workflow_compiler, sample_plan, sample_atomic_actions,
    ):
        """
        Requirement ID: FR-12
        Test Case ID: TC-FR-12-INT-01
        Automation ID: AT-FR-12-INT-01
        Test Level: Integration
        Description: Given a plan, actions, and tool bindings, compile_spec
        produces a YAML string containing node definitions and edges.
        """
        bindings = [
            ToolBinding(action_id="action_2", tool_name="web_search", resolved_params={}),
            ToolBinding(action_id="action_4", tool_name="google_docs_write", resolved_params={}),
        ]

        spec_yaml = await workflow_compiler.compile_spec(
            plan=sample_plan,
            actions=sample_atomic_actions,
            tool_bindings=bindings,
        )

        assert isinstance(spec_yaml, str)
        assert "nodes:" in spec_yaml
        assert "edges:" in spec_yaml
        assert "action_1" in spec_yaml
        assert "action_2" in spec_yaml
        assert "START" in spec_yaml
        assert "END" in spec_yaml


class TestGenerateCodeFromSpec:

    async def test_generate_code_from_spec(
        self, workflow_compiler, sample_plan, sample_atomic_actions,
    ):
        """
        Requirement ID: FR-12
        Test Case ID: TC-FR-12-INT-02
        Automation ID: AT-FR-12-INT-02
        Test Level: Integration
        Description: compile_spec followed by generate_code produces 4 Python files,
        all of which are syntactically valid.
        """
        bindings = [
            ToolBinding(action_id="action_2", tool_name="web_search", resolved_params={}),
            ToolBinding(action_id="action_4", tool_name="google_docs_write", resolved_params={}),
        ]

        spec_yaml = await workflow_compiler.compile_spec(
            plan=sample_plan,
            actions=sample_atomic_actions,
            tool_bindings=bindings,
        )

        files = await workflow_compiler.generate_code(
            spec_yaml=spec_yaml,
            plan=sample_plan,
            actions=sample_atomic_actions,
            tool_bindings=bindings,
        )

        assert set(files.keys()) == {"state.py", "nodes.py", "graph.py", "run.py"}

        for filename, code in files.items():
            try:
                compile(code, filename, "exec")
            except SyntaxError as e:
                pytest.fail(f"Syntax error in generated {filename}: {e}")


class TestFullPlanToCodePipeline:

    async def test_full_plan_to_code_pipeline(
        self, planner, decomposer, tool_registry, workflow_compiler,
    ):
        """
        Requirement ID: FR-12
        Test Case ID: TC-FR-12-INT-03
        Automation ID: AT-FR-12-INT-03
        Test Level: Integration
        Description: End-to-end pipeline from Planner goal normalization through
        Decomposer, ToolRegistry binding, to WorkflowCompiler code generation,
        producing 4 compilable Python files.
        """
        # Step 1: Normalize goal
        goal = await planner.normalize_goal("Search the web and write a report")

        # Step 2: Create plan
        plan = await planner.create_plan(goal)
        assert len(plan.steps) > 0

        # Step 3: Decompose plan
        actions = await decomposer.decompose_plan(plan)
        assert len(actions) > 0

        # Step 4: Bind tools
        bindings, missing_scopes, warnings = tool_registry.bind_tools(
            actions, user_scopes=["web_access", "google_docs_write"]
        )

        # Step 5: Compile spec
        spec_yaml = await workflow_compiler.compile_spec(
            plan=plan, actions=actions, tool_bindings=bindings,
        )
        assert "workflow:" in spec_yaml

        # Step 6: Generate code
        files = await workflow_compiler.generate_code(
            spec_yaml=spec_yaml,
            plan=plan,
            actions=actions,
            tool_bindings=bindings,
        )
        assert len(files) == 4

        for filename, code in files.items():
            compile(code, filename, "exec")
