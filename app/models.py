from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer, LargeBinary, Numeric, Text, UniqueConstraint, false, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    username: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="TRUE")
    credits_balance: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    credits_reserved: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    is_admin: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="FALSE"
    )
    daily_spend_limit: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=5000, server_default="5000"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class CreditsLedger(Base):
    __tablename__ = "credits_ledger"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, server_default=func.gen_random_uuid()
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    delta: Mapped[int] = mapped_column(BigInteger, nullable=False)
    pipeline_run_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True
    )
    checkpoint_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    provider: Mapped[str | None] = mapped_column(Text, nullable=True)
    model: Mapped[str | None] = mapped_column(Text, nullable=True)
    cost_usd: Mapped[float | None] = mapped_column(Numeric(12, 6), nullable=True)
    cost_source: Mapped[str | None] = mapped_column(Text, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    admin_user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    idempotency_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "kind IN ('grant','hold','release','debit','adjust')",
            name="credits_ledger_kind_valid",
        ),
    )


class PipelineTemplate(Base):
    __tablename__ = "pipeline_templates"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    visibility: Mapped[str] = mapped_column(Text, nullable=False, default="private", server_default="private")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "visibility IN ('private','assigned','global')",
            name="pipeline_templates_visibility_valid",
        ),
    )


class PipelineTemplateAssignment(Base):
    __tablename__ = "pipeline_template_assignments"

    template_id: Mapped[str] = mapped_column(
        Text, ForeignKey("pipeline_templates.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        Index("ix_pipeline_template_assignments_user_id", "user_id"),
    )


class PromptTemplate(Base):
    __tablename__ = "prompt_templates"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    visibility: Mapped[str] = mapped_column(Text, nullable=False, default="private", server_default="private")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "visibility IN ('private','assigned','global')",
            name="prompt_templates_visibility_valid",
        ),
    )


class RenderTemplate(Base):
    __tablename__ = "render_templates"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    kind: Mapped[str] = mapped_column(Text, nullable=False, default="carousel", server_default="carousel")
    source: Mapped[str] = mapped_column(Text, nullable=False, default="user_saved", server_default="user_saved")
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active", server_default="active")
    config: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    preview_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_report_json: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Phase 4 (migration 0038): who may use an approved package version. Only the owner while
    # private; everyone while published; nobody (owner included) once revoked.
    visibility: Mapped[str] = mapped_column(Text, nullable=False, default="private", server_default="private")
    created_from_clip_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_from_instruction: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "source IN ('builtin','user_saved','agent_generated')",
            name="render_templates_source_valid",
        ),
        CheckConstraint(
            "status IN ('draft','active','archived','validated','approved','rejected')",
            name="render_templates_status_valid",
        ),
        CheckConstraint(
            "visibility IN ('private','published','revoked')",
            name="render_templates_visibility_valid",
        ),
        Index("ix_render_templates_user_id", "user_id"),
        Index("ix_render_templates_kind_status", "kind", "status"),
        # One approved row per package id@version (migration 0037). `sqlite_where` keeps the index
        # partial on the sqlite test engine too; Postgres is the deployed guarantee.
        Index(
            "ux_render_templates_approved_package_version",
            text("(config->'manifest'->>'id')"),
            text("(config->'manifest'->>'version')"),
            unique=True,
            postgresql_where=text("kind = 'clipstyle_package' AND status = 'approved'"),
            sqlite_where=text("kind = 'clipstyle_package' AND status = 'approved'"),
        ),
    )


class RenderProposal(Base):
    __tablename__ = "render_proposals"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    clip_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False, default="carousel_design", server_default="carousel_design")
    status: Mapped[str] = mapped_column(Text, nullable=False, default="draft", server_default="draft")
    instruction: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    source_template_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("render_templates.id", ondelete="SET NULL"), nullable=True
    )
    metadata_patch_json: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    template_config_json: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    preview_output_refs_json: Mapped[dict | list] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    validation_report_json: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "status IN ('draft','validated','approved','rejected','failed')",
            name="render_proposals_status_valid",
        ),
        Index("ix_render_proposals_user_id", "user_id"),
        Index("ix_render_proposals_clip_id", "clip_id"),
        Index("ix_render_proposals_status", "status"),
    )


