"""Durable workspaces — the folders a device works in (``/v1/workspaces``).

    ``list``   — ``GET /v1/workspaces`` — the caller's workspaces, newest first (HTTP 200)
    ``upsert`` — ``POST /v1/workspaces`` — create, or converge on one row per ``client_key`` (HTTP 200/201)
    ``update`` — ``PATCH /v1/workspaces/{id}`` — rename / re-root / toggle sync (HTTP 200)
    ``remove`` — ``DELETE /v1/workspaces/{id}`` — delete and answer ``{deleted: true, id}`` (HTTP 200)

A workspace is owned by the caller (``owner_kind='user'``): an id the caller does not own answers ``404``,
never ``403``. ``upsert`` is keyed on ``client_key``, so the same folder created twice — or from a second
device — converges on ONE row instead of forking a duplicate.

Each method returns the raw gateway payload:
``list`` → ``{workspaces: [...]}`` (200), ``upsert``/``update`` → the stored workspace (201/200),
``remove`` → ``{deleted: true, id}`` (200)."""

from __future__ import annotations

from typing import Any, Dict, Optional
from urllib.parse import quote

from .._http import RequestExtensions
from ._base import Resource

__all__ = ["Workspaces"]


class Workspaces(Resource):
    """List, upsert, patch and delete the caller's workspaces."""

    def list(self, ext: Optional[RequestExtensions] = None) -> Dict[str, Any]:
        """``GET /v1/workspaces`` (``listWorkspaces``) — the caller's workspaces, most recently updated first
        (up to 200), as ``{workspaces: [...]}`` (HTTP 200)."""
        return self._json("/v1/workspaces", ext=ext, query=None) or {}

    def upsert(self, body: Dict[str, Any], ext: Optional[RequestExtensions] = None) -> Dict[str, Any]:
        """``POST /v1/workspaces`` (``upsertWorkspace``) — create, or converge on one row per ``client_key``.

        ``body`` is ``{client_key, name, kind?, location?, roots?, default_branch?, color?, sync_enabled?}``;
        ``client_key`` and ``name`` are required, ``kind`` defaults to ``folder``, ``location`` to ``local``
        and ``roots`` to ``[]``. A device that creates the same workspace twice, or from a second device,
        converges on one row: the response is the stored workspace with HTTP 200 (updated) or 201 (created)."""
        return self._json("/v1/workspaces", ext=ext, method="POST", body=body) or {}

    def update(
        self, workspace_id: str, body: Dict[str, Any], ext: Optional[RequestExtensions] = None
    ) -> Dict[str, Any]:
        """``PATCH /v1/workspaces/{id}`` (``updateWorkspace``) — rename, replace ``roots`` and/or toggle
        ``sync_enabled`` (HTTP 200).

        ``body`` is ``{name?, roots?, sync_enabled?}`` and at least one of the three must be present. An id
        the caller does not own is ``404``."""
        return self._json(
            f"/v1/workspaces/{quote(workspace_id, safe='')}", ext=ext, method="PATCH", body=body
        ) or {}

    def remove(self, workspace_id: str, ext: Optional[RequestExtensions] = None) -> Dict[str, Any]:
        """``DELETE /v1/workspaces/{id}`` (``deleteWorkspace``) — delete the workspace and answer
        ``{deleted: true, id}`` (HTTP 200). An id the caller does not own is ``404``."""
        return self._json(
            f"/v1/workspaces/{quote(workspace_id, safe='')}", ext=ext, method="DELETE"
        ) or {}
