"""Classify code complexity using Claude Agent SDK."""
from __future__ import annotations

import asyncio
import subprocess
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query
from pydantic import BaseModel


class ComplexityResult(BaseModel):
    complexity: str  # low, medium, high, critical
    reasoning: str


CLASSIFIER_PROMPT = """\
Classify the complexity of this git diff. Respond with one of: low, medium, high, critical.

- low: trivial changes — typos, config tweaks, renames, comment edits
- medium: straightforward feature work — new functions, simple CRUD, tests
- high: complex logic — algorithms, state machines, concurrency, error handling
- critical: core system changes — security, auth, data migrations, architecture

Diff:
{diff}
"""


async def classify_diff(diff: str) -> ComplexityResult:
    """Send a diff to Claude for complexity classification."""
    async for message in query(
        prompt=CLASSIFIER_PROMPT.format(diff=diff[:4000]),
        options=ClaudeAgentOptions(
            model="claude-haiku-4-5-20251001",
            system_prompt="You are a code complexity classifier. Be concise.",
            max_turns=1,
            effort="low",
            disallowed_tools=["Bash", "Edit", "Write", "Glob", "Grep"],
            output_format={
                "type": "json_schema",
                "schema": ComplexityResult.model_json_schema(),
            },
        ),
    ):
        if isinstance(message, ResultMessage) and message.structured_output:
            return ComplexityResult.model_validate(message.structured_output)

    return ComplexityResult(complexity="medium", reasoning="classification unavailable")


def get_commit_diff(repo_path: str, sha: str) -> str:
    """Get the diff for a specific commit."""
    result = subprocess.run(
        ["git", "-C", repo_path, "diff", f"{sha}~1", sha, "--stat", "-p"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return ""
    return result.stdout


async def classify_commits(
    repo_path: str, shas: list[str]
) -> dict[str, ComplexityResult]:
    """Classify multiple commits concurrently."""
    results: dict[str, ComplexityResult] = {}

    async def _classify_one(sha: str) -> None:
        diff = get_commit_diff(repo_path, sha)
        if not diff:
            results[sha] = ComplexityResult(complexity="medium", reasoning="no diff")
            return
        results[sha] = await classify_diff(diff)

    await asyncio.gather(*[_classify_one(sha) for sha in shas])
    return results