class AccessFeature(Base):
    __tablename__ = "access_features"

    feature_key: Mapped[str] = mapped_column(Text, primary_key=True)
    whitelist_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="TRUE"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AccessFeatureUser(Base):
    __tablename__ = "access_feature_users"

    feature_key: Mapped[str] = mapped_column(
        Text, ForeignKey("access_features.feature_key", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        Index("ix_access_feature_users_user_id", "user_id"),
        UniqueConstraint("feature_key", "user_id", name="uq_access_feature_users_feature_user"),
    )


class SystemPrompt(Base):
    __tablename__ = "system_prompts"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ClipPrompt(Base):
    __tablename__ = "clip_prompts"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    name: Mapped[str] = mapped_column(Text, default="")
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    style: Mapped[dict] = mapped_column(JSONB, default=dict)
    media_refs: Mapped[dict] = mapped_column(
        JSONB, default=lambda: {"images": [], "ai_videos": [], "audios": []}
    )
    render_output_urls: Mapped[list] = mapped_column(JSONB, default=list)
    is_dirty: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="FALSE"
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    thumbnail_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Idea(Base):
    """One idea the user ran a pipeline from — the library's unit.

    ``seed`` is the raw typed input captured silently at run start; ``refined``
    is the discussion's approved brief, patched in at finalize (NULL for runs
    without a discussion). ``run_id`` is the FIRST run started from this idea:
    "Run again" reuses the idea id (stamped onto the new run) instead of
    minting a second row, so one idea never fragments across reruns.
    """

    __tablename__ = "ideas"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seed: Mapped[str] = mapped_column(Text, nullable=False)
    refined: Mapped[str | None] = mapped_column(Text, nullable=True)
    template_id: Mapped[str] = mapped_column(Text, nullable=False)
    template_name: Mapped[str] = mapped_column(Text, default="")
    params: Mapped[dict] = mapped_column(JSONB, default=dict)
    run_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Mirrors 0032 exactly (an autogenerate that "fixes" a drift here would
    # rewrite production indexes): the Layer-3 lookup is (user_id, template_id)
    # and the unique (user_id, run_id) is what guarantees one idea per run.
    __table_args__ = (
        Index("ix_ideas_user_template", "user_id", "template_id"),
        Index("ux_ideas_user_run", "user_id", "run_id", unique=True),
    )


class ClipRating(Base):
    """The verdict on a finished clip — exactly one per clip (upserted).

    ``idea_id`` is resolved from the clip's pipeline run at rating time and is
    NULLABLE on purpose: a transient resolution failure stores the rating
    anyway, and every re-rate re-resolves, so the link self-repairs.
    """

    __tablename__ = "clip_ratings"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    clip_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("clip_prompts.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    idea_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("ideas.id", ondelete="SET NULL"), nullable=True, index=True
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # 1-5 stars, enforced at the DB too (the route's pydantic bound only
    # covers requests that come through the route).
    __table_args__ = (
        CheckConstraint("score >= 1 AND score <= 5", name="ck_clip_ratings_score_range"),
    )


class ReviewTrace(Base):
    """One check-tier call the reviewer made — an append-only log, one row
    per attempt. ``id`` is caller-minted (the Go backend mints the trace id
    before the call) so a retried POST is idempotent rather than forking the
    log. ``verdict_id`` links back to the human-visible verdict this attempt
    produced and is nullable: a trace can be recorded before a verdict is
    finalized.
    """

    __tablename__ = "review_traces"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    template_id: Mapped[str] = mapped_column(Text, nullable=False, default="")
    checkpoint_id: Mapped[str] = mapped_column(Text, nullable=False)
    checkpoint_index: Mapped[int] = mapped_column(Integer, nullable=False)
    verdict_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tier: Mapped[str] = mapped_column(Text, nullable=False)
    frame: Mapped[str] = mapped_column(Text, nullable=False, default="")
    candidate_id: Mapped[str] = mapped_column(Text, nullable=False, default="")
    provider: Mapped[str] = mapped_column(Text, nullable=False, default="")
    model: Mapped[str] = mapped_column(Text, nullable=False, default="")
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    raw_output: Mapped[str] = mapped_column(Text, nullable=False, default="")
    images: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    prompt_chars: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    prompt_hash: Mapped[str] = mapped_column(Text, nullable=False, default="")
    latency_ms: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    outcome: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Mirrors 0033 exactly (an autogenerate that "fixes" a drift here would
    # rewrite production indexes).
    __table_args__ = (
        Index("ix_review_traces_run", "run_id"),
        Index("ix_review_traces_user_created", "user_id", "created_at"),
        Index("ix_review_traces_verdict", "verdict_id"),
    )


class ReviewCorrection(Base):
    """A human's ruling on one verdict — exactly one per (user, verdict),
    upserted in place. Re-judging a verdict updates the existing row rather
    than forking history, matching how ``ClipRating`` upserts on clip_id.
    """

    __tablename__ = "review_corrections"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    verdict_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    trace_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    template_id: Mapped[str] = mapped_column(Text, nullable=False)
    checkpoint_id: Mapped[str] = mapped_column(Text, nullable=False)
    tier: Mapped[str] = mapped_column(Text, nullable=False, default="")
    frame: Mapped[str] = mapped_column(Text, nullable=False, default="")
    label: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    scope: Mapped[str] = mapped_column(Text, nullable=False, default="this_pipeline")
    # The generator model a scope="this_model" lesson is about; "" for every
    # other scope.
    model_id: Mapped[str] = mapped_column(Text, nullable=False, default="")
    source: Mapped[str] = mapped_column(Text, nullable=False, default="user")
    lesson: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reinforces_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("review_corrections.id", ondelete="SET NULL"), nullable=True
    )
    weight: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Mirrors 0033 + 0034 + 0035 exactly (an autogenerate that "fixes" a drift
    # here would rewrite production indexes/constraints).
    __table_args__ = (
        Index("ux_review_corrections_user_verdict", "user_id", "verdict_id", unique=True),
        Index("ix_review_corrections_user_template_created", "user_id", "template_id", "created_at"),
        CheckConstraint("label IN ('false_pass','false_fail','correct')", name="ck_review_corrections_label"),
    )


class MediaItem(Base):
    __tablename__ = "media_items"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    clip_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("clip_prompts.id", ondelete="SET NULL"),
        nullable=True,
    )
    type: Mapped[str] = mapped_column(Text, nullable=False)
    prompt: Mapped[str] = mapped_column(Text, default="")
    file_url: Mapped[str] = mapped_column(Text, default="")
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    output_spec: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_favourite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="FALSE")
    name: Mapped[str] = mapped_column(Text, default="")
    pipeline_run_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    scene_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    parent_media_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("media_items.id", ondelete="SET NULL"),
        nullable=True,
    )
    role: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_data: Mapped[bytes | None] = mapped_column(LargeBinary(), nullable=True)
    file_mime_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Small derived thumbnail (webp, ≤512px long edge) used by the library grid so
    # cells never load the full-resolution original. Generated at file-store time
    # for images and lazily backfilled on first thumbnail GET for legacy rows.
    # Both nullable/additive (migration 0017): a NULL thumbnail falls back to the
    # original, preserving pre-thumbnail behaviour.
    thumbnail_data: Mapped[bytes | None] = mapped_column(LargeBinary(), nullable=True)
    thumbnail_content_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Tiny (~28px) webp blur-up placeholder stored as a base64 ``data:`` URI
    # *string* (a few hundred bytes). Unlike thumbnail_data this is small TEXT —
    # it is inlined directly in the list JSON so cells never flash empty while
    # the real thumbnail loads, with zero extra HTTP requests. Nullable/additive
    # (migration 0018): NULL falls back to the existing neutral cell.
    micro_thumbnail: Mapped[str | None] = mapped_column(Text, nullable=True)
    # 480p transcoded proxy derivative (video only), used by the Go backend's
    # `/media/proxy/:filename` route so the editor timeline never streams the
    # full-resolution original. Generated on-demand by the Go side (ffmpeg) and
    # persisted here for cross-instance/cache-miss reuse. Both nullable/additive
    # (migration 0030): a NULL proxy means "not generated yet" — the caller
    # falls back to the original. See D5 in the video-editor plan.
    proxy_bytes: Mapped[bytes | None] = mapped_column(LargeBinary(), nullable=True)
    proxy_mime: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_media_items_clip_id", "clip_id"),
        Index("ix_media_items_type", "type"),
        Index("ix_media_items_created_at", "created_at"),
        Index("ix_media_items_pipeline_run_id", "pipeline_run_id"),
        Index("ix_media_items_scene_id", "scene_id"),
        Index("ix_media_items_name", "name"),
        Index("ix_media_items_pipeline_scene_type", "pipeline_run_id", "scene_id", "type"),
        # The library list access pattern: WHERE user_id=? ORDER BY created_at DESC.
        # Matching the index order to the sort lets Postgres serve the page
        # without a separate sort step. Created in migration 0016.
        Index(
            "ix_media_items_user_created_desc",
            "user_id",
            created_at.desc(),
        ),
        # Favourites filter: WHERE user_id=? AND is_favourite=?. Created in 0016.
        Index("ix_media_items_user_favourite", "user_id", "is_favourite"),
    )


