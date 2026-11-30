"""Background runs — a fire-and-forget agent run dispatched from a session.

    ``dispatch`` — ``POST /v1/sessions/{id}/background`` — queue a run from the origin session (HTTP 202)
    ``list``     — ``GET /v1/background-runs?session=`` — the runs dispatched from a session (HTTP 200)

A background run IS an environment task that also remembers the session/turn it came from
(``origin_session_id``), so there is no separate spend path: the dispatch is admitted through the same
environment-task budget (``402`` when the wallet cannot cover it) and the finish path appends the result back
into the origin session. ``dispatch`` needs developer+ on the session's environment; ``list`` needs the caller
to own the session.

Each method returns the raw gateway payload: ``dispatch`` → ``{run_id}`` (202),
``list`` → ``{data: [...]}`` (200)."""

from __future__ import annotations

from typing import Any, Dict, Optional
from urllib.parse import quote

from .._http import RequestExtensions
from ._base import Resource

__all__ = ["BackgroundRuns"]


class BackgroundRuns(Resource):
    """Dispatch a background run from a session and read back the runs it dispatched."""

    def dispatch(
        self, session_id: str, body: Dict[str, Any], ext: Optional[RequestExtensions] = None
    ) -> Dict[str, Any]:
        """``POST /v1/sessions/{id}/background`` (``dispatchBackgroundRun``) — queue a run from the ORIGIN
        session (HTTP 202, ``{run_id}``).

        ``session_id`` is a server UUID or a ``session_key``; ``body`` is ``{prompt, target?, notify?}`` with
        ``prompt`` required, ``target`` defaulting to ``cloud`` and ``notify`` to ``done``. The run needs the
        session to be bound to an environment and the caller to be developer+ on it; a wallet that cannot
        cover the run is ``402``. The origin session is told a ``system`` message naming the run id."""
        return self._json(
            f"/v1/sessions/{quote(session_id, safe='')}/background", ext=ext, method="POST", body=body
        ) or {}

    def list(self, session: str, ext: Optional[RequestExtensions] = None) -> Dict[str, Any]:
        """``GET /v1/background-runs`` (``listBackgroundRuns``) — the runs dispatched from ``session`` (a server
        UUID or ``session_key``), most recent first (up to 100), as ``{data: [...]}`` (HTTP 200). The caller
        must own the session."""
        return self._json("/v1/background-runs", ext=ext, query={"session": session}) or {}
