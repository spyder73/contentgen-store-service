from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timezone
import json
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class IdeaIn(BaseModel):
    seed: str
    template_id: str
    template_name: str = ""
    params: dict[str, Any] = {}
    run_id: str


class IdeaPatch(BaseModel):
    refined: str


class IdeaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    seed: str
    refined: str | None = None
    template_id: str
    template_name: str = ""
    params: dict[str, Any] = {}
    run_id: str
    created_at: datetime
    # Filled by the list join over clip_ratings; None until a clip is rated.
    # With single-shot ideas this is simply the clip's rating; a rerun's
    # second rated clip degrades it to a mean instead of corrupting anything.
    score: float | None = None
    note: str | None = None


class ClipRatingIn(BaseModel):
    clip_id: str
    score: int = Field(ge=1, le=5)
    note: str = ""
    idea_id: str | None = None


class ClipRatingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    clip_id: str
    idea_id: str | None = None
    score: int
    note: str = ""
    created_at: datetime
    updated_at: datetime


class ReviewTraceIn(BaseModel):
    id: str
    run_id: str
    template_id: str = ""
    checkpoint_id: str
    checkpoint_index: int
    verdict_id: str | None = None
    attempt: int = 0
    tier: str
    frame: str = ""
    candidate_id: str = ""
    provider: str = ""
    model: str = ""
    system_prompt: str = ""
    raw_output: str = ""
    images: list[dict[str, Any]] = []
    prompt_chars: int = 0
    prompt_hash: str = ""
    latency_ms: int = 0
    outcome: str = ""
    created_at: datetime | None = None


class ReviewTraceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    run_id: str
    template_id: str = ""
    checkpoint_id: str
    checkpoint_index: int
    verdict_id: str | None = None
    attempt: int = 0
    tier: str
    frame: str = ""
    candidate_id: str = ""
    provider: str = ""
    model: str = ""
    system_prompt: str = ""
    raw_output: str = ""
    images: list[dict[str, Any]] = []
    prompt_chars: int = 0
    prompt_hash: str = ""
    latency_ms: int = 0
    outcome: str = ""
    created_at: datetime


class ReviewCorrectionIn(BaseModel):
    run_id: str
    verdict_id: str
    trace_id: str | None = None
    template_id: str
    checkpoint_id: str
    tier: str = ""
    frame: str = ""
    label: Literal["false_pass", "false_fail", "correct"]
    reason: str = Field(default="", max_length=500)
    scope: Literal["this_checkpoint", "this_pipeline", "all_pipelines", "this_model"] = "this_pipeline"
    # The generator model a this_model lesson is about — required there,
    # ignored (and left "") for every other scope.
    model_id: str = ""
    source: Literal["user", "ask_human", "inferred"] = "user"
    lesson: str = Field(default="", max_length=500)
    reinforces_id: str | None = None

    @model_validator(mode="after")
    def normalize_and_require_model_id(self) -> "ReviewCorrectionIn":
        self.model_id = self.model_id.strip()
        if self.scope == "this_model" and not self.model_id:
            raise ValueError("model_id is required when scope is 'this_model'")
        return self


class ReviewCorrectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    run_id: str
    verdict_id: str
    trace_id: str | None = None
    template_id: str
    checkpoint_id: str
    tier: str = ""
    frame: str = ""
    label: str
    reason: str = ""
    scope: str = "this_pipeline"
    model_id: str = ""
    source: str = "user"
    lesson: str = ""
    reinforces_id: str | None = None
    weight: int = 1
    created_at: datetime
    updated_at: datetime