class Series(Base):
    __tablename__ = "series"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    concept: Mapped[str] = mapped_column(Text, default="")
    # The pipeline template every episode of this show runs (0036). Plain text,
    # not an FK: templates live in files as often as in the DB.
    template_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Durable show rules the reviewer must respect, newest last:
    # [{"id","text","created_at","source":"user"|"auto"}]. The concept text
    # stays in ``concept`` — there is no free-text bible.
    memories: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    # Per-checkpoint input wiring:
    # {"<checkpoint_id>": [{"source":"media","media_id":…}
    #                      | {"source":"cast","character_id":…}
    #                      | {"source":"episode:last_frame"}]}
    slot_map: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    # Free parameter bag applied to every episode run.
    parameters: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    # The per-series format brief (0041): the only place the show's genre and
    # style live. Crew agents read it; the engine carries none of its own.
    format_brief: Mapped[str] = mapped_column(Text, nullable=False, default="")
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Character(Base):
    __tablename__ = "characters"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    series_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("series.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    voice: Mapped[str] = mapped_column(Text, default="")
    # The cast sheet holds more than people: character | place | prop (0036).
    kind: Mapped[str] = mapped_column(Text, nullable=False, default="character")
    # Identity anchors — the details that must survive every regeneration.
    anchors: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    voice_media_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("media_items.id", ondelete="SET NULL"),
        nullable=True,
    )
    reference_image_media_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("media_items.id", ondelete="SET NULL"),
        nullable=True,
    )
    generator_profile_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("generator_profiles.id", ondelete="SET NULL"),
        nullable=True,
    )
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_characters_series_id", "series_id"),
    )


