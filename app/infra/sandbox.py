"""Sandboxed execution of generated Python code."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SandboxResult:
    success: bool
    stdout: str
    stderr: str
    return_code: int


class Sandbox:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    def run_code(self, code: str, working_dir: str | None = None) -> SandboxResult:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, dir=working_dir
        ) as f:
            f.write(code)
            f.flush()
            temp_path = f.name

        try:
            result = subprocess.run(
                [sys.executable, temp_path],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=working_dir,
                env=self._restricted_env(),
            )
            return SandboxResult(
                success=result.returncode == 0,
                stdout=result.stdout,
                stderr=result.stderr,
                return_code=result.returncode,
            )
        except subprocess.TimeoutExpired:
            return SandboxResult(
                success=False,
                stdout="",
                stderr=f"Execution timed out after {self.timeout}s",
                return_code=-1,
            )
        finally:
            os.unlink(temp_path)

    def compile_check(self, code: str) -> SandboxResult:
        try:
            compile(code, "<sandbox>", "exec")
            return SandboxResult(success=True, stdout="Compilation OK", stderr="", return_code=0)
        except SyntaxError as e:
            return SandboxResult(
                success=False, stdout="", stderr=str(e), return_code=1
            )

    def import_check(self, file_path: str) -> SandboxResult:
        check_code = f"import importlib.util; spec = importlib.util.spec_from_file_location('mod', '{file_path}'); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); print('Import OK')"
        return self.run_code(check_code, working_dir=str(Path(file_path).parent))

    def _restricted_env(self) -> dict[str, str]:
        env = os.environ.copy()
        for key in ["OPENAI_API_KEY", "GOOGLE_CREDENTIALS_PATH", "DATABASE_URL", "TELEGRAM_BOT_TOKEN"]:
            env.pop(key, None)
        return env
