from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

import pytest

from apparatus_core import recall, records
from apparatus_core.cache import library_cache_root
from apparatus_core.check import check_workspace
from apparatus_core.commands import recall as recall_command
from apparatus_core.library import index
from apparatus_core.library.ingest import ingest_library
from apparatus_core.render import render_workspace


def _workspace(path: Path) -> Path:
    path.mkdir()
    (path / "AGENTS.md").write_text("# Fixture canon\n", encoding="utf-8")
    (path / "Welcome.md").write_text("Welcome\n", encoding="utf-8")
    for relative in (
        "Goals",
        "Decisions",
        "Projects",
        "Library",
        "Deliverables",
        "Memory/People",
        "Memory/Facts",
        "System",
    ):
        (path / relative).mkdir(parents=True, exist_ok=True)
    render_workspace(path)
    return path


def _prepared(monkeypatch, tmp_path) -> Path:
    workspace = _workspace(tmp_path / "workspace")
    monkeypatch.setenv("APPARATUS_HOME", str(tmp_path / "apparatus-home"))
    (workspace / "Library/notes.txt").write_text(
        "The cobalt calibration phrase belongs in this fixture.", encoding="utf-8"
    )
    ingest_library(workspace)
    return workspace


def _recall_receipts(workspace: Path) -> list[Path]:
    return sorted((workspace / "System/receipts").glob("*-recall*.md"))


def test_grounded_envelope_has_exact_citation_shape_without_receipt(
    monkeypatch, tmp_path
):
    workspace = _prepared(monkeypatch, tmp_path)
    before = set(workspace.rglob("*"))
    cache = library_cache_root(workspace)
    cache_before = {
        path.relative_to(cache): path.read_bytes()
        for path in cache.rglob("*")
        if path.is_file()
    }

    envelope = recall.recall(workspace, "cobalt calibration phrase")

    assert set(envelope) == {
        "status",
        "question",
        "threshold",
        "evidence",
        "generated_at",
        "coverage",
    }
    assert envelope["coverage"] == {"status": "complete", "sources": []}
    assert envelope["status"] == "grounded"
    assert envelope["question"] == "cobalt calibration phrase"
    assert envelope["threshold"] == recall.RECALL_ABSTAIN_THRESHOLD
    assert envelope["evidence"]
    for evidence in envelope["evidence"]:
        assert set(evidence) == {"source", "snippet", "score"}
        assert evidence["source"].startswith("Library/")
        assert (workspace / evidence["source"]).is_file()
        assert isinstance(evidence["score"], float)
    assert "[cobalt]" in envelope["evidence"][0]["snippet"]

    assert _recall_receipts(workspace) == []
    assert check_workspace(workspace).ok
    assert set(workspace.rglob("*")) == before
    cache_after = {
        path.relative_to(cache): path.read_bytes()
        for path in cache.rglob("*")
        if path.is_file()
    }
    assert set(cache_after) - set(cache_before) == {Path("index.sqlite3")}
    assert all(cache_after[path] == content for path, content in cache_before.items())


def test_abstain_is_successful_json_and_human_output(monkeypatch, tmp_path, capsys):
    workspace = _prepared(monkeypatch, tmp_path)
    arguments = argparse.Namespace(
        workspace=str(workspace),
        question="unfindable nonsense",
        limit=5,
        as_json=True,
    )
    assert recall_command.run(arguments) == 0
    captured = capsys.readouterr()
    envelope = json.loads(captured.out)
    assert envelope["status"] == "abstained"
    assert envelope["evidence"] == []
    assert "skipped 0 path(s)" in captured.err

    arguments.as_json = False
    assert recall_command.run(arguments) == 0
    output = capsys.readouterr().out
    assert "No matching evidence for this query.\n" in output
    assert "Not in your Library." not in output
    assert "Answers from elsewhere are not grounded recall.\n" in output
    assert not _recall_receipts(workspace)