class RenderTemplateListOut(BaseModel):
    """List item: everything but the (possibly large) validation report."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str | None = None
    name: str
    description: str = ""
    kind: str = "carousel"
    source: str = "user_saved"
    status: str = "active"
    config: dict[str, Any] = Field(default_factory=dict)
    preview_url: str | None = None
    approved_at: datetime | None = None
    visibility: str = "private"
    created_from_clip_id: str | None = None
    created_from_instruction: str | None = None
    created_at: datetime
    updated_at: datetime


class RenderTemplateOut(RenderTemplateListOut):
    validation_report_json: dict[str, Any] = Field(default_factory=dict)


class RenderTemplateStatusPatch(BaseModel):
    status: str
    validation_report_json: dict[str, Any] | None = None
    preview_url: str | None = Field(default=None, max_length=2048)


class RenderTemplateIn(BaseModel):
    id: str | None = None
    name: str
    description: str = ""
    kind: str = "carousel"
    source: str = "user_saved"
    status: str = "active"
    config: dict[str, Any] = Field(default_factory=dict)
    preview_url: str | None = None
    created_from_clip_id: str | None = None
    created_from_instruction: str | None = None


class RenderTemplateCloneIn(BaseModel):
    id: str | None = None
    name: str | None = None


class RenderProposalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    clip_id: str | None = None
    user_id: str | None = None
    kind: str = "carousel_design"
    status: str = "draft"
    instruction: str = ""
    source_template_id: str | None = None
    metadata_patch_json: dict[str, Any] = Field(default_factory=dict)
    template_config_json: dict[str, Any] = Field(default_factory=dict)
    preview_output_refs_json: Any = Field(default_factory=list)
    validation_report_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    approved_at: datetime | None = None


class RenderProposalIn(BaseModel):
    id: str | None = None
    clip_id: str | None = None
    kind: str = "carousel_design"
    status: str = "draft"
    instruction: str = ""
    source_template_id: str | None = None
    metadata_patch_json: dict[str, Any] = Field(default_factory=dict)
    template_config_json: dict[str, Any] = Field(default_factory=dict)
    preview_output_refs_json: Any = Field(default_factory=list)
    validation_report_json: dict[str, Any] = Field(default_factory=dict)


class RenderProposalStatusPatch(BaseModel):
    status: str
    validation_report_json: dict[str, Any] | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    display_name: str = ""
    is_active: bool = True
    is_admin: bool = False
    daily_spend_limit: int = 5000
    created_at: datetime


class AccessFeatureOut(BaseModel):
    feature_key: str
    whitelist_enabled: bool
    user_ids: list[str] = []


class UserAccessOut(BaseModel):
    user_id: str
    is_admin: bool = False
    allowed_features: list[str] = []
    visible_tabs: list[str] = []


class AccessFeaturePatch(BaseModel):
    whitelist_enabled: bool


class UserFeatureUpdate(BaseModel):
    feature_keys: list[str]


class ClipPromptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    # The owner. None for a legacy clip made before multi-tenancy, which stays
    # reachable by every caller (see is_foreign in app/stores/clip_media.py).
    user_id: str | None = None
    name: str
    metadata: dict[str, Any] = {}
    style: dict[str, Any] = {}
    media_refs: dict[str, Any] = {"images": [], "ai_videos": [], "audios": []}
    render_output_urls: list[Any] = []
    is_dirty: bool = False
    finished_at: datetime | None = None
    thumbnail_url: str | None = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm_row(cls, row) -> "ClipPromptOut":
        return cls(
            id=row.id,
            user_id=row.user_id,
            name=row.name,
            metadata=row.metadata_ or {},
            style=row.style or {},
            media_refs=row.media_refs or {"images": [], "ai_videos": [], "audios": []},
            render_output_urls=row.render_output_urls or [],
            is_dirty=row.is_dirty or False,
            finished_at=row.finished_at,
            thumbnail_url=row.thumbnail_url,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class ClipPromptIn(BaseModel):
    id: str
    name: str = ""
    metadata: dict[str, Any] = {}
    style: dict[str, Any] = {}
    media_refs: dict[str, Any] = {"images": [], "ai_videos": [], "audios": []}
    render_output_urls: list[Any] = []
    is_dirty: bool = False
    finished_at: datetime | None = None
    thumbnail_url: str | None = None


class ClipPromptPatch(BaseModel):
    """Partial clip update: only keys PRESENT in the request body are written.

    Every field defaults to None so an absent key round-trips as "not set" —
    the route reads ``model_dump(exclude_unset=True)`` rather than this
    model's values directly, so an explicit ``null`` (present, value None)
    still clears a column while a key the caller never sent leaves it alone.
    This is what lets the Go backend PATCH metadata edits (name/style/
    metadata/media_refs/is_dirty) without a GET-then-PUT round trip that can
    race a render-completion write and wipe finished_at/thumbnail_url/
    render_output_urls. Those render-owned columns are still patchable here
    (an explicit caller who means to clear them can), just never touched by
    an omitted key the way the old full-row PUT unconditionally did.
    """

    name: str | None = None
    metadata: dict[str, Any] | None = None
    style: dict[str, Any] | None = None
    media_refs: dict[str, Any] | None = None
    render_output_urls: list[Any] | None = None
    is_dirty: bool | None = None
    finished_at: datetime | None = None
    thumbnail_url: str | None = None


class MediaItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    # The owner. None for system or legacy media with no owner, which any user may
    # use but none owns: a caller deleting local files must tell the two apart.
    user_id: str | None = None
    clip_id: str | None = None
    type: str
    prompt: str
    file_url: str
    metadata: dict[str, Any] = {}
    output_spec: dict[str, Any] | None = None
    is_favourite: bool = False
    name: str = ""
    pipeline_run_id: str | None = None
    scene_id: str | None = None
    parent_media_id: str | None = None
    role: str | None = None
    # The original byte payload is stored in a deferred BLOB. file_mime_type is
    # written in the same transaction and is therefore a cheap durable-presence
    # marker for list responses without de-toasting the original.
    has_file: bool = False
    # Whether a grid thumbnail can be served for this item (a derivative already
    # exists, or it is an image whose bytes can be lazily thumbnailed). Lets the
    # Go list handler advertise a thumbnail URL only when one will resolve.
    has_thumbnail: bool = False
    # Tiny base64 ``data:`` URI blur-up placeholder, inlined for instant paint.
    # None for non-images / legacy rows (caller falls back to a neutral cell).
    micro_thumb: str | None = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm_row(cls, row) -> "MediaItemOut":
        # thumbnail_content_type / file_mime_type are not deferred, so reading
        # them here triggers no BLOB load. `getattr` guards rows constructed
        # before the 0017 columns existed (e.g. test fixtures).
        has_thumbnail = bool(getattr(row, "thumbnail_content_type", None))
        if not has_thumbnail and row.type == "image":
            has_thumbnail = bool(getattr(row, "file_mime_type", None))
        return cls(
            id=row.id,
            user_id=getattr(row, "user_id", None),
            clip_id=row.clip_id,
            type=row.type,
            prompt=row.prompt,
            file_url=row.file_url,
            metadata=row.metadata_ or {},
            output_spec=row.output_spec,
            is_favourite=row.is_favourite or False,
            name=row.name or "",
            pipeline_run_id=row.pipeline_run_id,
            scene_id=row.scene_id,
            parent_media_id=row.parent_media_id,
            role=row.role,
            has_file=bool(getattr(row, "file_mime_type", None)),
            has_thumbnail=has_thumbnail,
            # micro_thumbnail is a small TEXT column (not deferred) — reading it
            # adds no BLOB I/O. getattr guards pre-0018 rows / test fixtures.
            micro_thumb=getattr(row, "micro_thumbnail", None),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class RelatedMediaOut(BaseModel):
    """Lineage of a media item — the parent it derived from, its co-variations
    (siblings sharing a parent), and the variations derived from it. Each is a
    full ``MediaItemOut`` so the inspector can render a navigable thumbnail.
    ``parent`` is None for roots / uploads; the lists are empty when absent.
    """

    parent: MediaItemOut | None = None
    siblings: list[MediaItemOut] = []
    variations: list[MediaItemOut] = []


class MediaItemIn(BaseModel):
    id: str
    clip_id: str | None = None
    type: str
    prompt: str = ""
    file_url: str = ""
    metadata: dict[str, Any] = {}
    output_spec: dict[str, Any] | None = None
    name: str = ""
    pipeline_run_id: str | None = None
    scene_id: str | None = None
    parent_media_id: str | None = None
    role: str | None = None


class MediaItemPatch(BaseModel):
    """Targeted media update used by asynchronous persistence workers.

    ``metadata_merge`` is shallow-merged atomically into the existing JSONB
    object; omitted keys remain untouched, so concurrent cost and persistence
    updates cannot overwrite each other.
    """

    file_url: str | None = Field(default=None, max_length=2048)
    metadata_merge: dict[str, Any] = Field(default_factory=dict)


class ToggleFavouriteBody(BaseModel):
    is_favourite: bool


class SwapClipMediaBody(BaseModel):
    kind: str  # "image" | "ai_video" | "audio"
    media_index: int
    new_media_id: str
    # Optional: when set, swap_clip_media resolves the slot to replace by
    # FINDING this id in the bucket rather than by trusting media_index's
    # position. get_full_clip's media array has no guaranteed order (see its
    # own comment in stores/clip_media.py), so an index a caller computed off an
    # earlier fetch of that array can drift from the store's current
    # media_refs order; naming the id a caller means to replace cannot drift
    # the same way. media_index stays required and is used as the positional
    # fallback when this is absent.
    old_media_id: str | None = None


class RenameMediaBody(BaseModel):
    name: str


class ClipSummaryOut(BaseModel):
    id: str
    name: str
    created_at: datetime
    updated_at: datetime
    finished_at: datetime | None = None
    thumbnail_url: str | None = None
    is_dirty: bool = False
    media_count: dict[str, int] = {"images": 0, "ai_videos": 0, "audios": 0}
    # Carried so a caller can render a summary row (style label, finished
    # outputs) without fetching the whole clip.
    style: dict = {}
    render_output_urls: list[str] = []


class ClipFullOut(BaseModel):
    clip: ClipPromptOut
    media: list[MediaItemOut]


class MediaStatsOut(BaseModel):
    total: int
    image: int
    video: int
    audio: int
    # Source-bucket facet counts (library-wide), so the UI can show correct
    # uploaded/generated totals on the source chips rather than per-page counts.
    # Default 0 keeps older callers / fixtures that don't set them valid.
    uploaded: int = 0
    generated: int = 0


class LegacyAssetMediaOut(BaseModel):
    """A media row still pointing at the backend's scratch directory.

    Those files predate routing lip-sync and animate output through the durable
    upload path: the bytes exist only on one container's volume, so nothing else
    can serve them and a lost volume loses them. The backend migrates them on
    boot; this is how it finds them.
    """

    id: str
    user_id: str | None = None
    file_url: str
    type: str


class MediaRetentionIn(BaseModel):
    """Window for the media-retention sweep.

    ``dry_run`` defaults to true so a mis-typed call reports instead of erasing.
    """

    older_than_days: int = Field(ge=1)
    dry_run: bool = True


class MediaRetentionOut(BaseModel):
    dry_run: bool
    older_than_days: int
    cutoff: datetime
    # Rows that lost file/thumbnail/micro-thumbnail bytes (rendered clips only).
    stripped_rows: int
    stripped_bytes: int
    # Rows that lost their cached 480p proxy — counted separately because the
    # proxy is dropped from ANY row past the cutoff, not just rendered clips.
    proxies_cleared: int
    proxy_bytes_freed: int


class PagedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    limit: int


# ── Series ───────────────────────────────────────────────────────────────

def _validate_memories(value: list[Any] | None) -> list[Any] | None:
    """Every memory must carry text — a rule with nothing to say cannot be
    rendered into a prompt, so it is rejected here rather than stored as noise.
    The rest of the item (id, created_at, source) passes through untouched.
    ``None`` is the "field not supplied" sentinel, not a memory list."""
    if value is None:
        return None
    for item in value:
        if not isinstance(item, dict):
            raise ValueError("each memory must be an object")
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("each memory needs a non-empty text")
    return value


class SeriesOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str = ""
    concept: str = ""
    # The pipeline template every episode of this show runs.
    template_id: str | None = None
    # [{"id","text","created_at","source":"user"|"auto"}]
    memories: list[Any] = []
    # {"<checkpoint_id>": [{"source":"media"|"cast"|"episode:last_frame", …}]}
    slot_map: dict[str, Any] = {}
    parameters: dict[str, Any] = {}
    # Per-series format brief — the show's genre and style, read by the crew.
    format_brief: str = ""
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm_row(cls, row) -> "SeriesOut":
        return cls(
            id=row.id,
            name=row.name,
            description=row.description,
            concept=row.concept,
            template_id=row.template_id,
            memories=row.memories or [],
            slot_map=row.slot_map or {},
            parameters=row.parameters or {},
            format_brief=row.format_brief or "",
            metadata=row.metadata_ or {},
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class SeriesIn(BaseModel):
    """PUT body with merge semantics: a v2 field the client never mentioned
    keeps its stored value, which is what keeps the not-yet-redeployed frontend
    — it PUTs the v1 shape — from wiping the show's binding, memories, wiring
    and parameters. A field that IS mentioned is written: ``[]`` / ``{}`` clears
    a collection, and an explicit ``null`` on the nullable ``template_id``
    unbinds the show (the store tests membership in ``model_fields_set``, so
    absent and null are different things). A ``null`` on the NOT NULL columns
    is treated as "not mentioned" — they cannot be cleared, only replaced.

    The same goes for ``name``, ``description``, ``concept`` and ``metadata``:
    a body that leaves one out keeps the stored value, so a caller can send
    just the keys it changes. ``name`` is therefore optional here and required
    only when the row is new (the store refuses that insert with a 422)."""

    id: str
    name: str | None = None
    description: str | None = None
    concept: str | None = None
    template_id: str | None = None
    memories: list[Any] | None = None
    slot_map: dict[str, Any] | None = None
    # Pipeline parameters are strings — a number here means a caller is
    # inventing a second encoding for the same field.
    parameters: dict[str, str] | None = None
    # Absent or null keeps the stored brief; a string, even "", is written.
    format_brief: str | None = None
    metadata: dict[str, Any] | None = None

    _check_memories = field_validator("memories")(_validate_memories)


# ── Character ────────────────────────────────────────────────────────────

class CharacterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    series_id: str
    name: str
    description: str = ""
    voice: str = ""
    # The cast sheet holds more than people. Validated on the way in (see
    # CharacterIn), plain text on the way out: one off-vocabulary row must not
    # 500 the whole list — and must stay readable so it can be repaired.
    kind: str = "character"
    # Identity anchors — details that must survive every regeneration.
    anchors: list[Any] = []
    voice_media_id: str | None = None
    reference_image_media_id: str | None = None
    generator_profile_id: str | None = None
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm_row(cls, row) -> "CharacterOut":
        return cls(
            id=row.id,
            series_id=row.series_id,
            name=row.name,
            description=row.description,
            voice=row.voice,
            kind=row.kind,
            anchors=row.anchors or [],
            voice_media_id=row.voice_media_id,
            reference_image_media_id=row.reference_image_media_id,
            generator_profile_id=row.generator_profile_id,
            metadata=row.metadata_ or {},
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class CharacterIn(BaseModel):
    """PUT body with merge semantics — see SeriesIn. An explicit
    ``"voice_media_id": null`` unlinks the voice sample (likewise
    ``reference_image_media_id`` and ``generator_profile_id``); omitting the key
    keeps it. ``name``, ``description``, ``voice`` and ``metadata`` keep their
    stored value when left out, and ``name`` is required only for a new row.
    The write gate for the cast vocabulary lives here."""

    id: str
    series_id: str
    name: str | None = None
    description: str | None = None
    voice: str | None = None
    kind: Literal["character", "place", "prop"] | None = None
    anchors: list[Any] | None = None
    voice_media_id: str | None = None
    reference_image_media_id: str | None = None
    generator_profile_id: str | None = None
    metadata: dict[str, Any] | None = None


# ── Episode ──────────────────────────────────────────────────────────────

class EpisodeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    series_id: str
    episode_number: int
    title: str = ""
    synopsis: str = ""
    prev_episode_summary: str = ""
    # The ledger of what actually ran.
    status: str = "draft"
    run_id: str | None = None
    idea_id: str | None = None
    clip_id: str | None = None
    storyline: dict[str, Any] = {}
    last_frame_media_id: str | None = None
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm_row(cls, row) -> "EpisodeOut":
        return cls(
            id=row.id,
            series_id=row.series_id,
            episode_number=row.episode_number,
            title=row.title,
            synopsis=row.synopsis,
            prev_episode_summary=row.prev_episode_summary,
            status=row.status,
            run_id=row.run_id,
            idea_id=row.idea_id,
            clip_id=row.clip_id,
            storyline=row.storyline or {},
            last_frame_media_id=row.last_frame_media_id,
            metadata=row.metadata_ or {},
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class EpisodeIn(BaseModel):
    """PUT body with merge semantics — see SeriesIn. The sharpest edge this
    closes: renaming an episode from the old UI must not flip a running episode
    back to ``draft``. The nullable ledger references (``run_id``, ``idea_id``,
    ``clip_id``, ``last_frame_media_id``) go by presence, so an explicit
    ``null`` unlinks one — a run that produced no clip does not need a second
    route to say so."""

    id: str
    series_id: str
    episode_number: int
    title: str = ""
    synopsis: str = ""
    prev_episode_summary: str = ""
    status: str | None = None
    run_id: str | None = None
    idea_id: str | None = None
    clip_id: str | None = None
    storyline: dict[str, Any] | None = None
    last_frame_media_id: str | None = None
    metadata: dict[str, Any] = {}


class EpisodePatch(BaseModel):
    """PATCH body: only the keys actually present are written, so a caller that
    knows one fact about an episode (``{"status": "complete"}``) can say it
    without restating the row. Unknown keys are refused rather than silently
    dropped — a typo in a recorder payload must fail loudly, not vanish.

    Explicit ``null`` clears the nullable ledger references; the NOT NULL
    columns refuse it (see ``_reject_explicit_null``)."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    synopsis: str | None = None
    prev_episode_summary: str | None = None
    status: str | None = None
    run_id: str | None = None
    idea_id: str | None = None
    clip_id: str | None = None
    storyline: dict[str, Any] | None = None
    last_frame_media_id: str | None = None
    metadata: dict[str, Any] | None = None

    @field_validator(
        "title", "synopsis", "prev_episode_summary", "status", "storyline", "metadata"
    )
    @classmethod
    def _reject_explicit_null(cls, value: Any) -> Any:
        # Defaults are not validated, so this only fires on an explicit null —
        # which would violate the column's NOT NULL at the database.
        if value is None:
            raise ValueError("must not be null")
        return value


