"""Codwen — official Python SDK for the Codwen AI gateway.

Zero-dependency (stdlib urllib) client mirroring the TypeScript ``kodwen-sdk``:

    from codai import Codai

    client = Codai(api_key="codai_...", session_id="my-session")

    # resource groups — one method per gateway operation
    result = client.chat.completions.create({"messages": [{"role": "user", "content": "hello"}]})
    print(result.content, result.routed_to)

    for delta in client.chat.completions.stream({"messages": [{"role": "user", "content": "hi"}]}):
        print(delta, end="")

    run = client.agents.runs.create({"task": "summarize the repo structure"})
    for ev in client.agents.runs.stream(run["id"]):
        print(ev["event"], ev["data"])

    # 0.1.x convenience methods keep working
    result = client.chat([{"role": "user", "content": "hello"}])
    client.feedback(result.request_id, 1)

Every method takes an optional ``ext={...}`` bag of ``X-Codai-*`` extension
headers (``effort``, ``thinking``, ``cache``, ``device``, ``compact``, ...).
Memory tools and skills are GATEWAY-NATIVE: pass a stable ``session_id`` and
the model uses them server-side.
"""

from __future__ import annotations

from typing import Any, Dict, Generator, List, Optional

from ._http import CodaiError, HttpClient, RequestExtensions, SseFrame, extension_headers, frame_json, read_sse
from ._operations import OPERATION_METHODS, RESOLVE_OPERATION_METHODS, STREAMING_OPERATIONS
from .resources import (
    RESOLVE_ATTESTATION_PAYLOAD_TYPE,
    RESOLVE_TERMINAL_STATUSES,
    Account,
    Anon,
    solve_pow,
    AgentRunResult,
    Agents,
    Assets,
    Audio,
    Billing,
    Cards,
    VisualQa,
    CardsRendered,
    CardsStaticMap,
    Chat,
    ChatResult,
    ChatStream,
    Creatives,
    BrandKits,
    EditStyles,
    Publishing,
    Templates,
    Productions,
    Studio,
    MediaOps,
    Lyrics,
    MEDIA_JOB_TERMINAL_STATUSES,
    is_media_op_job,
    is_paged_build,
    Exports,
    Batches,
    Shares,
    share_token_from,
    VoiceRevocations,
    Voices,
    Vault,
    vault_approve_message_v4,
    vault_resolve_digest,
    vault_resolve_message,
    vault_unlock_message,
    AbuseReports,
    Provenance,
    Coordination,
    AgentTeams,
    Devices,
    Documents,
    Embeddings,
    Environments,
    AgentTasks,
    EphemeralToken,
    Feedback,
    Health,
    Hosts,
    Images,
    ImagesResult,
    Keys,
    Memory,
    SandboxFile,
    Sandboxes,
    Messages,
    Models,
    Music,
    MusicResult,
    Notifications,
    Orgs,
    PhoneModels,
    PlatformProjects,
    Trackers,
    Projects,
    Prompts,
    PromptTemplates,
    Schedules,
    Heartbeats,
    Lists,
    ListItemImage,
    Receipts,
    Referrals,
    RenderResult,
    Renders,
    Resolve,
    ResolveError,
    ResolveInsufficientFundsError,
    Responses,
    Sessions,
    Settings,
    OsGate,
    Sfx,
    SfxSearchResult,
    Stock,
    SystemOne,
    Tasks,
    Themes,
    Tokens,
    Tools,
    Transcripts,
    Triggers,
    Usage,
    Verify,
    VideoResult,
    Videos,
    attestation_statement,
    verify_attestation_with_keys,
    verify_resolve_webhook,
    settings_conflict_current,
    Research,
    RESEARCH_TERMINAL_STATUSES,
)
from .resources.feed import FEED_GUIDELINES_VERSION, Feed, FeedImage
from .resources.lanes import Lanes
from .resources.background_runs import BackgroundRuns
from .resources.workspaces import Workspaces