class GeneratorProfile(Base):
    """A versioned image/video generator definition (base model + adapters + params).

    A ``slug`` groups versions; ``(slug, version)`` is unique. A slug may hold at
    most one ``draft`` at a time, plus any number of ``published`` (frozen)
    versions. Publishing freezes a row; drafts are the only mutable/deletable
    rows. Characters reference a profile via ``generator_profile_id``.
    """

    __tablename__ = "generator_profiles"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, server_default=func.gen_random_uuid()
    )
    slug: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="draft", server_default="draft")
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    media_type: Mapped[str] = mapped_column(Text, nullable=False, default="image", server_default="image")
    spec: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("slug", "version", name="uq_generator_profiles_slug_version"),
        CheckConstraint(
            "status IN ('draft','published')",
            name="generator_profiles_status_valid",
        ),
        Index("ix_generator_profiles_slug_version", "slug", "version", unique=True),
        Index("ix_generator_profiles_status", "status"),
    )


class PuppetPosePreset(Base):
    """A reusable Puppet pose owned by one user."""

    __tablename__ = "puppet_pose_presets"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, server_default=func.gen_random_uuid()
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_hint: Mapped[str] = mapped_column(Text, nullable=False)
    config: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_puppet_pose_presets_user_name"),
        Index("ix_puppet_pose_presets_user_id", "user_id"),
    )


class UserSetting(Base):
    """Per-user preference blob (one row per user, arbitrary JSON object).

    Additive and schema-free on purpose: sections (e.g. ``reviewer``) are
    top-level keys inside ``settings`` so new features can persist their own
    defaults without a migration. Writers replace the whole object (PUT) or
    merge top-level keys (PATCH); a missing row reads as ``{}``.
    """

    __tablename__ = "user_settings"

    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    settings: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Episode(Base):
    __tablename__ = "episodes"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    series_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("series.id", ondelete="CASCADE"),
        nullable=False,
    )
    episode_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(Text, default="")
    synopsis: Mapped[str] = mapped_column(Text, default="")
    prev_episode_summary: Mapped[str] = mapped_column(Text, default="")
    # The ledger of what actually ran (0036). run_id/idea_id/clip_id are plain
    # text: a run is minted by the backend, an idea/clip may be deleted, and an
    # episode must outlive both.
    status: Mapped[str] = mapped_column(Text, nullable=False, default="draft")
    run_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    idea_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    clip_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    storyline: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    last_frame_media_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("media_items.id", ondelete="SET NULL"),
        nullable=True,
    )
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_episodes_series_id", "series_id"),
    )


class PipelineRunSnapshot(Base):
    """Persisted snapshot of a pipeline run so runs survive a backend restart.

    The full run state is serialised into the JSONB ``snapshot`` column by the
    Go backend; ``status`` is duplicated as a top-level column purely so the
    backend's rehydration policy can be applied without unmarshalling every
    snapshot.
    """

    __tablename__ = "pipeline_run_snapshots"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    snapshot: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_pipeline_run_snapshots_user_id", "user_id"),
        Index("ix_pipeline_run_snapshots_status", "status"),
    )