class ClipstylePackageMetadataOut(BaseModel):
    """A clipstyle package row without its package files (GET /v1/clipstyle-packages/metadata).

    ``style_id`` and ``version`` are the row's ``config.manifest.id`` and ``.version``; either is
    None when the manifest does not carry it as expected.
    """

    id: str
    user_id: str | None = None
    name: str
    status: str
    style_id: str | None = None
    version: int | None = None
    created_at: datetime
    updated_at: datetime


class ClipstylePackageMetadataPage(BaseModel):
    """One page of GET /v1/clipstyle-packages/metadata (``page`` is 1-based)."""

    items: list[ClipstylePackageMetadataOut]
    total: int
    page: int
    limit: int


# Phase 4: a frozen render bundle (migration 0038). The patterns mirror the bridge's own checks
# (modal_bridge/bundles.py): a lowercase sha256, a store media id, and an image ref.
_BUNDLE_SHA256 = r"^[0-9a-f]{64}$"
_BUNDLE_MEDIA_ID = r"^[A-Za-z0-9][A-Za-z0-9-]{0,63}$"
_BUNDLE_IMAGE_REF = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$"


class ClipstyleRenderBundleIn(BaseModel):
    bundle_sha256: str = Field(pattern=_BUNDLE_SHA256)
    media_id: str = Field(pattern=_BUNDLE_MEDIA_ID)
    image_ref: str = Field(pattern=_BUNDLE_IMAGE_REF)


