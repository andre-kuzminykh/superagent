"""Registry of available tools and capability matching."""
from __future__ import annotations

from typing import Any

from app.models.state_models import ToolDefinition, ToolBinding, AtomicAction, ActionType


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        self._tools[tool.tool_name] = tool

    def get(self, tool_name: str) -> ToolDefinition | None:
        return self._tools.get(tool_name)

    def list_tools(self, category: str | None = None) -> list[ToolDefinition]:
        tools = list(self._tools.values())
        if category:
            tools = [t for t in tools if t.category == category]
        return tools

    def find_tools_for_action(self, action: AtomicAction) -> list[ToolDefinition]:
        if action.action_type != ActionType.TOOL:
            return []
        if action.tool_name:
            tool = self.get(action.tool_name)
            return [tool] if tool else []
        # Match by description keywords (simplified)
        matches = []
        keywords = action.description.lower().split()
        for tool in self._tools.values():
            if any(kw in tool.description.lower() for kw in keywords):
                matches.append(tool)
        return matches

    def bind_tools(
        self, actions: list[AtomicAction], user_scopes: list[str] | None = None
    ) -> tuple[list[ToolBinding], list[str], list[str]]:
        bindings: list[ToolBinding] = []
        missing_scopes: list[str] = []
        warnings: list[str] = []

        for action in actions:
            if action.action_type != ActionType.TOOL:
                continue
            tools = self.find_tools_for_action(action)
            if not tools:
                warnings.append(f"No tool found for action {action.action_id}")
                continue

            tool = tools[0]
            # Check scopes
            if user_scopes is not None:
                for scope in tool.required_scopes:
                    if scope not in user_scopes:
                        missing_scopes.append(scope)

            bindings.append(
                ToolBinding(
                    action_id=action.action_id,
                    tool_name=tool.tool_name,
                    resolved_params=action.tool_params,
                )
            )

        return bindings, missing_scopes, warnings