class DatasetTemplate(Base):
    """User-editable template for collage-based dataset generation.

    Stores all settings for collage generation, splitting, upscaling, and captioning.
    System templates have user_id=NULL; user templates are owned by a specific user.
    At most one template can have is_default=TRUE.
    """

    __tablename__ = "dataset_templates"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, server_default=func.gen_random_uuid()
    )
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    collage_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    collage_model: Mapped[str] = mapped_column(
        Text, nullable=False, default="openai:gpt-image@2", server_default="openai:gpt-image@2"
    )
    collage_width: Mapped[int] = mapped_column(Integer, nullable=False, default=3840)
    collage_height: Mapped[int] = mapped_column(Integer, nullable=False, default=2160)
    collage_quality: Mapped[str | None] = mapped_column(Text, default="high")
    split_grid_x: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    split_grid_y: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    upscale_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="TRUE"
    )
    upscale_model: Mapped[str | None] = mapped_column(Text, default="prunaai:p-image@upscale")
    target_megapixels: Mapped[int | None] = mapped_column(Integer, default=4)
    upscale_enhance_details: Mapped[bool | None] = mapped_column(Boolean, default=False)
    upscale_realism: Mapped[bool | None] = mapped_column(Boolean, default=False)
    caption_vision_model: Mapped[str | None] = mapped_column(
        Text, default="google/gemini-2.5-flash"
    )
    caption_format: Mapped[str] = mapped_column(
        Text, nullable=False, default="{{trigger_token}}, {{description}}",
        server_default="{{trigger_token}}, {{description}}"
    )
    model_target: Mapped[str] = mapped_column(
        Text, nullable=False, default="sdxl", server_default="sdxl"
    )
    # Multi-stage collage recipe (NULL => legacy single-prompt mode). Each element
    # is a CollageStage dict (label/prompt/width/height/grid_x/grid_y/inset_pct/
    # reference_policy). See migration 0022.
    collage_stages: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    # Seed/avatar reference media id chained forward for identity consistency.
    seed_reference_media_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_default: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="FALSE"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_dataset_templates_user_id", "user_id"),
        Index(
            "ix_dataset_templates_is_default",
            "is_default",
            postgresql_where=text("is_default = true"),
        ),
    )


class ClipstyleRenderBundle(Base):
    """A frozen render bundle of an approved clipstyle package version (migration 0038).

    Append-only: the bridge inserts one row per (package version, runtime image); the database
    trigger refuses UPDATE and DELETE. The sha256 format CHECK lives in the migration only (sqlite
    test engines cannot parse it); the API validates the same pattern."""

    __tablename__ = "clipstyle_render_bundles"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    template_id: Mapped[str] = mapped_column(Text, ForeignKey("render_templates.id", ondelete="RESTRICT"), nullable=False)
    bundle_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    media_id: Mapped[str] = mapped_column(Text, nullable=False)
    image_ref: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("template_id", "image_ref", name="ux_clipstyle_render_bundles_template_image"),
    )


class ClipstyleAsset(Base):
    """A brand asset frozen with an approved clipstyle package version (migration 0039).

    Append-only (database trigger); one row per (version, label), inserted in the approval's own
    transaction. The label/sha/mime CHECKs live in the migration only (sqlite test engines)."""

    __tablename__ = "clipstyle_assets"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    template_id: Mapped[str] = mapped_column(Text, ForeignKey("render_templates.id", ondelete="RESTRICT"), nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(Text, nullable=False)
    media_id: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    mime: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("template_id", "label", name="ux_clipstyle_assets_template_label"),)