class ClipstyleRenderBundleOut(ClipstyleRenderBundleIn):
    model_config = ConfigDict(from_attributes=True)

    template_id: str
    created_at: datetime


class ClipstylePackageResolveOut(BaseModel):
    """GET /v1/clipstyle-packages/resolve: the facts about one approved package version, as the
    caller asked. The store does not decide access; the backend does (owner OR published, never
    revoked, with a bundle for rendering)."""

    template_id: str
    owner: str | None = None
    caller_is_owner: bool
    visibility: str
    style: str
    version: int
    has_bundle: bool
    image_refs: list[str]
    implements: str | None = None
    kind: str = ""  # the manifest kind (carousel | video | scene); "" when the row has none


class VisibilityPatch(BaseModel):
    visibility: Literal["private", "published", "revoked"]


class ClipstyleUsableOut(BaseModel):
    """GET /v1/clipstyle-packages/usable: the caller's own unrevoked approved versions, plus
    everyone's published ones (design § Visibility and publishing). No package files."""

    template_id: str
    owner: str | None = None
    caller_is_owner: bool
    style: str
    version: int
    visibility: str
    implements: str | None = None


class ClipstyleCatalogOut(BaseModel):
    """GET /v1/internal/clipstyle-packages/catalog: every approved package row, for the admin.
    No package files."""

    template_id: str
    owner: str | None = None
    name: str
    style: str | None = None
    version: int | None = None
    visibility: str
    approved_at: datetime | None = None


# X-M8: only these checkpoint kinds may be reaped ("before a second user"'s listed holds —
# LoRA training, the builder's classify hold, and the operator's per-call handler holds: a chat
# turn and a paid search). A backend bug sending any other checkpoint (for example a long
# clip_render) would otherwise be accepted and could reap a live hold; no money is lost either way
# (a later settle debits only the actual cost), but `reserved` would drift until then. Keep this in
# sync with the rules the backend actually sends (creditsreaper.DefaultRules): one rule outside
# this set refuses the whole pass.
_ALLOWED_STALE_HOLD_RULES = {("lora_training", "prefix"), ("builder_clipstyle_understand", "exact"),
                             ("operator_chat", "exact"), ("operator_sourcing", "exact")}


class StaleHoldRule(BaseModel):
    """One rule of POST /v1/internal/credits/reap-stale-holds: release open holds of this
    checkpoint kind once they are older than `older_than_s`."""

    checkpoint: str = Field(pattern=r"^[a-z][a-z0-9_:.-]{1,63}$")
    match: Literal["prefix", "exact"]
    older_than_s: int = Field(ge=600, le=30 * 86400)

    @model_validator(mode="after")
    def allowlisted_checkpoint_kind(self) -> "StaleHoldRule":
        if (self.checkpoint, self.match) not in _ALLOWED_STALE_HOLD_RULES:
            raise ValueError("checkpoint_not_allowlisted")
        return self


class StaleHoldReapIn(BaseModel):
    rules: list[StaleHoldRule] = Field(min_length=1, max_length=10)
    limit: int = Field(default=200, ge=1, le=500)


class ClipstyleAssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    template_id: str
    label: str
    sha256: str
    media_id: str
    mime: str
    created_at: datetime


# ── operator chat (migrations 0042, 0043, 0044, 0045) ────────────────────────

ChatThreadStatus = Literal["idle", "working"]
ChatRole = Literal["user", "operator"]
# 0043 added ``node`` / ``event`` (the director's live graph) and the three director approvals.
ChatKind = Literal["text", "tool", "approval", "run", "media", "error", "node", "event"]
# 0044 added sourcing.run (the chat's paid searches); 0045 added production.budget (a production's budget card);
# 0046 added playbook.save (the card an agent's playbook edit waits behind); 0051 the four clipstyle.* actions; 0052 scene.build and scene.render.
ChatAction = Literal[
    "run.start", "run.continue", "image.generate", "clip.render", "plan.approve", "frames.approve", "graph.extend",
    "sourcing.run", "production.budget", "playbook.save", "routine.save", "routine.delete",
    "clipstyle.build", "clipstyle.edit", "clipstyle.save", "clipstyle.publish",
    "scene.build", "scene.render", "routine.budget", "telegram.targets",
]
ChatApprovalStatus = Literal["pending", "approved", "used", "declined", "expired"]


def _uuid_or_none(value: str | None) -> str | None:
    """Canonical form of a caller-minted id; anything that is not a UUID is a 422."""
    if value is None:
        return None
    try:
        return str(uuid.UUID(value))
    except (ValueError, AttributeError, TypeError):
        raise ValueError("must be a UUID")


def _as_utc(value: datetime) -> datetime:
    """Naive means UTC; an aware time is converted, so every store dialect keeps the same instant."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class ChatThreadIn(BaseModel):
    # The caller may mint the id so a retried POST is idempotent.
    id: str | None = None
    title: str = ""
    provider: str = ""
    model: str = ""
    series_id: str | None = None
    transcript: list[Any] = []
    known_media: list[Any] = []

    _canonical_ids = field_validator("id", "series_id")(_uuid_or_none)


class ChatThreadSummary(BaseModel):
    """A thread as listed: no transcript, no known media."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str = ""
    provider: str = ""
    model: str = ""
    series_id: str | None = None
    cost_usd: float = 0
    status: ChatThreadStatus = "idle"
    unread: bool = False
    routine_id: str | None = None
    created_at: datetime
    updated_at: datetime