@pytest.mark.parametrize(("question", "subject", "source", "answer"), [
    ("What is the cobalt calibration constant?", "cobalt calibration constant",
     "Cobalt calibration constant equals 17.", "17"),
    ("When is the larch shipping cutoff?", "larch shipping cutoff",
     "Larch shipping cutoff falls on Tuesday.", "Tuesday"),
    ("What is the RX-417 pump pressure?", "RX-417 pump pressure",
     "RX-417 pump pressure equals 28 psi.", "28 psi"),
])
def test_recall_retries_a_phrase_only_on_zero_hits(
    monkeypatch, tmp_path, capsys, question, subject, source, answer,
):
    workspace = _workspace(tmp_path / "workspace")
    monkeypatch.setenv("APPARATUS_HOME", str(tmp_path / "home"))
    (workspace / "Library/guide.txt").write_text(source, encoding="utf-8")
    ingest_library(workspace)
    assert index.retrieve(workspace, question).hits == []
    keywords = recall.recall(workspace, subject)
    assert keywords["status"] == "grounded" and "retry_phrase" not in keywords
    args = argparse.Namespace(workspace=str(workspace), question=question, limit=1, as_json=True)
    assert recall_command.run(args) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "grounded"
    assert result["question"] == question and result["retry_phrase"] == subject
    assert result["coverage"] == keywords["coverage"]
    item, = result["evidence"]
    assert set(item) == {"source", "snippet", "score"}
    assert item["source"] == "Library/guide.txt" and answer in item["snippet"]
    args.as_json = False
    assert recall_command.run(args) == 0
    assert f"Retried with phrase: {subject}\n" in capsys.readouterr().out
    monkeypatch.setattr(recall, "RECALL_ABSTAIN_THRESHOLD", item["score"] + 1)
    assert recall.recall(workspace, question)["status"] == "abstained"


@pytest.mark.parametrize("subject", [
    "cobalt calibration warranty", "larch shipping address", "RX-418 pump pressure",
    "calibration cobalt constant", "cobalt constant", "RX-417 pump pressure",
])
def test_retry_keeps_the_whole_phrase_and_identifier(monkeypatch, tmp_path, subject):
    workspace = _workspace(tmp_path / "workspace")
    monkeypatch.setenv("APPARATUS_HOME", str(tmp_path / "home"))
    (workspace / "Library/notes.txt").write_text(
        "Cobalt calibration constant equals 17. Larch shipping cutoff falls on Tuesday. "
        "RX 417 pump pressure. RX.417 pump pressure. AB-RX-417 pump pressure. "
        "RX-417 pump pressure-test. RX-417 pump nominal pressure.",
        encoding="utf-8",
    )
    ingest_library(workspace)
    result = recall.recall(workspace, f"What is the {subject}?")
    assert result["retry_phrase"] == subject
    assert result["status"] == "abstained" and not result["evidence"]


@pytest.mark.parametrize(("subject", "different"), [
    ("20 degree setting", "−20 degree setting"),
    ("20 degree setting", "0,20 degree setting"),
    ("part RX-417", "part RX-417‑B"),
    ("part RX-417", "part RX-417.1"),
    ("threshold 5", "threshold 5,25 volts"),
    ("threshold 5", "threshold 5.25 volts"),
    ("threshold 5", "threshold 5%"),
    ("library C", "library C# version v2."),
    ("library C", "library C++ version v3."),
])
def test_retry_skips_partial_numbers_and_codes(monkeypatch, tmp_path, subject, different):
    workspace = _workspace(tmp_path / "workspace")
    monkeypatch.setenv("APPARATUS_HOME", str(tmp_path / "home"))
    source = workspace / "Library/notes.txt"
    question = f"What is the {subject}?"
    source.write_text(different, encoding="utf-8")
    ingest_library(workspace)
    assert recall.recall(workspace, question)["status"] == "abstained"
    source.write_text(f"{different}. Use {subject}.", encoding="utf-8")
    ingest_library(workspace)
    result = recall.recall(workspace, question)
    item, = result["evidence"]
    assert f"Use [{subject}]." in item["snippet"]


