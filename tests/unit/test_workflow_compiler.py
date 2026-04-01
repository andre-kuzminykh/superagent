"""Unit tests for WorkflowCompiler."""
from __future__ import annotations

import pytest

from app.models.state_models import AtomicAction, ActionType, ToolBinding


# ─── WorkflowCompiler Tests ───


@pytest.mark.asyncio
async def test_compile_spec_returns_yaml(workflow_compiler, sample_plan, sample_atomic_actions):
    """
    Requirement ID: FR-006
    Test Case ID: TC-FR-006-01
    Automation ID: AT-FR-006-UNIT-01
    Test Level: Unit
    Description: compile_spec returns a YAML string starting with 'workflow:' header.
    """
    spec = await workflow_compiler.compile_spec(
        plan=sample_plan, actions=sample_atomic_actions, tool_bindings=[]
    )

    assert isinstance(spec, str)
    assert spec.startswith("workflow:")


@pytest.mark.asyncio
async def test_compile_spec_includes_actions(
    workflow_compiler, sample_plan, sample_atomic_actions
):
    """
    Requirement ID: FR-006
    Test Case ID: TC-FR-006-02
    Automation ID: AT-FR-006-UNIT-02
    Test Level: Unit
    Description: compile_spec output includes each action_id from the provided actions.
    """
    spec = await workflow_compiler.compile_spec(
        plan=sample_plan, actions=sample_atomic_actions, tool_bindings=[]
    )

    for action in sample_atomic_actions:
        assert action.action_id in spec


@pytest.mark.asyncio
async def test_generate_code_returns_four_files(
    workflow_compiler, sample_plan, sample_atomic_actions
):
    """
    Requirement ID: FR-011
    Test Case ID: TC-FR-011-11
    Automation ID: AT-FR-011-UNIT-11
    Test Level: Unit
    Description: generate_code returns a dict with exactly the 4 required files.
    """
    spec = await workflow_compiler.compile_spec(
        plan=sample_plan, actions=sample_atomic_actions, tool_bindings=[]
    )
    files = await workflow_compiler.generate_code(
        spec_yaml=spec,
        plan=sample_plan,
        actions=sample_atomic_actions,
        tool_bindings=[],
    )

    assert isinstance(files, dict)
    assert set(files.keys()) == {"state.py", "nodes.py", "graph.py", "run.py"}


@pytest.mark.asyncio
async def test_generated_state_compiles(
    workflow_compiler, sample_plan, sample_atomic_actions
):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-05
    Automation ID: AT-FR-012-UNIT-05
    Test Level: Unit
    Description: Generated state.py passes Python compile() without SyntaxError.
    """
    spec = await workflow_compiler.compile_spec(
        plan=sample_plan, actions=sample_atomic_actions, tool_bindings=[]
    )
    files = await workflow_compiler.generate_code(
        spec_yaml=spec,
        plan=sample_plan,
        actions=sample_atomic_actions,
        tool_bindings=[],
    )

    compile(files["state.py"], "state.py", "exec")


@pytest.mark.asyncio
async def test_generated_nodes_compiles(
    workflow_compiler, sample_plan, sample_atomic_actions
):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-06
    Automation ID: AT-FR-012-UNIT-06
    Test Level: Unit
    Description: Generated nodes.py passes Python compile() without SyntaxError.
    """
    spec = await workflow_compiler.compile_spec(
        plan=sample_plan, actions=sample_atomic_actions, tool_bindings=[]
    )
    files = await workflow_compiler.generate_code(
        spec_yaml=spec,
        plan=sample_plan,
        actions=sample_atomic_actions,
        tool_bindings=[],
    )

    compile(files["nodes.py"], "nodes.py", "exec")


@pytest.mark.asyncio
async def test_generated_graph_compiles(
    workflow_compiler, sample_plan, sample_atomic_actions
):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-07
    Automation ID: AT-FR-012-UNIT-07
    Test Level: Unit
    Description: Generated graph.py passes Python compile() for syntax correctness.
    """
    spec = await workflow_compiler.compile_spec(
        plan=sample_plan, actions=sample_atomic_actions, tool_bindings=[]
    )
    files = await workflow_compiler.generate_code(
        spec_yaml=spec,
        plan=sample_plan,
        actions=sample_atomic_actions,
        tool_bindings=[],
    )

    # compile() checks syntax only; import errors from langgraph are expected
    compile(files["graph.py"], "graph.py", "exec")


@pytest.mark.asyncio
async def test_generated_run_compiles(
    workflow_compiler, sample_plan, sample_atomic_actions
):
    """
    Requirement ID: FR-012
    Test Case ID: TC-FR-012-08
    Automation ID: AT-FR-012-UNIT-08
    Test Level: Unit
    Description: Generated run.py passes Python compile() without SyntaxError.
    """
    spec = await workflow_compiler.compile_spec(
        plan=sample_plan, actions=sample_atomic_actions, tool_bindings=[]
    )
    files = await workflow_compiler.generate_code(
        spec_yaml=spec,
        plan=sample_plan,
        actions=sample_atomic_actions,
        tool_bindings=[],
    )

    compile(files["run.py"], "run.py", "exec")


@pytest.mark.asyncio
async def test_generate_code_with_empty_actions(workflow_compiler, sample_plan):
    """
    Requirement ID: FR-006
    Test Case ID: TC-FR-006-03
    Automation ID: AT-FR-006-UNIT-03
    Test Level: Unit
    Description: generate_code with empty actions still returns 4 valid files.
    """
    spec = await workflow_compiler.compile_spec(
        plan=sample_plan, actions=[], tool_bindings=[]
    )
    files = await workflow_compiler.generate_code(
        spec_yaml=spec,
        plan=sample_plan,
        actions=[],
        tool_bindings=[],
    )

    assert set(files.keys()) == {"state.py", "nodes.py", "graph.py", "run.py"}
    for fname, code in files.items():
        compile(code, fname, "exec")