__all__ = [
    "Codai",
    "CodaiError",
    "solve_pow",
    "ChatResult",
    "ChatStream",
    "AgentRunResult",
    "CardsRendered",
    "CardsStaticMap",
    "Lists",
    "ListItemImage",
    "Feed",
    "FeedImage",
    "FEED_GUIDELINES_VERSION",
    "Memory",
    "SandboxFile",
    "Sandboxes",
    "EphemeralToken",
    "HttpClient",
    "ImagesResult",
    "MusicResult",
    "RenderResult",
    "SfxSearchResult",
    "VideoResult",
    "RequestExtensions",
    "SseFrame",
    "OPERATION_METHODS",
    "RESOLVE_OPERATION_METHODS",
    "RESOLVE_ATTESTATION_PAYLOAD_TYPE",
    "RESOLVE_TERMINAL_STATUSES",
    "Research",
    "RESEARCH_TERMINAL_STATUSES",
    "Vault",
    "ResolveError",
    "ResolveInsufficientFundsError",
    "STREAMING_OPERATIONS",
    "extension_headers",
    "frame_json",
    "read_sse",
    "attestation_statement",
    "verify_attestation_with_keys",
    "verify_resolve_webhook",
    "settings_conflict_current",
    "Themes",
    "Coordination",
    "Lanes",
    "AgentTeams",
    "share_token_from",
    "vault_approve_message_v4",
    "vault_resolve_digest",
    "vault_resolve_message",
    "vault_unlock_message",
]
__version__ = "0.123.0"
class _CallableGroup:
    """A resource group that is also callable — keeps ``client.chat(...)``,
    ``client.embeddings(...)``, ``client.models()`` and ``client.feedback(...)``
    from 0.1.x working while exposing the new sub-methods as attributes."""

    def __init__(self, target: Any, fn: Any) -> None:
        self._target = target
        self._fn = fn

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        return self._fn(*args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._target, name)


