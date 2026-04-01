"""Auto-repair service for generated workflow code."""
from __future__ import annotations

from typing import Any

from app.models.state_models import (
    CriticResult, CriticVerdict, ErrorClass, RepairAttempt,
)
from app.orchestrator.critic import BuildCritic
from app.infra.sandbox import Sandbox, SandboxResult


class RepairService:
    def __init__(
        self,
        build_critic: BuildCritic | None = None,
        sandbox: Sandbox | None = None,
        llm_client: Any = None,
        max_attempts: int = 3,
    ):
        self.build_critic = build_critic or BuildCritic()
        self.sandbox = sandbox or Sandbox()
        self.llm_client = llm_client
        self.max_attempts = max_attempts

    async def repair_loop(
        self,
        files: dict[str, str],
        spec_yaml: str = "",
        traceback: str = "",
    ) -> tuple[dict[str, str], list[RepairAttempt], bool]:
        attempts: list[RepairAttempt] = []

        for attempt_num in range(1, self.max_attempts + 1):
            # Evaluate current state
            critic_result = await self.build_critic.evaluate_build(
                files=files, spec_yaml=spec_yaml, traceback=traceback
            )

            if critic_result.verdict == CriticVerdict.PASS:
                return files, attempts, True

            if critic_result.verdict == CriticVerdict.ESCALATE:
                attempts.append(RepairAttempt(
                    attempt_number=attempt_num,
                    error_class=critic_result.error_class or ErrorClass.RUNTIME_ERROR,
                    validation_result="escalated",
                    success=False,
                ))
                return files, attempts, False

            # Apply repair
            patched_files = await self._apply_repair(files, critic_result)

            # Validate
            validation_ok, validation_msg = await self._validate(patched_files)

            attempt = RepairAttempt(
                attempt_number=attempt_num,
                error_class=critic_result.error_class or ErrorClass.RUNTIME_ERROR,
                patch_plan=critic_result.fix_strategy,
                patched_files={k: "patched" for k in patched_files if patched_files[k] != files.get(k)},
                validation_result=validation_msg,
                success=validation_ok,
            )
            attempts.append(attempt)

            if validation_ok:
                return patched_files, attempts, True

            files = patched_files
            traceback = validation_msg if not validation_ok else ""

        return files, attempts, False

    async def _apply_repair(
        self, files: dict[str, str], critic_result: CriticResult
    ) -> dict[str, str]:
        # In production, LLM generates patches based on critic feedback
        patched = dict(files)
        for fname in critic_result.files_to_change:
            if fname in patched:
                # Placeholder: in production, LLM patches the file
                patched[fname] = patched[fname]
        return patched

    async def _validate(self, files: dict[str, str]) -> tuple[bool, str]:
        errors = []
        for fname, code in files.items():
            result = self.sandbox.compile_check(code)
            if not result.success:
                errors.append(f"{fname}: {result.stderr}")

        if errors:
            return False, "\n".join(errors)
        return True, "All validations passed"