class ListedProduction(BaseModel):
    """The production a list row shows: the open one, else the newest closed. ``settled_usd`` and
    ``held_usd`` are the ledger's figures for an open production with a budget, None otherwise."""

    id: str
    status: str
    budget_usd: float = 0
    settled_usd: float | None = None
    held_usd: float | None = None
    outcome: str = ""
    closed_at: datetime | None = None


class ListedRoutine(BaseModel):
    """The routine that owns a thread, as its list row shows it."""

    cadence: str
    weekday: int | None = None
    time_of_day: str
    state: str
    run_count: int = 0
    last_outcome: str | None = None
    last_error_code: str | None = None
    last_run_at: datetime | None = None


class ChatThreadListItem(ChatThreadSummary):
    """A thread as the list route answers it, never as a single read does. ``needs_you``: it has a
    pending card the owner can press, at most 14 days old (``pending_count`` > 0; ``pending_*`` describe the
    newest one).
    ``jobs_running``: its open production has a render or media job in flight. ``last_*`` is its last line
    and ``thumb_media_id`` its newest picture."""

    last_text: str = ""
    last_role: str = ""
    last_kind: str = ""
    thumb_media_id: str | None = None
    needs_you: bool = False
    jobs_running: bool = False
    pending_count: int = 0
    pending_action: str | None = None
    pending_summary: str = ""
    pending_amount_usd: float = 0
    latest_production: ListedProduction | None = None
    routine_info: ListedRoutine | None = None


class ChatThreadOut(ChatThreadSummary):
    transcript: list[Any] = []
    known_media: list[Any] = []
    tool_groups: list[str] = []
    telegram_targets: list[str] = []


class TelegramRecipientIn(BaseModel):
    username: str = Field(default="", max_length=64)


class TelegramRecipientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    telegram_id: str
    username: str = ""
    created_at: datetime


# A Telegram chat id: a person's is positive, a group's or a channel's negative.
TELEGRAM_ID = re.compile(r"^-?[0-9]{1,20}$")
TELEGRAM_TARGETS_MAX = 10