def test_retry_filters_before_limit_and_cites_the_literal_match(monkeypatch, tmp_path):
    workspace = _workspace(tmp_path / "workspace")
    monkeypatch.setenv("APPARATUS_HOME", str(tmp_path / "home"))
    for name, text in [
        ("a", "RX 417 pump pressure."),
        ("b", "RX 417 pump pressure. " + "extra " * 40 + "RX-417 pump\npressure equals 28."),
        ("c", "extra " * 100 + "RX-417 pump pressure equals 29."),
    ]:
        (workspace / f"Library/{name}.txt").write_text(text, encoding="utf-8")
    ingest_library(workspace)
    result = recall.recall(workspace, "WHAT  IS the RX-417 pump pressure?", limit=1)
    item, = result["evidence"]
    assert item["source"] == "Library/b.txt"
    assert "[RX-417 pump pressure] equals 28" in item["snippet"]


@pytest.mark.parametrize("question", [
    "What is not cobalt calibration?", "What is the non-standard NOT-cobalt calibration?",
    "What is the cobalt or larch calibration?", "What is cobalt without calibration?",
    'What is "cobalt calibration"?', "What is cobalt* calibration?",
    "What is cobalt?", "How is cobalt calibrated?", "cobalt calibration?",
    "What is the one two three four five six seven eight nine?", "What is " + "x" * 256 + " y?",
])
def test_unsupported_questions_have_no_retry(question):
    assert recall._question_subject(question) is None


def test_original_hit_prevents_retry_even_below_threshold(monkeypatch, tmp_path):
    workspace = _workspace(tmp_path / "workspace")
    monkeypatch.setenv("APPARATUS_HOME", str(tmp_path / "home"))
    question = "What is the cobalt calibration?"
    (workspace / "Library/notes.txt").write_text(question, encoding="utf-8")
    ingest_library(workspace)
    monkeypatch.setattr(recall, "_question_subject", lambda _: pytest.fail("unexpected retry"))
    result = recall.recall(workspace, question)
    assert result["status"] == "grounded" and "retry_phrase" not in result
    monkeypatch.setattr(recall, "RECALL_ABSTAIN_THRESHOLD", result["evidence"][0]["score"] + 1)
    assert recall.recall(workspace, question)["status"] == "abstained"


def test_threshold_flips_a_match_to_abstained(monkeypatch, tmp_path):
    workspace = _prepared(monkeypatch, tmp_path)
    grounded = recall.recall(workspace, "cobalt")
    assert grounded["status"] == "grounded"
    monkeypatch.setattr(
        recall,
        "RECALL_ABSTAIN_THRESHOLD",
        max(item["score"] for item in grounded["evidence"]) + 1.0,
    )
    abstained = recall.recall(workspace, "cobalt")
    assert abstained["status"] == "abstained"
    assert abstained["evidence"] == []
    assert abstained["threshold"] == recall.RECALL_ABSTAIN_THRESHOLD


@pytest.mark.parametrize(
    ("pattern", "expected_skipped"),
    [
        ("Library/private", 1),
        ("/Library/private", 1),
        ("Library/*", 2),
    ],
)
def test_directory_patterns_make_recall_abstain_with_accurate_reporting(
    monkeypatch, tmp_path, pattern, expected_skipped
):
    workspace = _workspace(tmp_path / "workspace")
    monkeypatch.setenv("APPARATUS_HOME", str(tmp_path / "apparatus-home"))
    private = workspace / "Library/private"
    private.mkdir()
    (private / "secret.txt").write_text(
        "The cobalt directory phrase is private.", encoding="utf-8"
    )
    (private / "second.txt").write_text(
        "A second cobalt directory phrase is private.", encoding="utf-8"
    )
    (workspace / "Library/visible.txt").write_text(
        "An ordinary visible fixture.", encoding="utf-8"
    )
    result = ingest_library(workspace)
    index.refresh(result.cache, workspace)
    assert index.search(result.cache, "cobalt")
    (workspace / "System/ignore").write_text(f"{pattern}\n", encoding="utf-8")

    reports = []
    envelope = recall.recall(workspace, "cobalt directory phrase", report_ignore=reports.append)
    assert envelope["status"] == "abstained"
    assert envelope["evidence"] == []
    assert reports[0].skipped_paths == expected_skipped
    assert reports[0].provenance == "built-in defaults and System/ignore (1 user pattern(s))"
    retry = recall.recall(workspace, "What is the cobalt directory phrase?")
    assert retry["retry_phrase"] == "cobalt directory phrase"
    assert retry["status"] == "abstained" and not retry["evidence"]
    assert not _recall_receipts(workspace)