class Codai:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://ai.codai.ro",
        session_id: Optional[str] = None,
        timeout: float = 120.0,
        max_retries: int = 2,
        device: Optional[str] = None,
        device_name: Optional[str] = None,
        device_platform: Optional[str] = None,
        client: Optional[str] = None,
        defaults: Optional[RequestExtensions] = None,
        opener: Any = None,
        resolve_base_url: str = "https://resolve.codai.ro",
    ) -> None:
        if not api_key:
            raise ValueError("Codai: api_key is required")
        merged: Dict[str, Any] = dict(defaults or {})
        for key, value in (
            ("session_id", session_id),
            ("device", device),
            ("device_name", device_name),
            ("device_platform", device_platform),
            ("client", client),
        ):
            if value:
                merged[key] = value
        self.http = HttpClient(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            defaults=merged,
            opener=opener,
        )
        http = self.http

        self.messages = Messages(http)
        self.responses = Responses(http)
        self.images = Images(http)
        self.audio = Audio(http)
        # Codwen Studio (US-only, English prompts): Lyria 2 music + Veo 3.1 Fast video jobs.
        self.music = Music(http)
        self.videos = Videos(http)
        # Studio renders (codai-render): HyperFrames HTML composition -> MP4, up to 180 s at 1080p.
        self.renders = Renders(http)
        # Stored Studio assets (response_format="url" results + finished videos; 1 h signed URLs, kept 90 days).
        self.assets = Assets(http)
        # Studio CC0 sound effects (codai-sfx): search + free import as an asset (kind "sfx"). Import is `import_`.
        self.sfx = Sfx(http)
        # Studio stock b-roll (Pexels, Pixabay fallback): search + free import with licence + credit. Import is `import_`.
        self.stock = Stock(http)
        # Studio documents (codai-docs): deck/doc/sheet spec -> PPTX/DOCX/XLSX (free), previews, deck -> MP4.
        self.documents = Documents(http)
        # Studio creatives: editable creative documents (ops + version history); free except renders.
        self.creatives = Creatives(http)
        # Studio brand kits: palette + fonts + logo extracted from a web page (extract token-metered, rest free).
        self.brand_kits = BrandKits(http)
        # Studio edit styles (SX-44): built-ins, saved styles, moderated gallery; apply with productions.restyle_cut.
        self.edit_styles = EditStyles(http)
        self.publishing = Publishing(http)
        # Studio templates saved from your creatives (creatives.save_template); free.
        self.templates = Templates(http)
        # Studio productions: brief -> storyboard -> images + voice-over -> creative -> draft render -> review.
        self.productions = Productions(http)
        # Codwen Studio namespace: studio.music_room (a team of role agents makes a song with three approval gates).
        self.studio = Studio(http)
        # Studio media operations: background removal, upscale, inpaint, stems, denoise, MIDI, mastering, ACE-Step music.
        self.media_ops = MediaOps(http)
        # Studio lyrics: write (syllable + rhyme checked, token-metered) and align to an audio clip (LRC + setLyrics).
        self.lyrics = Lyrics(http)
        # Studio FCPXML exports queued with creatives.export_fcpxml; wait() polls until the zip is ready.
        self.exports = Exports(http)
        # Studio batches: one creative per CSV / sheet row (free; row translations and renders billed); wait() polls.
        self.batches = Batches(http)
        # Studio share links from the outside: read a shared creative, remix a view link, comment / decide via review links.
        self.shares = Shares(http)
        # Public takedown tickets for voices cloned in Codwen Studio (no key needed by the route).
        self.voice_revocations = VoiceRevocations(http)
        # Studio custom voices: the voice passport singing consent (beta; your own voice singing in Music Room songs).
        self.voices = Voices(http)
        # Zero-knowledge credentials vault: ciphertext only; the agent broker calls never return secret values.
        self.vault = Vault(http)
        # Public DSA notices about Codwen Studio share / review links (no key needed by the route).
        self.abuse_reports = AbuseReports(http)
        # Public AI-provenance checker: which Codwen marks a file carries (no key needed by the route).
        self.provenance = Provenance(http)
        self.system_one = SystemOne(http)
        self.tokens = Tokens(http)
        self.health = Health(http)
        self.agents = Agents(http)
        self.tools = Tools(http)
        # Async deep research (/v1/research): create / retrieve / wait / run -> cited report + sources.
        self.research = Research(http)
        # Visual QA (/v1/vqa/*, super_admin keys): findings UI-<n>, claim/resolve/comment, re-captures SCR-...
        self.visual_qa = VisualQa(http)
        # Typed card data (/v1/cards/*): weather / places / geocode / static_map / fx / route / track / efactura /
        # unfurl / product / render -> {block, provenance}; static_map and render return bytes.
        self.cards = Cards(http)
        self.tasks = Tasks(http)
        self.sessions = Sessions(http)
        self.devices = Devices(http)
        self.hosts = Hosts(http)
        self.orgs = Orgs(http)
        self.projects = Projects(http)
        # Project health registry (scope "projects:read"): platform_projects.list/get/status/incidents.
        self.platform_projects = PlatformProjects(http)
        # Cross-repo tracker index (the cloud mirror of the per-repo tracker index): list()/get()
        # need a key scoped "projects:read", ingest() needs "projects:write".
        self.trackers = Trackers(http)
        self.environments = Environments(http)
        # Your agent tasks across every environment: list() / cancel() (queued only) / retry().
        self.agent_tasks = AgentTasks(http)
        # Agent sandboxes (backend v2 by default): isolated gVisor workspaces — exec / files / artifacts / run.
        self.sandboxes = Sandboxes(http)
        # EXPERIMENTAL (HIDE, unaudited): verify signed agent outputs — provenance only.
        self.verify = Verify(http)
        self.account = Account(http)
        # Account-level settings shared by every device (per user): get() / update(partial, version=...).
        self.settings = Settings(http)
        # Public curated colour theme catalogue: list(etag=None) -> catalogue, or {"notModified": True} on 304.
        self.themes = Themes(http)
        # OS protection gate: policy() (org override policy) / record_event(...) (override audit).
        self.os_gate = OsGate(http)
        # READ-ONLY billing (plan, wallet, invoices, watch_balance); payments only via the returned links.
        self.billing = Billing(http)
        # Referral stats + invitees; redeem() / set_consent() go through PATCH /v1/account.
        self.referrals = Referrals(http)
        # Guest chat without an account: challenge -> proof -> anon_v1.* token; import_chat() after sign-up.
        self.anon = Anon(http)
        self.receipt = Receipts(http)
        self.phone_models = PhoneModels(http)
        self.triggers = Triggers(http)
        self.notifications = Notifications(http)
        self.prompts = Prompts(http)
        # Named reusable prompts (`/v1/prompt-templates/*`): list / create / get / update / delete + instantiate.
        self.prompt_templates = PromptTemplates(http)
        # Codwen Scheduler: cron / natural-language schedules on any host or in the cloud.
        self.schedules = Schedules(http)
        # Project-scoped coordination queue (agentq): enqueue() a ticket on a resource, claim() its head.
        self.coordination = Coordination(http)
        # Dedicated-lane SKU: publish() asks the codai1 pool whether a token-rate lane may be sold.
        self.lanes = Lanes(http)
        # Durable agent teams per project: planner + N workers, each with its own worktree.
        self.agent_teams = AgentTeams(http)
        # Background runs: a fire-and-forget agent run dispatched from a session, read back through it.
        self.background_runs = BackgroundRuns(http)
        # Durable workspaces: the folders a device works in, with their sync state.
        self.workspaces = Workspaces(http)
        # Heartbeat monitors: dead-man switches for crons Codwen does not run.
        self.heartbeats = Heartbeats(http)
        # Lists + share sheet: save links, text and media to Inbox / Wishlist / Notes or your own lists.
        self.lists = Lists(http)
        # Public feed: posts (project / seeking / idea), likes, reports and blocked authors.
        self.feed = Feed(http)
        self.transcripts = Transcripts(http)
        # Own usage breakdown + API keys (device attribution, tags).
        self.usage = Usage(http)
        self.keys = Keys(http)
        # Persistent memory (same store as the MCP memory tools): list / search / create / delete.
        self.memory = Memory(http)
        # Codwen Resolve lives on its own host; same key, no X-Codai-* defaults.
        self.resolve = Resolve(
            HttpClient(
                api_key=api_key,
                base_url=resolve_base_url,
                timeout=timeout,
                max_retries=max_retries,
                opener=opener,
            )
        )

        self.chat: Any = _CallableGroup(Chat(http), self._legacy_chat)
        self.embeddings: Any = _CallableGroup(Embeddings(http), self._legacy_embeddings)
        self.models: Any = _CallableGroup(Models(http), self._legacy_models)
        self.feedback: Any = _CallableGroup(Feedback(http), self._legacy_feedback)

    # ------------------------------------------------------------ 0.1.x API
    @property
    def api_key(self) -> str:
        return self.http.api_key

    @property
    def base_url(self) -> str:
        return self.http.base_url

    @property
    def session_id(self) -> Optional[str]:
        return self.http.defaults.get("session_id")

    @property
    def timeout(self) -> float:
        return self.http.timeout

    @property
    def max_retries(self) -> int:
        return self.http.max_retries

    def _legacy_chat(
        self,
        messages: List[Dict[str, Any]],
        model: str = "codai",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        agent_mode: bool = False,
        compact: Optional[str] = None,
        best_of: Optional[int] = None,
        session_id: Optional[str] = None,
        ext: Optional[RequestExtensions] = None,
    ) -> ChatResult:
        body = self._legacy_body(messages, model, temperature, max_tokens, tools)
        return self.chat.completions.create(
            body, ext=self._legacy_ext(agent_mode, compact, best_of, session_id, ext)
        )

    def chat_stream(
        self,
        messages: List[Dict[str, Any]],
        model: str = "codai",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        agent_mode: bool = False,
        session_id: Optional[str] = None,
        ext: Optional[RequestExtensions] = None,
    ) -> Generator[str, None, None]:
        """Streaming chat — generator of text deltas (0.1.x shape).
        ``chat.completions.stream()`` also exposes raw chunks and ``.final``."""
        body = self._legacy_body(messages, model, temperature, max_tokens, None)
        stream: ChatStream = self.chat.completions.stream(
            body, ext=self._legacy_ext(agent_mode, None, None, session_id, ext)
        )
        yield from stream.text()

    def agents_run(
        self,
        task: str,
        context: Optional[str] = None,
        system: Optional[str] = None,
        model: Optional[str] = None,
    ) -> AgentRunResult:
        body: Dict[str, Any] = {"task": task}
        if context:
            body["context"] = context
        if system:
            body["system"] = system
        if model:
            body["model"] = model
        return self.agents.run(body)

    def _legacy_feedback(self, request_id: str, rating: int, comment: Optional[str] = None) -> None:
        body: Dict[str, Any] = {"event_id": request_id, "rating": rating}
        if comment:
            body["comment"] = comment
        self.feedback.submit(body)

    def _legacy_models(self) -> List[Dict[str, Any]]:
        return self.models.list()

    def mint_token(self, scope: str, ttl_seconds: Optional[int] = None) -> Dict[str, Any]:
        """Mint an ephemeral scoped token; returns ``{"token", "expires_at", "scope"}`` (0.1.x shape)."""
        return self.tokens.create(scope, ttl_seconds).raw

    def _legacy_embeddings(
        self,
        input: Any,
        model: str = "codai-embed",
        dimensions: Optional[int] = None,
    ) -> List[List[float]]:
        body: Dict[str, Any] = {"model": model, "input": input}
        if dimensions is not None:
            body["dimensions"] = dimensions
        return self.embeddings.create(body).embeddings

    def transcribe(
        self,
        file_bytes: bytes,
        filename: str = "audio.webm",
        model: str = "codai-transcribe",
    ) -> str:
        """Speech-to-text via multipart upload (max 25 MB). Returns transcript."""
        return self.audio.transcribe(file_bytes, filename=filename, model=model)

    def speech(
        self,
        input: str,
        model: str = "codai-tts",
        voice: str = "alloy",
    ) -> bytes:
        """Text-to-speech. Returns audio bytes (default mp3)."""
        return self.audio.speech({"model": model, "input": input, "voice": voice})

    # ---------------------------------------------------------- internal
    @staticmethod
    def _legacy_body(
        messages: List[Dict[str, Any]],
        model: str,
        temperature: Optional[float],
        max_tokens: Optional[int],
        tools: Optional[List[Dict[str, Any]]],
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {"model": model, "messages": messages}
        if temperature is not None:
            body["temperature"] = temperature
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        if tools:
            body["tools"] = tools
        return body

    @staticmethod
    def _legacy_ext(
        agent_mode: bool,
        compact: Optional[str],
        best_of: Optional[int],
        session_id: Optional[str],
        ext: Optional[RequestExtensions],
    ) -> Dict[str, Any]:
        out: Dict[str, Any] = dict(ext or {})
        if session_id:
            out["session_id"] = session_id
        if agent_mode:
            out["mode"] = "agent"
        if compact:
            out["compact"] = compact
        if best_of is not None:
            out["best_of"] = best_of
        return out
