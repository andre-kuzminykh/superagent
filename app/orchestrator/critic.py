"""Step-level and build-level critic for quality control."""
from __future__ import annotations

from typing import Any

from app.models.state_models import (
    CriticResult, CriticVerdict, ErrorClass,
    AtomicAction, RunState,
)


class StepCritic:
    def __init__(self, llm_client: Any = None):
        self.llm_client = llm_client
        self.min_score = 0.5

    async def evaluate_step(
        self,
        action: AtomicAction,
        result: dict[str, Any],
        state: RunState,
    ) -> CriticResult:
        issues = []
        score = 1.0

        # Check for errors
        if "error" in result and result["error"]:
            issues.append(f"Execution error: {result['error']}")
            score = 0.0
            return CriticResult(
                verdict=CriticVerdict.RETRY,
                score=score,
                issues=issues,
                root_cause=result["error"],
            )

        # Check output presence
        if "output" not in result or not result["output"]:
            issues.append("Empty output")
            score = 0.3

        # Check output schema conformance (simplified)
        if action.success_criteria and "output" in result:
            # In production, LLM evaluates if output meets criteria
            pass

        verdict = CriticVerdict.PASS if score >= self.min_score else CriticVerdict.RETRY
        return CriticResult(verdict=verdict, score=score, issues=issues)


class BuildCritic:
    def __init__(self):
        self.max_repair_attempts = 3

    async def evaluate_build(
        self,
        files: dict[str, str],
        spec_yaml: str = "",
        traceback: str = "",
    ) -> CriticResult:
        issues = []
        error_class = None

        # Check file presence
        required = {"state.py", "nodes.py", "graph.py", "run.py"}
        missing = required - set(files.keys())
        if missing:
            issues.append(f"Missing files: {missing}")
            return CriticResult(
                verdict=CriticVerdict.REPAIR,
                score=0.0,
                issues=issues,
                error_class=ErrorClass.CODEGEN_ERROR,
                root_cause=f"Missing files: {missing}",
                files_to_change=list(missing),
                tests_to_run=["compile", "import"],
            )

        # Check syntax
        for fname, code in files.items():
            try:
                compile(code, fname, "exec")
            except SyntaxError as e:
                issues.append(f"Syntax error in {fname}: {e}")
                error_class = ErrorClass.CODEGEN_ERROR

        if error_class:
            return CriticResult(
                verdict=CriticVerdict.REPAIR,
                score=0.0,
                issues=issues,
                error_class=error_class,
                root_cause=issues[0],
                fix_strategy=["Fix syntax errors"],
                files_to_change=[f for f in files if any(f in i for i in issues)],
                tests_to_run=["compile"],
            )

        # Check traceback
        if traceback:
            error_class = self._classify_traceback(traceback)
            return CriticResult(
                verdict=CriticVerdict.REPAIR,
                score=0.2,
                issues=[traceback],
                error_class=error_class,
                root_cause=traceback.split("\n")[-1] if traceback else "Unknown",
                fix_strategy=["Analyze and fix traceback"],
                tests_to_run=["compile", "import", "smoke"],
            )

        return CriticResult(verdict=CriticVerdict.PASS, score=1.0)

    def _classify_traceback(self, traceback: str) -> ErrorClass:
        tb_lower = traceback.lower()
        if "syntaxerror" in tb_lower:
            return ErrorClass.CODEGEN_ERROR
        if "importerror" in tb_lower or "modulenotfounderror" in tb_lower:
            return ErrorClass.CODEGEN_ERROR
        if "routing" in tb_lower or "edge" in tb_lower:
            return ErrorClass.ROUTING_ERROR
        if "recursion" in tb_lower or "infinite" in tb_lower:
            return ErrorClass.INFINITE_LOOP_RISK
        if "tool" in tb_lower or "contract" in tb_lower:
            return ErrorClass.TOOL_CONTRACT_ERROR
        return ErrorClass.RUNTIME_ERROR
