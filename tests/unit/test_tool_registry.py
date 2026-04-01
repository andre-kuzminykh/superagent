"""Unit tests for the ToolRegistry service."""
from __future__ import annotations

import pytest

from app.models.state_models import (
    ToolDefinition, ToolBinding, AtomicAction, ActionType,
)
from app.orchestrator.tool_registry import ToolRegistry


class TestRegisterAndGet:

    def test_register_and_get_tool(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-01
        Automation ID: AT-FR-7-UNIT-01
        Test Level: Unit
        Description: A registered tool should be retrievable by name.
        """
        tool = tool_registry.get("web_search")
        assert tool is not None
        assert tool.tool_name == "web_search"
        assert tool.category == "retrieve"

    def test_get_returns_none_for_unknown(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-02
        Automation ID: AT-FR-7-UNIT-02
        Test Level: Unit
        Description: get should return None for an unregistered tool name.
        """
        result = tool_registry.get("nonexistent_tool")
        assert result is None


class TestListTools:

    def test_list_tools_returns_all(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-03
        Automation ID: AT-FR-7-UNIT-03
        Test Level: Unit
        Description: list_tools without category filter should return all registered tools.
        """
        tools = tool_registry.list_tools()
        assert len(tools) == 4

    def test_list_tools_filters_by_category(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-04
        Automation ID: AT-FR-7-UNIT-04
        Test Level: Unit
        Description: list_tools with category filter should return only matching tools.
        """
        retrieve_tools = tool_registry.list_tools(category="retrieve")
        assert len(retrieve_tools) == 2
        assert all(t.category == "retrieve" for t in retrieve_tools)

        human_tools = tool_registry.list_tools(category="human")
        assert len(human_tools) == 1
        assert human_tools[0].tool_name == "request_user_input"


class TestFindToolsForAction:

    def test_find_tools_with_explicit_tool_name(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-05
        Automation ID: AT-FR-7-UNIT-05
        Test Level: Unit
        Description: find_tools_for_action should return the exact tool when tool_name is specified.
        """
        action = AtomicAction(
            action_id="a1",
            action_type=ActionType.TOOL,
            description="Search the web",
            tool_name="web_search",
        )
        tools = tool_registry.find_tools_for_action(action)
        assert len(tools) == 1
        assert tools[0].tool_name == "web_search"

    def test_find_tools_with_keyword_matching(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-06
        Automation ID: AT-FR-7-UNIT-06
        Test Level: Unit
        Description: find_tools_for_action should match by description keywords when no tool_name is set.
        """
        action = AtomicAction(
            action_id="a1",
            action_type=ActionType.TOOL,
            description="search",
        )
        tools = tool_registry.find_tools_for_action(action)
        assert len(tools) >= 1
        tool_names = [t.tool_name for t in tools]
        assert "web_search" in tool_names

    def test_find_tools_returns_empty_for_non_tool_action(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-07
        Automation ID: AT-FR-7-UNIT-07
        Test Level: Unit
        Description: find_tools_for_action should return empty list for non-TOOL action types.
        """
        action = AtomicAction(
            action_id="a1",
            action_type=ActionType.LLM,
            description="Analyze data",
        )
        tools = tool_registry.find_tools_for_action(action)
        assert tools == []


class TestBindTools:

    def test_bind_tools_creates_bindings(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-08
        Automation ID: AT-FR-7-UNIT-08
        Test Level: Unit
        Description: bind_tools should create ToolBinding for each TOOL action with a matching tool.
        """
        actions = [
            AtomicAction(
                action_id="a1",
                action_type=ActionType.TOOL,
                description="Search the web",
                tool_name="web_search",
                tool_params={"query": "test"},
            ),
        ]
        bindings, missing, warnings = tool_registry.bind_tools(
            actions, user_scopes=["web_access"]
        )
        assert len(bindings) == 1
        assert bindings[0].action_id == "a1"
        assert bindings[0].tool_name == "web_search"
        assert bindings[0].resolved_params == {"query": "test"}
        assert missing == []
        assert warnings == []

    def test_bind_tools_reports_missing_scopes(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-09
        Automation ID: AT-FR-7-UNIT-09
        Test Level: Unit
        Description: bind_tools should report scopes that the user does not have.
        """
        actions = [
            AtomicAction(
                action_id="a1",
                action_type=ActionType.TOOL,
                description="Write to docs",
                tool_name="google_docs_write",
            ),
        ]
        bindings, missing, warnings = tool_registry.bind_tools(
            actions, user_scopes=[]
        )
        assert len(bindings) == 1
        assert "google_docs_write" in missing

    def test_bind_tools_reports_warnings_for_unmatched(self, tool_registry):
        """
        Requirement ID: FR-7
        Test Case ID: TC-FR-7-10
        Automation ID: AT-FR-7-UNIT-10
        Test Level: Unit
        Description: bind_tools should add a warning when no tool is found for a TOOL action.
        """
        actions = [
            AtomicAction(
                action_id="a1",
                action_type=ActionType.TOOL,
                description="Use a nonexistent tool",
                tool_name="does_not_exist",
            ),
        ]
        bindings, missing, warnings = tool_registry.bind_tools(actions)
        assert len(bindings) == 0
        assert any("No tool found" in w for w in warnings)