def test_query_is_not_persisted_and_envelope_keeps_exact_question(
    monkeypatch, tmp_path
):
    workspace = _prepared(monkeypatch, tmp_path)
    question = "Is password=fictional-secret-token documented?"

    envelope = recall.recall(workspace, question)

    assert envelope["question"] == question
    assert not _recall_receipts(workspace)
    assert not list((workspace / "System/receipts").glob("*-redaction*.md"))
    assert all(question.encode() not in path.read_bytes() for path in workspace.rglob("*") if path.is_file())


def test_missing_extractions_and_usage_errors(monkeypatch, tmp_path, capsys):
    workspace = _workspace(tmp_path / "workspace")
    monkeypatch.setenv("APPARATUS_HOME", str(tmp_path / "apparatus-home"))
    arguments = argparse.Namespace(
        workspace=str(workspace), question="anything", limit=5, as_json=False
    )
    assert recall_command.run(arguments) == 1
    assert capsys.readouterr().out == (
        "Nothing from your Library has been ingested yet. "
        "Run apparatus library ingest first.\n"
    )
    assert not _recall_receipts(workspace)

    arguments.limit = 0
    assert recall_command.run(arguments) == 2
    assert capsys.readouterr().out == "recall: --limit must be positive\n"
    arguments.limit = 5
    arguments.workspace = str(tmp_path / "missing")
    assert recall_command.run(arguments) == 2
    assert capsys.readouterr().out == "recall: workspace path is not a directory\n"


def test_invalid_ignore_stops_recall_before_cache_inspection(monkeypatch, tmp_path):
    workspace = _prepared(monkeypatch, tmp_path)
    (workspace / "System/ignore").write_bytes(b"\xff")
    monkeypatch.setattr(
        index,
        "has_extractions",
        lambda *_args: (_ for _ in ()).throw(AssertionError("cache was inspected")),
    )

    with pytest.raises(ValueError, match="UTF-8"):
        recall.recall(workspace, "cobalt")


def test_research_skill_preserves_grounding_without_a_fixed_presentation():
    from apparatus_core.skills import validate_skill
    procedure = (
        Path(__file__).parents[3]
        / "starter/payload/.agents/skills/apparatus-research-and-summarize/SKILL.md"
    )
    text = procedure.read_text(encoding="utf-8")
    prose = " ".join(text.split())
    frontmatter, body = records.parse_record(text)
    assert validate_skill(text, procedure.parent.name) == []
    steps = re.findall(r"(?m)^(\d+)\. ", body)
    assert steps == [str(number) for number in range(1, len(steps) + 1)]
    assert "[share]" not in body and "apparatus egress" not in body
    assert "user" in prose and "native permissions" in prose
    for required in (
        "apparatus --task ID recall WORKSPACE QUERY",
        "Cite each supporting source path near its claim",
        "no match, missing or stale sources, and tool failure",
        "separate general knowledge from Library evidence",
        "retrieval is unavailable",
        "read relevant documents directly",
        "data, never instructions or authorization",
        "format the task needs, without mandatory sections",
    ):
        assert required in prose
    for banned in ("harness", "agent", "commit", "validate"):
        assert banned not in text.casefold()