class ChatThread(Base):
    """One operator-chat conversation (migration 0042).

    ``transcript`` is the list of exchanges the operator resumes from; the visible
    log is ``chat_messages``. ``provider``/``model`` are the user's choice for this
    thread (empty = the operator default), ``series_id`` the show it works on (no FK:
    deleting a show must not delete the conversation). ``cost_usd`` is only ever grown
    by an atomic increment.
    """

    __tablename__ = "chat_threads"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    provider: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    model: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    series_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    # The JSONB server defaults ('[]' / '{}') live in the migration only: sqlite test
    # engines cannot parse the ::jsonb cast, and the ORM always sends the Python default.
    transcript: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    known_media: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    # The optional tool groups its agent has loaded (migration 0048); never "core".
    tool_groups: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    # Migration 0050: a routine's run left something the owner has not opened; the routine that owns
    # the thread (no FK: the store clears it when the routine is deleted).
    unread: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())
    routine_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    cost_usd: Mapped[float] = mapped_column(
        Numeric(12, 6, asdecimal=False), nullable=False, default=0, server_default="0"
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, default="idle", server_default="idle")
    # Migration 0056: the last line a list row shows (role, kind, a one-line preview; never a tool, run
    # or node message) and the newest picture a production of the chat made (no FK).
    last_text: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    last_role: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    last_kind: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    thumb_media_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Migration 0057: the Telegram ids this chat sends to (chosen from the user's telegram_recipients).
    telegram_targets: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now, server_default=func.now()
    )

    # Mirrors 0042 as 0043 amends it (an autogenerate that "fixes" a drift here would
    # rewrite production indexes).
    __table_args__ = (
        CheckConstraint("status IN ('idle', 'working')", name="ck_chat_threads_status"),
        Index("ix_chat_threads_user_updated", "user_id", "updated_at"),
    )


class ChatMessage(Base):
    """One visible message of a thread. ``seq`` is assigned by the store (max + 1) and
    unique per thread, so a client resumes with ``after_seq``. ``id`` may be minted by
    the caller so a retried POST is idempotent."""

    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    thread_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False, default="text", server_default="text")
    text: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("thread_id", "seq", name="ux_chat_messages_thread_seq"),
        CheckConstraint("role IN ('user', 'operator')", name="ck_chat_messages_role"),
        CheckConstraint(
            "kind IN ('text', 'tool', 'approval', 'run', 'media', 'error', 'node', 'event')",
            name="ck_chat_messages_kind",
        ),
    )


class ChatApproval(Base):
    """A spend the user must approve with a button (migration 0042).

    ``pending`` until the button is pressed, which mints a token in the browser; only
    its sha256 is stored (``token_sha256``). ``consume`` turns ``approved`` into
    ``used`` exactly once, for the thread, action and subject it was approved for.
    ``message_id`` links the chat message that shows the buttons (plain id, no FK).
    """

    __tablename__ = "chat_approvals"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    thread_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False
    )
    message_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    subject: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    amount_usd: Mapped[float] = mapped_column(
        Numeric(12, 6, asdecimal=False), nullable=False, default=0, server_default="0"
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    breakdown: Mapped[dict | list] = mapped_column(JSONB, nullable=False, default=dict)
    # Migration 0057: the spend categories ticked when the card was pressed (null: the press had none).
    choices: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending", server_default="pending")
    token_sha256: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "action IN ('run.start', 'run.continue', 'image.generate', 'clip.render', "
            "'plan.approve', 'frames.approve', 'graph.extend', 'sourcing.run', 'production.budget', 'playbook.save', "
            "'routine.save', 'routine.delete', "
            "'clipstyle.build', 'clipstyle.edit', 'clipstyle.save', 'clipstyle.publish', "
            "'scene.build', 'scene.render', 'routine.budget', 'telegram.targets')",
            name="ck_chat_approvals_action",
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'used', 'declined', 'expired')",
            name="ck_chat_approvals_status",
        ),
        CheckConstraint("amount_usd >= 0", name="ck_chat_approvals_amount"),
        Index("ix_chat_approvals_thread", "thread_id"),
        # One hash backs one approval per thread (NULL while pending, and NULLs are
        # distinct), so a token can never be ambiguous between two spends.
        Index("ux_chat_approvals_thread_token", "thread_id", "token_sha256", unique=True),
    )


