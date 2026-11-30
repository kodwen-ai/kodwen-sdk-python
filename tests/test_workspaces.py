"""Durable workspaces against the http.server stub."""

from __future__ import annotations

_WS_ID = "3f1c2b4a-5d6e-4f70-8a9b-0c1d2e3f4a5b"
_WS = {
    "id": _WS_ID,
    "owner_kind": "user",
    "owner_id": "u-1",
    "name": "codwen",
    "client_key": "dev-1:codwen",
    "kind": "folder",
    "location": "local",
    "roots": ["E:/gh/codai"],
    "sync_enabled": False,
}


def test_list_gets_the_workspaces(client, stub):
    stub.reply(200, {"workspaces": [_WS]})
    r = client.workspaces.list()
    assert r["workspaces"][0]["client_key"] == "dev-1:codwen"
    assert [(q.method, q.path) for q in stub.requests] == [("GET", "/v1/workspaces")]


def test_upsert_posts_the_body(client, stub):
    stub.reply(201, _WS)
    body = {"client_key": "dev-1:codwen", "name": "codwen"}
    r = client.workspaces.upsert(body)
    assert r["id"] == _WS_ID
    assert [(q.method, q.path) for q in stub.requests] == [("POST", "/v1/workspaces")]
    assert stub.last.json == body


def test_update_patches_one_field(client, stub):
    stub.reply(200, _WS)
    r = client.workspaces.update(_WS_ID, {"name": "renamed"})
    assert r["name"] == "codwen"  # the stub answers the stored row
    assert [(q.method, q.path) for q in stub.requests] == [("PATCH", f"/v1/workspaces/{_WS_ID}")]
    assert stub.last.json == {"name": "renamed"}


def test_remove_deletes_and_reports(client, stub):
    stub.reply(200, {"deleted": True, "id": _WS_ID})
    r = client.workspaces.remove(_WS_ID)
    assert r == {"deleted": True, "id": _WS_ID}
    assert [(q.method, q.path) for q in stub.requests] == [("DELETE", f"/v1/workspaces/{_WS_ID}")]
