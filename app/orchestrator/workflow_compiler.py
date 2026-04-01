"""Compiles workflow specs into executable LangGraph code."""
from __future__ import annotations

from typing import Any

from app.models.state_models import (
    ExecutionMode, Plan, AtomicAction, ToolBinding, RunState,
)


class WorkflowCompiler:
    def __init__(self, llm_client: Any = None):
        self.llm_client = llm_client

    async def compile_spec(
        self, plan: Plan, actions: list[AtomicAction], tool_bindings: list[ToolBinding]
    ) -> str:
        """Generate a workflow spec YAML from plan and actions."""
        lines = [
            "workflow:",
            f'  name: "generated_workflow"',
            '  version: "0.1"',
            f'  description: "Auto-generated workflow"',
            "",
            "  state_fields:",
            '    - name: "input_text"',
            '      type: "str"',
            '      default: ""',
            '    - name: "result"',
            '      type: "str"',
            '      default: ""',
            "",
            "  nodes:",
        ]

        for action in actions:
            lines.extend([
                f"    - id: \"{action.action_id}\"",
                f"      type: \"{action.action_type.value}\"",
                f'      description: "{action.description}"',
            ])
            if action.tool_name:
                lines.append(f'      tool_name: "{action.tool_name}"')
            lines.extend([
                '      inputs: ["input_text"]',
                '      outputs: ["result"]',
                f'      success_criteria: "{action.success_criteria}"',
                "",
            ])

        lines.extend([
            "  edges:",
            '    - from: "START"',
        ])
        if actions:
            lines.append(f'      to: "{actions[0].action_id}"')
            for i in range(len(actions) - 1):
                lines.extend([
                    f'    - from: "{actions[i].action_id}"',
                    f'      to: "{actions[i+1].action_id}"',
                ])
            lines.extend([
                f'    - from: "{actions[-1].action_id}"',
                '      to: "END"',
            ])

        return "\n".join(lines)

    async def generate_code(
        self,
        spec_yaml: str,
        plan: Plan,
        actions: list[AtomicAction],
        tool_bindings: list[ToolBinding],
    ) -> dict[str, str]:
        """Generate the 4 Python files from spec."""
        state_py = self._generate_state(actions)
        nodes_py = self._generate_nodes(actions, tool_bindings)
        graph_py = self._generate_graph(actions)
        run_py = self._generate_run()

        return {
            "state.py": state_py,
            "nodes.py": nodes_py,
            "graph.py": graph_py,
            "run.py": run_py,
        }

    def _generate_state(self, actions: list[AtomicAction]) -> str:
        return '''from typing import TypedDict, Annotated
from operator import add


class WorkflowState(TypedDict, total=False):
    input_text: str
    result: str
    messages: list[str]
    current_step: str
    error: str
'''

    def _generate_nodes(self, actions: list[AtomicAction], bindings: list[ToolBinding]) -> str:
        lines = [
            "from state import WorkflowState",
            "",
            "",
        ]
        for action in actions:
            lines.extend([
                f"def {action.action_id}(state: WorkflowState) -> dict:",
                f'    """Node: {action.description}"""',
                f'    return {{"current_step": "{action.action_id}", "result": ""}}',
                "",
                "",
            ])
        return "\n".join(lines)

    def _generate_graph(self, actions: list[AtomicAction]) -> str:
        lines = [
            "from langgraph.graph import StateGraph, START, END",
            "from langgraph.checkpoint.memory import MemorySaver",
            "from state import WorkflowState",
            "from nodes import *",
            "",
            "",
            "def build_graph():",
            "    builder = StateGraph(WorkflowState)",
            "",
        ]
        for action in actions:
            lines.append(f'    builder.add_node("{action.action_id}", {action.action_id})')

        if actions:
            lines.append(f'    builder.add_edge(START, "{actions[0].action_id}")')
            for i in range(len(actions) - 1):
                lines.append(
                    f'    builder.add_edge("{actions[i].action_id}", "{actions[i+1].action_id}")'
                )
            lines.append(f'    builder.add_edge("{actions[-1].action_id}", END)')

        lines.extend([
            "",
            "    checkpointer = MemorySaver()",
            "    return builder.compile(checkpointer=checkpointer)",
            "",
            "",
            "graph = build_graph()",
        ])
        return "\n".join(lines)

    def _generate_run(self) -> str:
        return '''from graph import graph


def main():
    config = {"configurable": {"thread_id": "default"}}
    initial_state = {"input_text": "", "messages": [], "current_step": "", "result": "", "error": ""}
    result = graph.invoke(initial_state, config)
    print("Final state:", result)


if __name__ == "__main__":
    main()
'''
