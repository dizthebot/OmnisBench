# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

# The interpreter answers are graded under. A run records its Python version, and
# verify switches to that version, because a newer Python can pass code an older one
# failed (3.14 evaluates annotations lazily, so a missing `from typing import List`
# no longer raises NameError).
_interpreter: str = sys.executable

# Return code a sandboxed run reports when it hits its time limit.
TIMEOUT_RC = 124


def set_interpreter(path: str | None) -> None:
    """Grade with the Python at ``path``. ``None`` puts back the current interpreter."""
    global _interpreter
    _interpreter = path or sys.executable


def interpreter() -> str:
    return _interpreter


def run_python(code: str, timeout_s: float) -> tuple[int, str]:
    """Run untrusted Python in a fresh subprocess. Returns (returncode, output).

    Isolation in v0: fresh interpreter, throwaway temp CWD, hard timeout, no shell.
    (Network egress hardening / seccomp is a v1 item; see spec risk table.)
    """
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "prog.py"
        script.write_text(code, encoding="utf-8")
        try:
            proc = subprocess.run(
                [_interpreter, "-I", str(script)],
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
            return proc.returncode, (proc.stdout + proc.stderr)
        except subprocess.TimeoutExpired:
            return TIMEOUT_RC, "TIMEOUT"


def run_python_io(code: str, stdin: str, timeout_s: float) -> tuple[int, str, str]:
    """Run untrusted Python feeding ``stdin``, returning (returncode, stdout, stderr).

    Same isolation as ``run_python`` (fresh ``-I`` interpreter, throwaway CWD, hard
    timeout, no shell), but stdout and stderr are kept separate so a grader can compare
    program output against an expected answer. Used for stdin/stdout problems such as
    LiveCodeBench.
    """
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "prog.py"
        script.write_text(code, encoding="utf-8")
        try:
            proc = subprocess.run(
                [_interpreter, "-I", str(script)],
                cwd=tmp,
                input=stdin,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
            return proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired:
            return TIMEOUT_RC, "", "TIMEOUT"
