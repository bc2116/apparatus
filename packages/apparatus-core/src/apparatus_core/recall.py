"""Grounded Library recall with explicit abstention and current-source evidence."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Any, TypedDict

from apparatus_core.ignore import IgnoreReport
from apparatus_core.library import index
from apparatus_core.receipts import write_receipt
from apparatus_core.retention import operation


RECALL_ABSTAIN_THRESHOLD = 0.0


NoExtractionsError = index.NoExtractionsError


class Evidence(TypedDict):
    source: str
    snippet: str
    score: float


class _RecallRetry(TypedDict, total=False):
    retry_phrase: str


class RecallEnvelope(_RecallRetry):
    status: str
    question: str
    threshold: float
    evidence: list[Evidence]
    generated_at: str
    coverage: dict


def _question_subject(question: str) -> str | None:
    """Remove only a recognized question frame. Never drop subject terms."""
    if len(question) > 256:
        return None
    match = re.fullmatch(
        r"(?:what|when|where) (?:is|are) (?:the )?(.+)\?",
        " ".join(question.split()), re.IGNORECASE | re.ASCII,
    )
    if not match:
        return None
    words = match[1].split()
    if not 2 <= len(words) <= 8:
        return None
    for word in words:
        if not re.fullmatch(r"[A-Za-z0-9]+(?:[-._][A-Za-z0-9]+)*", word):
            return None
        if any(part in {
            "no", "not", "never", "none", "neither", "nor", "without", "except",
            "excluding", "unless", "and", "or", "but", "versus", "vs", "instead",
        } for part in re.split(r"[-._]", word.lower())):
            return None
    return " ".join(words)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _timestamp(now: datetime) -> str:
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def recall(
    workspace: str | Path,
    question: str,
    limit: int = 5,
    *,
    write: Callable[[str | Path, str, dict[str, Any]], object] = write_receipt,
    report_ignore: Callable[[IgnoreReport], None] | None = None,
    task_id: str | None = None,
) -> RecallEnvelope:
    """Retrieve evidence under one frozen task context."""
    with operation(workspace, task_id=task_id):
        return _recall(workspace, question, limit, write=write, report_ignore=report_ignore)


def _recall(
    workspace: str | Path, question: str, limit: int, *,
    write: Callable[[str | Path, str, dict[str, Any]], object],
    report_ignore: Callable[[IgnoreReport], None] | None,
) -> RecallEnvelope:
    """Retrieve evidence without persisting questions or routine receipts."""
    workspace_path = Path(workspace)
    if not workspace_path.exists() or not workspace_path.is_dir():
        raise ValueError("workspace path is not a directory")
    if limit < 1:
        raise ValueError("limit must be positive")

    result = index.retrieve(workspace_path, question, limit, retry_subject=_question_subject)
    hits, ignore_report = result
    qualifying = [hit for hit in hits if hit.score >= RECALL_ABSTAIN_THRESHOLD]
    evidence: list[Evidence] = [
        {"source": hit.source_path, "snippet": hit.snippet, "score": hit.score}
        for hit in qualifying
    ]
    envelope: RecallEnvelope = {
        "status": "grounded" if evidence else "abstained",
        "question": question,
        "threshold": RECALL_ABSTAIN_THRESHOLD,
        "evidence": evidence,
        "generated_at": _timestamp(_utcnow()),
        "coverage": result.coverage.as_dict(),
    }
    if result.retry_phrase is not None:
        envelope["retry_phrase"] = result.retry_phrase
    if report_ignore is not None:
        report_ignore(ignore_report)
    return envelope
