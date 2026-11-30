"""Background runs (dispatch + list) against the http.server stub."""

from __future__ import annotations

_SESSION = "3f1c2b4a-5d6e-4f70-8a9b-0c1d2e3f4a5b"


def test_dispatch_posts_the_prompt(client, stub):
    stub.reply(202, {"run_id": "task-1"})
    r = client.background_runs.dispatch(_SESSION, {"prompt": "summarise the log"})
    assert r == {"run_id": "task-1"}
    assert [(q.method, q.path) for q in stub.requests] == [
        ("POST", f"/v1/sessions/{_SESSION}/background")
    ]
    assert stub.last.json == {"prompt": "summarise the log"}


def test_list_passes_the_session_query(client, stub):
    stub.reply(200, {"data": [{"id": "task-1"}]})
    r = client.background_runs.list(_SESSION)
    assert r["data"][0]["id"] == "task-1"
    assert [(q.method, q.path) for q in stub.requests] == [("GET", "/v1/background-runs")]
    assert stub.last.query == f"session={_SESSION}"