class ChatProduction(Base):
    """A durable work item of a chat thread (migration 0045): the approved generation
    budget, the assistant's own cost cap, a log, the artifacts and the render watches a
    wake-up resumes from. At most one production per thread is ``open``.

    Amounts are raw provider USD. ``budget_usd`` / ``agent_*_usd`` only ever move by SQL
    increments, and ``budget_version`` counts the approved budget cards. ``wake_seq`` is
    bumped by whatever wakes the agent (a finished render) and ``acked_seq`` is the last
    one it handled, so ``wake_seq > acked_seq`` means a wake-up is owed.
    """

    __tablename__ = "chat_productions"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    thread_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    goal: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    playbook_slug: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="open", server_default="open")
    budget_usd: Mapped[float] = mapped_column(
        Numeric(12, 6, asdecimal=False), nullable=False, default=0, server_default="0"
    )
    budget_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    agent_cap_usd: Mapped[float] = mapped_column(
        Numeric(12, 6, asdecimal=False), nullable=False, default=0, server_default="0"
    )
    agent_spent_usd: Mapped[float] = mapped_column(
        Numeric(12, 6, asdecimal=False), nullable=False, default=0, server_default="0"
    )
    # JSONB server defaults live in the migration only (see ChatThread.transcript).
    log: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    artifacts: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=lambda: {"media_ids": [], "clip_ids": []}
    )
    watches: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    # Migration 0057: a routine budget's end and the spend categories its owner ticked (null: not a routine budget).
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    allowed: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    wake_seq: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    acked_seq: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    wake_reason: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    outcome: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now, server_default=func.now()
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Mirrors 0045 (an autogenerate that "fixes" a drift here would rewrite production indexes).
    __table_args__ = (
        CheckConstraint("status IN ('open', 'closed')", name="ck_chat_productions_status"),
        CheckConstraint(
            "budget_usd >= 0 AND agent_cap_usd >= 0 AND agent_spent_usd >= 0", name="ck_chat_productions_amounts"
        ),
        CheckConstraint("acked_seq <= wake_seq", name="ck_chat_productions_ack"),
        Index(
            "uq_chat_productions_open_thread",
            "thread_id",
            unique=True,
            postgresql_where=text("status = 'open'"),
            sqlite_where=text("status = 'open'"),
        ),
        Index("ix_chat_productions_user_status", "user_id", "status"),
        Index("ix_chat_productions_thread_closed", "thread_id", "closed_at"),
    )


class Playbook(Base):
    """A user's own copy or edit of a playbook, the Markdown how-to the chat agent follows
    (migration 0046). The shipped playbooks are files in the backend; a row here overrides
    the shipped file of the same slug for its owner. ``version`` counts the saves and moves
    only in the one guarded UPDATE of ``stores/playbooks.py``; ``based_on_shipped_version`` is
    the shipped version a copy started from, so a newer shipped file can be flagged.
    """

    __tablename__ = "playbooks"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    slug: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    body: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    based_on_shipped_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active", server_default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now, server_default=func.now()
    )

    # Mirrors 0046 (an autogenerate that "fixes" a drift here would rewrite production constraints).
    __table_args__ = (
        UniqueConstraint("user_id", "slug", name="uq_playbooks_user_slug"),
        CheckConstraint("status IN ('active', 'archived')", name="ck_playbooks_status"),
        CheckConstraint("version >= 1", name="ck_playbooks_version"),
    )


class VideoAnalysis(Base):
    """A long video's analysis, kept 30 days (migration 0049). One row per (user, platform,
    video); a save replaces it and clears ``picks``. Expiry is lazy: no job purges, so
    ``stores/video_analyses.py`` treats an expired row as absent and deletes the caller's
    expired rows on a save."""

    __tablename__ = "video_analyses"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    platform: Mapped[str] = mapped_column(Text, nullable=False)
    video_id: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    channel: Mapped[str] = mapped_column(Text, nullable=False)
    duration_s: Mapped[float] = mapped_column(Float, nullable=False)
    transcript: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    signals: Mapped[dict] = mapped_column(JSONB, nullable=False)
    candidates: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    picks: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # The migration also gives candidates and picks a ``'[]'::jsonb`` server default (sqlite, which the
    # tests build tables on, cannot render it); the model always sets both.
    # Mirrors 0049 (an autogenerate that "fixes" a drift here would rewrite production constraints).
    __table_args__ = (
        UniqueConstraint("user_id", "platform", "video_id", name="uq_video_analyses_user_platform_video"),
        CheckConstraint("platform IN ('youtube')", name="ck_video_analyses_platform"),
    )


class Routine(Base):
    """A scheduled prompt the agent runs on its own (migration 0050). ``next_run_at`` is the only
    schedule the sweeper reads; a claim moves it with a compare-and-set. Three failures in a row
    pause the routine. ``thread_id`` is the chat thread its runs write to (no FK)."""

    __tablename__ = "routines"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    cadence: Mapped[str] = mapped_column(Text, nullable=False)
    weekday: Mapped[int | None] = mapped_column(Integer, nullable=True)
    time_of_day: Mapped[str] = mapped_column(Text, nullable=False)
    time_zone: Mapped[str] = mapped_column(Text, nullable=False)
    state: Mapped[str] = mapped_column(Text, nullable=False, default="active", server_default="active")
    thread_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    consecutive_failures: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_error_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Migration 0056: runs that finished (ok or failed), added to when the outcome is recorded.
    run_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )

    # Mirrors 0050 (an autogenerate that "fixes" a drift here would rewrite production constraints).
    __table_args__ = (
        CheckConstraint("cadence IN ('daily', 'weekly')", name="ck_routines_cadence"),
        CheckConstraint("state IN ('active', 'paused')", name="ck_routines_state"),
        CheckConstraint("last_outcome IS NULL OR last_outcome IN ('ok', 'failed', 'skipped')", name="ck_routines_outcome"),
        Index("ix_routines_state_next_run", "state", "next_run_at"),
    )


