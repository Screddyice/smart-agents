"""/recent lists the newest lessons by date, for callers that want recency rather than relevance."""
from __future__ import annotations

import os
from datetime import datetime, timezone

# Never dialed here (_conn is replaced); the module only needs some value to import.
os.environ.setdefault("RDS_URL", "postgresql://localhost/test")
os.environ.setdefault("RERANK_ENABLED", "0")

from corpus_api.main import recent  # noqa: E402
from smart_agents.mcp import format_recent, validate_recent  # noqa: E402


class FakeConn:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        return self

    def fetchall(self):
        return self.rows

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


def test_recent_returns_dated_lessons_and_asks_the_database_for_newest_first(monkeypatch):
    conn = FakeConn([
        {"id": 9, "category": "mistake", "lesson": " Check the branch first. ",
         "occurred_at": datetime(2026, 11, 27, 8, tzinfo=timezone.utc)},
        {"id": 4, "category": "new_info", "lesson": "Undated lesson", "occurred_at": None},
    ])
    monkeypatch.setattr("corpus_api.main._conn", lambda: conn)

    result = recent(limit=2)

    assert result == {"ok": True, "lessons": [
        {"id": 9, "category": "mistake", "lesson": "Check the branch first.", "occurred_at": "2026-11-27"},
        {"id": 4, "category": "new_info", "lesson": "Undated lesson", "occurred_at": None},
    ]}
    sql, params = conn.calls[0]
    # Newest first, superseded rows left out, and the caller's limit passed through.
    assert "order by occurred_at desc nulls last" in " ".join(sql.split())
    assert "superseded_by is null" in sql
    assert params == (2,)


def test_recent_clamps_the_limit(monkeypatch):
    conn = FakeConn([])
    monkeypatch.setattr("corpus_api.main._conn", lambda: conn)
    recent(limit=10_000)
    recent(limit=0)
    assert [params for _sql, params in conn.calls] == [(50,), (1,)]


def test_recent_reports_a_database_failure_instead_of_raising(monkeypatch):
    def boom():
        raise RuntimeError("database down")

    monkeypatch.setattr("corpus_api.main._conn", boom)
    assert recent(limit=5) == {"ok": False, "lessons": [], "error": "Corpus dependency unavailable"}


def test_format_recent_puts_the_date_on_every_lesson():
    text = format_recent({"ok": True, "lessons": [
        {"id": 9, "category": "mistake", "lesson": "Check the branch first.", "occurred_at": "2026-11-27"},
        {"id": 4, "category": "new_info", "lesson": "Undated lesson", "occurred_at": None},
    ]})
    assert text == (
        "#9 [mistake 2026-11-27]\nCheck the branch first.\n\n"
        "#4 [new_info undated]\nUndated lesson"
    )
    assert format_recent({"ok": True, "lessons": []}) == "No lessons in the corpus yet."


def test_validate_recent_rejects_limits_outside_the_range():
    assert validate_recent({}) == 10
    assert validate_recent({"limit": 50}) == 50
    for bad in (0, 51, "5", True):
        try:
            validate_recent({"limit": bad})
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad!r}")
