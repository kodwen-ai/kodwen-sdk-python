"""Cross-repo tracker index mirror (``/v1/trackers*``) against the http.server stub."""

from __future__ import annotations

_SUMMARY = {
    "repo": "codai",
    "project": "codwen",
    "visibility": "public",
    "root": "codai",
    "git": {"head": "3449e2e215ee", "branch": "main"},
    "generated_at": "2026-11-28T02:00:00Z",
    "received_at": "2026-11-28T02:00:03Z",
    "trackers": 3,
    "items": 135,
    "by_status": {"done": 120, "open": 15},
    "drift": 0,
}


def test_list_returns_the_summaries(client, stub):
    stub.reply(200, {"trackers": [_SUMMARY]})
    r = client.trackers.list()
    assert [s["repo"] for s in r] == ["codai"] and r[0]["items"] == 135
    assert [(q.method, q.path) for q in stub.requests] == [("GET", "/v1/trackers")]


def test_list_is_honest_when_nothing_was_pushed(client, stub):
    stub.reply(200, {"trackers": []})
    assert client.trackers.list() == []


def test_get_encodes_the_repo_and_keeps_the_index(client, stub):
    stub.reply(200, {**_SUMMARY, "index": {"trackers": [{"id": "T1"}]}})
    r = client.trackers.get("gh/codai")
    assert r["repo"] == "codai" and r["index"]["trackers"][0]["id"] == "T1"
    assert [(q.method, q.path) for q in stub.requests] == [("GET", "/v1/trackers/gh%2Fcodai")]


def test_get_raises_on_a_row_that_is_not_visible(client, stub):
    from codai import CodaiError

    stub.reply(404, {"error": {"message": "Tracker not found."}})
    try:
        client.trackers.get("private-repo")
    except CodaiError as exc:  # noqa: PT011 - the point is that it is raised, not which status
        assert "not found" in str(exc).lower()
    else:  # pragma: no cover - only reached when the 404 is swallowed
        raise AssertionError("a 404 must raise")


def test_ingest_posts_version_1_and_the_repos(client, stub):
    stub.reply(
        200,
        {
            "repos": ["codai"],
            "count": 1,
            "generated_at": "2026-11-28T02:00:00Z",
            "received_at": "2026-11-28T02:00:03Z",
        },
    )
    r = client.trackers.ingest([{"repo": "codai", "root": "E:/gh/codai", "trackers": [{"id": "T1"}]}])
    assert r["count"] == 1 and r["repos"] == ["codai"]
    assert [(q.method, q.path) for q in stub.requests] == [("POST", "/v1/trackers/ingest")]
    assert stub.last.json == {
        "version": 1,
        "repos": [{"repo": "codai", "root": "E:/gh/codai", "trackers": [{"id": "T1"}]}],
    }


def test_ingest_sends_generated_at_only_when_given(client, stub):
    stub.reply(200, {"repos": ["codai"], "count": 1})
    client.trackers.ingest([{"repo": "codai"}], generated_at="2026-11-28T02:00:00Z")
    assert stub.last.json["generatedAt"] == "2026-11-28T02:00:00Z"
    stub.reply(200, {"repos": ["codai"], "count": 1})
    client.trackers.ingest([{"repo": "codai"}])
    assert "generatedAt" not in stub.last.json


def test_the_client_exposes_the_resource():
    from codai import Codai

    assert Codai(api_key="x").trackers is not None
