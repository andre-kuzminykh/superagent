"""Static sample data for tests."""

SAMPLE_VOICE_TRANSCRIPT = "Составь отчёт по новому рынку электромобилей в Саудовской Аравии и положи в Google Doc"

SAMPLE_SPEC_YAML = """
workflow:
  name: "ev_market_report"
  version: "0.1"
  description: "Research EV market in Saudi Arabia and create a Google Docs report"

  state_fields:
    - name: "input_text"
      type: "str"
      default: ""
    - name: "subtopics"
      type: "list[str]"
      default: "[]"
    - name: "search_results"
      type: "list[dict]"
      default: "[]"
    - name: "report_content"
      type: "str"
      default: ""
    - name: "doc_url"
      type: "str"
      default: ""

  nodes:
    - id: "identify_subtopics"
      type: "llm"
      description: "Identify research subtopics"
      inputs: ["input_text"]
      outputs: ["subtopics"]
      success_criteria: "List of 5+ subtopics"

    - id: "search_sources"
      type: "tool"
      description: "Search for market data"
      tool_name: "web_search"
      inputs: ["subtopics"]
      outputs: ["search_results"]
      success_criteria: "At least 3 sources per subtopic"

    - id: "synthesize_report"
      type: "llm"
      description: "Write the market report"
      inputs: ["search_results", "subtopics"]
      outputs: ["report_content"]
      success_criteria: "Report with intro, body, conclusion, sources"

    - id: "write_to_docs"
      type: "tool"
      description: "Create Google Doc"
      tool_name: "google_docs_write"
      inputs: ["report_content"]
      outputs: ["doc_url"]
      success_criteria: "Valid Google Docs URL returned"

  edges:
    - from: "START"
      to: "identify_subtopics"
    - from: "identify_subtopics"
      to: "search_sources"
    - from: "search_sources"
      to: "synthesize_report"
    - from: "synthesize_report"
      to: "write_to_docs"
    - from: "write_to_docs"
      to: "END"
"""

SAMPLE_VALID_STATE_PY = '''from typing import TypedDict

class WorkflowState(TypedDict, total=False):
    input_text: str
    result: str
    messages: list[str]
    current_step: str
    error: str
'''

SAMPLE_VALID_NODES_PY = '''from state import WorkflowState

def step_1(state: WorkflowState) -> dict:
    """Process input."""
    return {"result": "processed", "current_step": "step_1"}

def step_2(state: WorkflowState) -> dict:
    """Generate output."""
    return {"result": "complete", "current_step": "step_2"}
'''

SAMPLE_INVALID_NODES_PY = '''from state import WorkflowState

def step_1(state: WorkflowState) -> dict:
    return {"result" "done"}  # SyntaxError: missing comma
'''

SAMPLE_TRACEBACK_SYNTAX = """Traceback (most recent call last):
  File "nodes.py", line 4
    return {"result" "done"}
                     ^^^^^^
SyntaxError: invalid syntax. Perhaps you forgot a comma?
"""

SAMPLE_TRACEBACK_IMPORT = """Traceback (most recent call last):
  File "graph.py", line 2, in <module>
    from nodes import step_1
ModuleNotFoundError: No module named 'nodes'
"""

SAMPLE_TRACEBACK_RUNTIME = """Traceback (most recent call last):
  File "run.py", line 5, in <module>
    result = graph.invoke(initial_state)
  File "/lib/langgraph/graph.py", line 100, in invoke
    raise RuntimeError("Node 'step_3' not found in graph")
RuntimeError: Node 'step_3' not found in graph
"""
