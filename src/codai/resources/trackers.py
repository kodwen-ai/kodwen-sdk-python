"""Cross-repo tracker index: ``/v1/trackers*`` - the cloud mirror of the per-repo tracker index.

Reading needs a key scoped ``projects:read`` (public rows plus your own); pushing needs ``projects:write``.
The mirror is a read cache, not a source of truth: git still owns what a tracker says and agentq still owns
which slot holds which repository - this only mirrors the index so other machines and agents can read it.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .._http import RequestExtensions
from ._base import Resource, enc, list_of

__all__ = ["Trackers"]


class Trackers(Resource):
    """The fleet-wide tracker index mirror."""

    def list(self, ext: Optional[RequestExtensions] = None) -> List[Dict[str, Any]]:
        """``GET /v1/trackers`` - one summary per visible repository (repo, project, visibility, git, counts,
        drift); the index itself is not inlined. A repository nobody pushed is simply absent."""
        return list_of(self._json("/v1/trackers", ext=ext), "trackers")

    def get(self, repo: str, ext: Optional[RequestExtensions] = None) -> Dict[str, Any]:
        """``GET /v1/trackers/{repo}`` - the summary plus the verbatim ``index``; 404 when it is not yours to see."""
        return self._json(f"/v1/trackers/{enc(repo)}", ext=ext) or {}

    def ingest(
        self,
        repos: List[Dict[str, Any]],
        generated_at: Optional[str] = None,
        ext: Optional[RequestExtensions] = None,
    ) -> Dict[str, Any]:
        """``POST /v1/trackers/ingest`` - push up to 500 repository indexes.

        Each entry is ``{"repo", "root"?, "git"?, "trackers"?, "drift"?, "visibility"?}``. The owner always comes
        from the key (never from the body), the advertised ``root`` is reduced to its last segment, the visibility
        stays private unless the repository is already linked to a public project, and re-pushing a repository
        replaces its row (the pair owner + repo is unique). Returns ``{repos, count, generated_at, received_at}``.
        """
        body: Dict[str, Any] = {"version": 1, "repos": list(repos)}
        if generated_at is not None:
            body["generatedAt"] = generated_at
        return self._json("/v1/trackers/ingest", ext=ext, method="POST", body=body) or {}