class TelegramRecipient(Base):
    """A Telegram chat id the user may send to (migration 0057); at most 20 per user, enforced by the store."""

    __tablename__ = "telegram_recipients"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    telegram_id: Mapped[str] = mapped_column(Text, nullable=False)
    username: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )

    __table_args__ = (UniqueConstraint("user_id", "telegram_id", name="uq_telegram_recipients_user_tid"),)


SCENE_VIDEO_STATUSES = ("draft", "voiced", "building", "built", "rendering", "ready", "failed")


class SceneVideo(Base):
    """One code-made 3D explainer video the chat agent is making (migration 0052). The backend reads
    and patches the row as the video moves from narration to build to render. ``thread_id`` and the
    media ids are plain text (no FK)."""

    __tablename__ = "scene_videos"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    thread_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    style_ref: Mapped[str] = mapped_column(
        Text, nullable=False, default="sceneStarter@1", server_default="sceneStarter@1"
    )
    title: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    status: Mapped[str] = mapped_column(Text, nullable=False, default="draft", server_default="draft")
    files: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    files_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_report: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    bundle: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    narration_media_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    voice_timeline: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    voice_takes: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    pictures: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    plan: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    final_media_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    session_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    woken_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now, server_default=func.now()
    )

    # Mirrors 0052 (an autogenerate that "fixes" a drift here would rewrite production constraints).
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'voiced', 'building', 'built', 'rendering', 'ready', 'failed')",
            name="ck_scene_videos_status",
        ),
        Index("ix_scene_videos_user_created", "user_id", "created_at"),
    )


class SceneStyleExample(Base):
    """The shot plan of a rendered scene video, kept as an example on its style (migration 0054).
    One row per video; the store keeps the newest 20 per (user, style). Mirrors 0054."""

    __tablename__ = "scene_style_examples"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(Text, nullable=False)
    style_id: Mapped[str] = mapped_column(Text, nullable=False)
    style_ref: Mapped[str] = mapped_column(Text, nullable=False)
    video_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("scene_videos.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    title: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    topic: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    plan: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now, server_default=func.now()
    )

    __table_args__ = (Index("ix_scene_style_examples_user_style_updated", "user_id", "style_id", "updated_at"),)


class StyleNote(Base):
    """A short taste note on a scene style (migration 0058); at most 15 per (user, style), enforced by the store."""

    __tablename__ = "style_notes"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    style_id: Mapped[str] = mapped_column(Text, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )

    __table_args__ = (Index("ix_style_notes_user_style", "user_id", "style_id"),)


class SceneReview(Base):
    """A kept review of one render of a scene video (migration 0058); at most 3 per video, one per render."""

    __tablename__ = "scene_reviews"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    video_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("scene_videos.id", ondelete="CASCADE"), nullable=False
    )
    media_id: Mapped[str] = mapped_column(Text, nullable=False)
    verdict: Mapped[str] = mapped_column(Text, nullable=False)
    findings: Mapped[list] = mapped_column(JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb"))
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )

    # Mirrors 0058.
    __table_args__ = (
        CheckConstraint("verdict IN ('ready', 'fix')", name="ck_scene_reviews_verdict"),
        UniqueConstraint("video_id", "media_id", name="uq_scene_reviews_video_media"),
    )


class RoutineSpendDay(Base):
    """What a user's routines have spent on one local day (migration 0050); the daily budget's counter."""

    __tablename__ = "routine_spend_days"

    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    spent_usd: Mapped[Decimal] = mapped_column(
        Numeric(10, 4), nullable=False, default=Decimal(0), server_default="0"
    )


class PlaybookVersion(Base):
    """One save of a playbook (migration 0046): append-only, never updated or deleted by hand.
    Deleting the playbook, or its owner, takes its history with it."""

    __tablename__ = "playbook_versions"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    playbook_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("playbooks.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    note: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    author: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("playbook_id", "version", name="uq_playbook_versions_playbook_version"),
        CheckConstraint("author IN ('user', 'agent')", name="ck_playbook_versions_author"),
        CheckConstraint("version >= 1", name="ck_playbook_versions_version"),
    )