class ChatThreadPatch(BaseModel):
    """Every field optional; ``series_id`` is decided by presence, so an explicit null
    unbinds the show. ``add_cost_usd`` is an atomic increment, never a replacement."""

    title: str | None = None
    provider: str | None = None
    model: str | None = None
    series_id: str | None = None
    transcript: list[Any] | None = None
    known_media: list[Any] | None = None
    tool_groups: list[str] | None = Field(default=None, max_length=8)
    status: ChatThreadStatus | None = None
    unread: bool | None = None
    add_cost_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    # The Telegram ids this chat sends to: at most ten, each one of the user's recipients (the store checks).
    telegram_targets: list[str] | None = None

    _canonical_series = field_validator("series_id")(_uuid_or_none)

    @field_validator("telegram_targets")
    @classmethod
    def _targets(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        if len(v) > TELEGRAM_TARGETS_MAX or not all(TELEGRAM_ID.match(t) for t in v):
            raise ValueError(f"at most {TELEGRAM_TARGETS_MAX} ids, each 1-20 digits after an optional minus")
        return list(dict.fromkeys(v))

    @field_validator("tool_groups")
    @classmethod
    def _tool_group_names(cls, v: list[str] | None) -> list[str] | None:
        """Names are 1-20 lowercase letters; repeats collapse to the first sighting."""
        if v is None:
            return None
        out: list[str] = []
        for name in v:
            name = name.strip()
            if not re.fullmatch(r"[a-z]{1,20}", name):
                raise ValueError("tool group names are 1-20 lowercase letters")
            if name not in out:
                out.append(name)
        return out


class ChatMessageIn(BaseModel):
    id: str | None = None
    role: ChatRole
    kind: ChatKind = "text"
    text: str = ""
    data: dict[str, Any] = {}

    _canonical_id = field_validator("id")(_uuid_or_none)


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    thread_id: str
    seq: int
    role: ChatRole
    kind: ChatKind
    text: str = ""
    data: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime


class ChatMessagePatch(BaseModel):
    """``data`` replaces the stored data; it is not merged."""

    text: str | None = None
    data: dict[str, Any] | None = None


class ChatApprovalIn(BaseModel):
    id: str | None = None
    message_id: str | None = None
    action: ChatAction
    subject: str = ""
    amount_usd: float = Field(ge=0, allow_inf_nan=False)
    summary: str = ""
    breakdown: dict[str, Any] | list[Any] = {}

    _canonical_ids = field_validator("id", "message_id")(_uuid_or_none)


CHOICE_KEY = re.compile(r"^[a-z_]{1,20}$")
CHOICES_MAX = 10
ROUTINE_BUDGET_MAX_USD = 10.0


def _choice_keys(value: list[str] | None) -> list[str] | None:
    """Spend-category keys (a routine's ticks, a press's choices): at most ten, each ``^[a-z_]{1,20}$``,
    repeats collapsed. The store keeps them opaque; the backend owns their meaning."""
    if value is None:
        return None
    if len(value) > CHOICES_MAX or not all(CHOICE_KEY.match(key) for key in value):
        raise ValueError(f"at most {CHOICES_MAX} keys, each of a-z and _ (1-20 characters)")
    return list(dict.fromkeys(value))


class ChatApprovalOut(BaseModel):
    """Never carries ``token_sha256``: the hash is the credential ``consume`` takes."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    thread_id: str
    message_id: str | None = None
    action: ChatAction
    subject: str = ""
    amount_usd: float
    summary: str = ""
    breakdown: dict[str, Any] | list[Any] = {}
    choices: list[str] | None = None
    status: ChatApprovalStatus
    expires_at: datetime | None = None
    created_at: datetime
    decided_at: datetime | None = None
    used_at: datetime | None = None


class ChatApprovalApprove(BaseModel):
    token_sha256: str = Field(min_length=1, max_length=128)
    expires_at: datetime
    # The ticked spend categories; [] is "nothing paid", absent (None) is a card with no checklist.
    choices: list[str] | None = None

    _utc = field_validator("expires_at")(_as_utc)
    _keys = field_validator("choices")(_choice_keys)


class ChatApprovalConsume(BaseModel):
    """Plain strings on purpose: a wrong action or subject is a named 409 refusal, not a 422."""

    thread_id: str
    token_sha256: str
    action: str
    subject: str
    needed_usd: float = Field(ge=0, allow_inf_nan=False)


# ── chat productions (migration 0045) ────────────────────────────────────────

ProductionStatus = Literal["open", "closed"]


class ProductionIn(BaseModel):
    """A new production opens with a budget of 0; the budget is added on an approved card."""

    title: str
    goal: str
    playbook_slug: str | None = None
    agent_cap_usd: float = Field(ge=0, allow_inf_nan=False)
    # A routine's budget: a funded production with an end and its ticks. All three or none.
    budget_usd: float | None = Field(default=None, gt=0, le=ROUTINE_BUDGET_MAX_USD, allow_inf_nan=False)
    ends_at: datetime | None = None
    allowed: list[str] | None = None

    _utc = field_validator("ends_at")(lambda value: None if value is None else _as_utc(value))
    _keys = field_validator("allowed")(_choice_keys)

    @model_validator(mode="after")
    def _budget_end_and_ticks_go_together(self) -> "ProductionIn":
        if len({self.budget_usd is None, self.ends_at is None, self.allowed is None}) != 1:
            raise ValueError("budget_usd, ends_at and allowed go together")
        return self


class ProductionLogIn(BaseModel):
    text: str
    media_ids: list[str] = []
    clip_ids: list[str] = []


class ProductionLogEntry(ProductionLogIn):
    at: datetime


FAILURE_MAX = 300


class ProductionWatch(BaseModel):
    """One job a production waits on. ``kind`` ``render`` is a clip's render (``clip_id``);
    ``media`` is a background media job (``media_id``, ``status`` ``running`` until it ends).
    ``started_at`` is when the backend registered it, by the clock that stamps a clip's
    ``finished_at``; a row from before it has none. The media fields are all optional, so a row
    from before them still loads (empty means not set, so a client may send a read watch back
    as it got it): ``batch`` groups the jobs of one call (one wake-up per batch),
    ``scene_key`` is the input key their tries are counted under (empty for music), and
    ``failure_kind`` / ``failure`` say why an ended job failed; ``failure`` is cut to
    ``FAILURE_MAX`` characters, never refused, because ``watches`` replaces the whole list and a
    refused end-of-job write would leave the job running."""

    kind: str
    clip_id: str = ""
    status: str
    started_at: datetime | None = None
    media_id: str = ""
    batch: str = ""
    what: Literal["", "video", "music"] = ""
    vendor: Literal["", "runware", "vertexai", "suno", "elevenlabs", "nanogpt", "openrouter"] = ""
    vendor_job_id: str = ""
    request_id: str = ""
    scene_key: str = ""
    failure_kind: str = ""
    failure: str = ""
    # A ``build`` watch (a chat's clip-style build session): its session id and the cap it may spend.
    session_id: str = ""
    cap_usd: float = 0

    @field_validator("failure", mode="before")
    @classmethod
    def _failure_is_cut(cls, value: Any) -> Any:
        return value[:FAILURE_MAX] if isinstance(value, str) else value


class ApprovedScene(BaseModel):
    """A scene the user approved. ``key`` is the input key the Go side computes
    (``f:<first>[:<last>]`` or ``r:<sorted ids joined by ,>``); the store keeps it opaque.
    ``approved_at`` is stamped by the store when the caller leaves it out."""

    key: str = Field(min_length=1)
    media_ids: list[str] = []
    preview_id: str = ""
    approved_at: datetime | None = None


class SceneShow(BaseModel):
    """One preview that showed a scene number: ``preview_id`` is the card's id, ``key`` the input
    key of what it showed (opaque, as in ``ApprovedScene``), ``media_ids`` the pictures."""

    preview_id: str
    key: str
    media_ids: list[str] = []
    shown_at: datetime | None = None


class ProductionArtifacts(BaseModel):
    """``tries`` counts the video tries spent per scene key. ``scenes`` is the history of what
    was shown per scene number (the number as a string), oldest first; the last entry of a
    number is the scene as it stands. A row from before it has none."""

    media_ids: list[str] = []
    clip_ids: list[str] = []
    approved_scenes: list[ApprovedScene] = []
    tries: dict[str, int] = {}
    scenes: dict[str, list[SceneShow]] = {}


class SceneShowIn(BaseModel):
    number: int = Field(ge=1, le=999)
    preview_id: str = Field(min_length=1)
    key: str = Field(min_length=1)
    media_ids: list[str] = []


class ProductionWake(BaseModel):
    reason: str


class ProductionClose(BaseModel):
    outcome: str


class ProductionPatch(BaseModel):
    """Every field optional, applied together in one write. The ``add_*`` amounts are atomic
    increments, never replacements. ``add_budget_usd`` is a card being applied: it names the
    ``budget_version`` it was priced against and is refused (409) if the budget has moved on.
    ``watches`` replaces the list; ``acked_seq`` is the only change a closed production takes.
    ``add_approved_scenes`` appends the scenes whose key is not there yet. ``add_scene_shows``
    appends each show to its scene number's history, skipping a (number, preview_id) already
    there. ``add_tries`` adds to the per-key try counts (a negative amount refunds one, never
    below 0)."""

    expect_budget_version: int | None = Field(default=None, ge=0)
    add_budget_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    add_agent_cap_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    add_agent_spent_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    append_log: list[ProductionLogIn] | None = None
    add_media_ids: list[str] | None = None
    add_clip_ids: list[str] | None = None
    add_approved_scenes: list[ApprovedScene] | None = None
    add_scene_shows: list[SceneShowIn] | None = None
    add_tries: dict[str, int] | None = None
    watches: list[ProductionWatch] | None = None
    bump_wake: ProductionWake | None = None
    acked_seq: int | None = Field(default=None, ge=0)
    close: ProductionClose | None = None

    @model_validator(mode="after")
    def _budget_names_its_version(self) -> "ProductionPatch":
        if (self.expect_budget_version is None) != (self.add_budget_usd is None):
            raise ValueError("expect_budget_version and add_budget_usd go together")
        return self


class ProductionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    thread_id: str
    user_id: str
    title: str = ""
    goal: str = ""
    playbook_slug: str | None = None
    status: ProductionStatus
    budget_usd: float
    budget_version: int
    agent_cap_usd: float
    agent_spent_usd: float
    log: list[ProductionLogEntry] = []
    artifacts: ProductionArtifacts = ProductionArtifacts()
    watches: list[ProductionWatch] = []
    wake_seq: int
    acked_seq: int
    wake_reason: str = ""
    outcome: str = ""
    ends_at: datetime | None = None
    allowed: list[str] | None = None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None


# ── playbooks (migration 0046) ───────────────────────────────────────────────

PlaybookStatus = Literal["active", "archived"]
PlaybookAuthor = Literal["user", "agent"]
PLAYBOOK_BODY_MAX = 32000


class PlaybookIn(BaseModel):
    """One save. ``expect_version`` is the version the caller read: 0 creates the playbook
    (refused if it exists), n >= 1 saves version n + 1 (refused, 409, if the playbook has moved
    on). ``based_on_shipped_version`` records which shipped file a copy came from; leaving it
    out keeps the stored value. ``seed_body`` and ``seed_note``, on a create only, are the text
    this save replaces (a shipped file's): they become version 1, by the user, and this save
    version 2, so the first edit can be undone."""

    name: str = Field(min_length=1)
    description: str = ""
    body: str = Field(max_length=PLAYBOOK_BODY_MAX)
    note: str = ""
    author: PlaybookAuthor
    based_on_shipped_version: int | None = Field(default=None, ge=1)
    expect_version: int = Field(ge=0)
    seed_body: str | None = Field(default=None, max_length=PLAYBOOK_BODY_MAX)
    seed_note: str | None = None

    @model_validator(mode="after")
    def a_seed_starts_a_playbook(self) -> "PlaybookIn":
        if self.seed_body is None and self.seed_note is None:
            return self
        if self.seed_body is None:
            raise ValueError("seed_note_without_seed_body")
        if self.expect_version != 0:
            raise ValueError("seed_only_on_create")
        return self


class PlaybookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    slug: str
    name: str
    description: str
    body: str
    version: int
    based_on_shipped_version: int | None = None
    status: PlaybookStatus
    created_at: datetime
    updated_at: datetime


class PlaybookVersionSummary(BaseModel):
    """A saved version without its body: what the history list returns."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    playbook_id: str
    version: int
    note: str
    author: PlaybookAuthor
    created_at: datetime


class PlaybookVersionOut(PlaybookVersionSummary):
    body: str



# ── video analyses (migration 0049) ──────────────────────────────────────────

VideoPlatform = Literal["youtube"]
VIDEO_ID_PATTERN = r"^[A-Za-z0-9_-]{11}$"


class VideoAnalysisIn(BaseModel):
    """One analysis of a long video. ``transcript`` is optional (a long video can have no
    captions); ``signals`` is stored as given."""

    url: str = Field(max_length=500)
    title: str = Field(max_length=300)
    channel: str = Field(max_length=200)
    duration_s: float = Field(gt=0, le=10800)
    transcript: dict | None = None
    signals: dict
    candidates: list = Field(default_factory=list, max_length=40)

    @field_validator("transcript")
    @classmethod
    def _transcript_size(cls, v: dict | None) -> dict | None:
        segments = v.get("segments") if v else None
        if isinstance(segments, list) and len(segments) > 12000:
            raise ValueError("transcript_too_long")
        return v

    @field_validator("signals")
    @classmethod
    def _signals_size(cls, v: dict) -> dict:
        rows = v.get("rows")
        if isinstance(rows, list) and len(rows) > 1200:
            raise ValueError("signals_too_long")
        return v


class JudgedWindow(BaseModel):
    """A stretch of the video (seconds) a pick set looked at, whether or not it chose a moment in it."""

    start: float = Field(ge=0, allow_inf_nan=False)
    end: float = Field(allow_inf_nan=False)

    @model_validator(mode="after")
    def _ends_after_it_starts(self) -> "JudgedWindow":
        if self.end <= self.start:
            raise ValueError("end must be after start")
        return self


class VideoAnalysisPicksIn(BaseModel):
    """``judged`` is every window the pick set looked at (at most 40); a body without it records none."""

    brief: str = Field(min_length=1, max_length=500)
    moments: list[dict] = Field(max_length=20)
    judged: list[JudgedWindow] = Field(default=[], max_length=40)


class VideoAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    platform: VideoPlatform
    video_id: str
    url: str
    title: str
    channel: str
    duration_s: float
    transcript: dict | None = None
    signals: dict
    candidates: list
    picks: list
    created_at: datetime
    expires_at: datetime


# ── routines (migration 0050) ────────────────────────────────────────────────

RoutineCadence = Literal["daily", "weekly"]
RoutineState = Literal["active", "paused"]
RoutineOutcome = Literal["ok", "failed", "skipped"]
ROUTINE_LIMIT = 5


class RoutineIn(BaseModel):
    """A new routine. ``thread_id`` is the chat thread it runs in: the store links the thread
    to the routine in the same transaction."""

    name: str = Field(min_length=1, max_length=80)
    prompt: str = Field(min_length=1, max_length=2000)
    cadence: RoutineCadence
    weekday: int | None = Field(default=None, ge=0, le=6)
    time_of_day: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    time_zone: str = Field(min_length=1, max_length=64)
    thread_id: str | None = None
    next_run_at: datetime

    _utc = field_validator("next_run_at")(_as_utc)
    _canonical_thread = field_validator("thread_id")(_uuid_or_none)

    @model_validator(mode="after")
    def _weekday_matches_cadence(self) -> "RoutineIn":
        if (self.cadence == "weekly") != (self.weekday is not None):
            raise ValueError("weekday is required for weekly and forbidden for daily")
        return self


class RoutinePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: RoutineState | None = None
    next_run_at: datetime | None = None

    _utc = field_validator("next_run_at")(lambda v: None if v is None else _as_utc(v))


class RoutineClaimIn(BaseModel):
    due_at: datetime
    next_run_at: datetime

    _utc = field_validator("due_at", "next_run_at")(_as_utc)


class RoutineOutcomeIn(BaseModel):
    outcome: RoutineOutcome
    error_code: str | None = Field(default=None, max_length=80)
    at: datetime

    _utc = field_validator("at")(_as_utc)


class RoutineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    name: str
    prompt: str
    cadence: RoutineCadence
    weekday: int | None = None
    time_of_day: str
    time_zone: str
    state: RoutineState
    thread_id: str | None = None
    next_run_at: datetime
    last_run_at: datetime | None = None
    last_outcome: RoutineOutcome | None = None
    consecutive_failures: int
    last_error_code: str | None = None
    created_at: datetime


class RoutineSpendAdd(BaseModel):
    day: date
    add_usd: float = Field(allow_inf_nan=False, ge=-1000, le=1000)


class RoutineSpendReserve(BaseModel):
    day: date
    want_usd: float = Field(ge=0, le=1000, allow_inf_nan=False)
    budget_usd: float = Field(ge=0, le=1000, allow_inf_nan=False)


# ── scene videos (migration 0052) ────────────────────────────────────────────

SceneVideoStatus = Literal["draft", "voiced", "building", "built", "rendering", "ready", "failed"]
SCENE_VIDEO_LIMIT = 500
SCENE_FILES_MAX = 96
SCENE_FILE_MAX_BYTES = 64 * 1024
SCENE_FILES_MAX_BYTES = 512 * 1024


# Copied from remotion/modal_bridge/validator_types.py (PACKAGE_PATH_PATTERN): the paths a package may hold,
# with the draw-first layout (guide pages, shot files, object folders `assets/<name>/`; contract C1).
SCENE_PATH_PATTERN = re.compile(
    r"(?:manifest\.ts|schema\.ts|Template\.tsx|validate\.ts|writing-guide\.md|settings\.ts|settings\.json"
    r"|fixtures/(?!constructor\.json\Z)[a-z0-9][a-z0-9-]{0,63}\.json"
    r"|components/[A-Z][A-Za-z0-9]{0,63}\.tsx|lib/[a-z][A-Za-z0-9-]{0,63}\.ts"
    r"|guides/[a-z][a-z0-9-]{0,63}\.md|shots/[a-z][A-Za-z0-9]{1,31}\.tsx"
    r"|assets/[a-z][A-Za-z0-9]{1,31}/(?:[A-Z][A-Za-z0-9]{0,63}\.tsx|[a-z][A-Za-z0-9-]{0,63}\.ts))"
)
SCENE_JSON_MAX_BYTES = 2 * 1024 * 1024


def _scene_json(value: dict[str, Any] | None) -> dict[str, Any] | None:
    if value is not None and len(json.dumps(value, separators=(",", ":")).encode("utf-8")) > SCENE_JSON_MAX_BYTES:
        raise ValueError("over 2 MiB")
    return value


def _scene_files(value: dict[str, str] | None) -> dict[str, str] | None:
    if value is None:
        return None
    if len(value) > SCENE_FILES_MAX:
        raise ValueError(f"at most {SCENE_FILES_MAX} files")
    total = 0
    for path, text in value.items():
        if not SCENE_PATH_PATTERN.fullmatch(path):
            raise ValueError("path not allowed")
        size = len(path.encode("utf-8")) + len(text.encode("utf-8"))
        if size > SCENE_FILE_MAX_BYTES:
            raise ValueError("a file is over 64 KiB")
        total += size
    if total > SCENE_FILES_MAX_BYTES:
        raise ValueError("files are over 512 KiB in all")
    return value


VOICE_TAKES_MAX = 40


class VoiceTake(BaseModel):
    """One narration chunk: lines ``first``..``last`` voiced as one take."""

    model_config = ConfigDict(extra="forbid")

    first: int = Field(ge=0, le=VOICE_TAKES_MAX - 1)
    last: int = Field(ge=0, le=VOICE_TAKES_MAX - 1)
    texts: list[Annotated[str, Field(max_length=500)]]
    voice: str = Field(max_length=200)
    media_id: uuid.UUID

    @model_validator(mode="after")
    def _span(self) -> "VoiceTake":
        if self.first > self.last:
            raise ValueError("first is after last")
        if len(self.texts) != self.last - self.first + 1:
            raise ValueError("texts must hold one line per index")
        return self


def _voice_takes(value: list[VoiceTake] | None) -> list[VoiceTake] | None:
    if value is not None and len(value) > VOICE_TAKES_MAX:
        raise ValueError(f"at most {VOICE_TAKES_MAX} takes")
    return value


SCENE_PICTURES_MAX = 12
SCENE_PICTURE_BYTES_MAX = 5 * 1024 * 1024
SCENE_PICTURE_SIDE_MAX = 8192
SCENE_PICTURE_PIXELS_MAX = 40_000_000
_PICTURE_LABEL = re.compile(r"^pic-[a-z0-9]{1,24}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_HTTP_URL = re.compile(r"^https?://\S+$")


class ScenePicture(BaseModel):
    """One picture of a scene video; the bytes are a hidden ``scene_picture`` media."""

    model_config = ConfigDict(extra="forbid")

    label: str
    media_id: uuid.UUID
    sha256: str
    mime: Literal["image/png", "image/jpeg", "image/webp"]
    bytes: int = Field(ge=1, le=SCENE_PICTURE_BYTES_MAX)
    width: int = Field(ge=1, le=SCENE_PICTURE_SIDE_MAX)
    height: int = Field(ge=1, le=SCENE_PICTURE_SIDE_MAX)
    kind: Literal["library", "generated", "licensed", "screenshot"]
    credit: str | None = Field(default=None, max_length=300)
    licence: str | None = Field(default=None, max_length=80)
    licence_url: str | None = Field(default=None, max_length=2000)
    source_url: str | None = Field(default=None, max_length=2000)
    author: str | None = Field(default=None, max_length=200)

    @field_validator("label")
    @classmethod
    def _label(cls, value: str) -> str:
        if not _PICTURE_LABEL.fullmatch(value):
            raise ValueError("label must be pic-<name>, name of 1-24 lowercase letters or digits")
        return value

    @field_validator("sha256")
    @classmethod
    def _sha(cls, value: str) -> str:
        if not _SHA256.fullmatch(value):
            raise ValueError("sha256 must be 64 lowercase hex digits")
        return value

    @field_validator("licence_url", "source_url")
    @classmethod
    def _url(cls, value: str | None) -> str | None:
        if value is not None and not _HTTP_URL.fullmatch(value):
            raise ValueError("must be an http(s) url")
        return value

    @model_validator(mode="after")
    def _pixels(self) -> "ScenePicture":
        if self.width * self.height > SCENE_PICTURE_PIXELS_MAX:
            raise ValueError("picture is over 40 megapixels")
        return self


def _scene_pictures(value: list[ScenePicture] | None) -> list[ScenePicture] | None:
    if value is None:
        return None
    if len(value) > SCENE_PICTURES_MAX:
        raise ValueError(f"at most {SCENE_PICTURES_MAX} pictures")
    if len({p.label for p in value}) != len(value):
        raise ValueError("picture labels must be unique")
    return value or None


class SceneVideoIn(BaseModel):
    thread_id: str | None = Field(default=None, max_length=80)
    style_ref: str = Field(default="sceneStarter@1", min_length=1, max_length=120)
    title: str = Field(default="", max_length=200)


class SceneVideoPatch(BaseModel):
    """Only the fields sent are changed; an explicit null clears a nullable one."""

    model_config = ConfigDict(extra="forbid")

    thread_id: str | None = Field(default=None, max_length=80)
    style_ref: str | None = Field(default=None, min_length=1, max_length=120)
    title: str | None = Field(default=None, max_length=200)
    status: SceneVideoStatus | None = None
    files: dict[str, str] | None = None
    files_hash: str | None = Field(default=None, max_length=128)
    last_report: dict[str, Any] | None = None
    bundle: dict[str, Any] | None = None
    narration_media_id: str | None = Field(default=None, max_length=120)
    voice_timeline: dict[str, Any] | None = None
    voice_takes: list[VoiceTake] | None = None
    pictures: list[ScenePicture] | None = None
    plan: dict[str, Any] | None = None
    final_media_id: str | None = Field(default=None, max_length=120)
    session_id: str | None = Field(default=None, max_length=200)
    woken_at: datetime | None = None

    _pictures = field_validator("pictures")(_scene_pictures)
    _takes = field_validator("voice_takes")(_voice_takes)
    _files = field_validator("files")(_scene_files)
    _json = field_validator("last_report", "bundle", "plan", "voice_timeline")(_scene_json)
    _utc = field_validator("woken_at")(lambda v: None if v is None else _as_utc(v))

    @model_validator(mode="after")
    def _not_null_columns(self) -> "SceneVideoPatch":
        for name in ("style_ref", "title", "status"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


class SceneVideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    thread_id: str | None = None
    style_ref: str
    title: str
    status: SceneVideoStatus
    files: dict[str, str] | None = None
    files_hash: str | None = None
    last_report: dict[str, Any] | None = None
    bundle: dict[str, Any] | None = None
    narration_media_id: str | None = None
    voice_timeline: dict[str, Any] | None = None
    voice_takes: list[VoiceTake] | None = None
    pictures: list[ScenePicture] | None = None
    plan: dict[str, Any] | None = None
    final_media_id: str | None = None
    session_id: str | None = None
    woken_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


SCENE_EXAMPLES_KEEP = 20
SCENE_EXAMPLE_PLAN_MAX_BYTES = 65536


class SceneStyleExampleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    style_id: str = Field(min_length=1, max_length=64)
    style_ref: str = Field(max_length=80)
    title: str = Field(max_length=200)
    topic: str = Field(max_length=4000)
    plan: dict[str, Any]

    @field_validator("plan")
    @classmethod
    def _plan_size(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(json.dumps(value, separators=(",", ":")).encode("utf-8")) > SCENE_EXAMPLE_PLAN_MAX_BYTES:
            raise ValueError("over 64 KiB")
        return value


class SceneStyleExampleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    video_id: str
    style_id: str
    style_ref: str
    title: str
    topic: str
    plan: dict[str, Any]
    created_at: datetime
    updated_at: datetime


STYLE_NOTE_LIMIT = 15
SCENE_REVIEW_LIMIT = 3


class StyleNoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    style_id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=200)


class StyleNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    style_id: str
    text: str
    created_at: datetime


class SceneFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: float = Field(ge=0)
    end: float = Field(ge=0)
    item: str = Field(min_length=1, max_length=40)
    severity: Literal["must", "should"]
    what: str = Field(min_length=1, max_length=300)
    fix: str = Field(default="", max_length=300)


class SceneReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    media_id: str = Field(min_length=1, max_length=64)
    verdict: Literal["ready", "fix"]
    findings: list[SceneFinding] = Field(default_factory=list, max_length=10)
    summary: str = Field(default="", max_length=300)


class SceneReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    video_id: str
    media_id: str
    verdict: str
    findings: list[SceneFinding]
    summary: str
    created_at: datetime
