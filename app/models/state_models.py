"""Runtime state models for the Voice-first Telegram LangGraph Agent."""
from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class InputModality(str, enum.Enum):
    VOICE = "voice"
    TEXT = "text"


class ExecutionMode(str, enum.Enum):
    EXECUTE_TASK = "execute_task"
    AUTHOR_WORKFLOW = "author_workflow"


class ActionType(str, enum.Enum):
    LLM = "llm"
    TOOL = "tool"
    CODE = "code"
    USER_INPUT = "user_input"


class RunStatus(str, enum.Enum):
    RECEIVED = "received"
    TRANSCRIBED = "transcribed"
    UNDERSTOOD = "understood"
    PLANNED = "planned"
    WAITING_FOR_USER = "waiting_for_user"
    TOOLS_BOUND = "tools_bound"
    GRAPH_BUILT = "graph_built"
    EXECUTING = "executing"
    INTERRUPTED = "interrupted"
    RESUMED = "resumed"
    ARTIFACT_READY = "artifact_ready"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    FAILED = "failed"
    ESCALATED = "escalated"


class CriticVerdict(str, enum.Enum):
    PASS = "pass"
    RETRY = "retry"
    REPAIR = "repair"
    ESCALATE = "escalate"


class ErrorClass(str, enum.Enum):
    SPEC_ERROR = "spec_error"
    CODEGEN_ERROR = "codegen_error"
    ROUTING_ERROR = "routing_error"
    TOOL_CONTRACT_ERROR = "tool_contract_error"
    RUNTIME_ERROR = "runtime_error"
    INFINITE_LOOP_RISK = "infinite_loop_risk"


class ResponseType(str, enum.Enum):
    CHOICE = "choice"
    TEXT = "text"
    FILE = "file"


class NormalizedGoal(BaseModel):
    goal: str
    deliverable: str = ""
    constraints: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    deadline: str | None = None


class AtomicAction(BaseModel):
    action_id: str
    action_type: ActionType
    description: str
    tool_name: str | None = None
    tool_params: dict[str, Any] = Field(default_factory=dict)
    success_criteria: str = ""
    dependencies: list[str] = Field(default_factory=list)


class PlanStep(BaseModel):
    step_id: str
    description: str
    actions: list[AtomicAction] = Field(default_factory=list)
    success_criteria: str = ""


class Plan(BaseModel):
    execution_mode: ExecutionMode
    steps: list[PlanStep] = Field(default_factory=list)
    required_tools: list[str] = Field(default_factory=list)
    clarifications: list[str] = Field(default_factory=list)


class ToolDefinition(BaseModel):
    tool_name: str
    category: str  # retrieve, execution, human, control
    description: str
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
    required_scopes: list[str] = Field(default_factory=list)


class ToolBinding(BaseModel):
    action_id: str
    tool_name: str
    resolved_params: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class InterruptPayload(BaseModel):
    tool_name: str = "request_user_input"
    response_type: ResponseType
    question: str
    choices: list[str] = Field(default_factory=list)
    affected_state_fields: list[str] = Field(default_factory=list)


class CriticResult(BaseModel):
    verdict: CriticVerdict
    score: float = 0.0
    issues: list[str] = Field(default_factory=list)
    root_cause: str = ""
    error_class: ErrorClass | None = None
    fix_strategy: list[str] = Field(default_factory=list)
    files_to_change: list[str] = Field(default_factory=list)
    tests_to_run: list[str] = Field(default_factory=list)


class RepairAttempt(BaseModel):
    attempt_number: int
    error_class: ErrorClass
    patch_plan: list[str] = Field(default_factory=list)
    patched_files: dict[str, str] = Field(default_factory=dict)
    validation_result: str = ""
    success: bool = False


class Artifact(BaseModel):
    artifact_id: str
    artifact_type: str  # report, memo, research_pack
    content: dict[str, Any] = Field(default_factory=dict)
    artifact_url: str | None = None
    delivery_status: str = "pending"


class RunState(BaseModel):
    """Main runtime state that flows through the LangGraph."""
    run_id: str
    user_id: str = ""
    chat_id: str = ""
    thread_id: str = ""
    input_modality: InputModality = InputModality.TEXT
    raw_input: str = ""
    voice_file_url: str | None = None
    transcript: str = ""
    normalized_goal: NormalizedGoal | None = None
    clarifications: list[str] = Field(default_factory=list)
    plan: Plan | None = None
    atomic_actions: list[AtomicAction] = Field(default_factory=list)
    selected_tools: list[ToolDefinition] = Field(default_factory=list)
    tool_bindings: list[ToolBinding] = Field(default_factory=list)
    workflow_spec: str = ""
    generated_files: dict[str, str] = Field(default_factory=dict)
    execution_status: RunStatus = RunStatus.RECEIVED
    current_node: str = ""
    current_action_index: int = 0
    interrupt_payload: InterruptPayload | None = None
    critic_log: list[CriticResult] = Field(default_factory=list)
    repair_attempts: list[RepairAttempt] = Field(default_factory=list)
    artifacts: list[Artifact] = Field(default_factory=list)
    final_summary: str = ""
    error_message: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
