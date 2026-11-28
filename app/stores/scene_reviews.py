"""Scene reviews: the reviews of a scene video's renders that were kept (migration 0058).

Every function is scoped by ``user_id`` (another user's video is simply not found). One review per
(video, render); at most ``SCENE_REVIEW_LIMIT`` per video, enforced under the user's row lock so two
reviews cannot both take the last place. A render that is already kept returns its row, before the cap.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import SceneReview
from ..schemas import SCENE_REVIEW_LIMIT, SceneReviewIn
from .chat import ChatError
from .credits import _lock_user_row
from .scene_videos import SceneVideoError, get as get_video


async def list_for_video(session: AsyncSession, user_id: str, video_id: str) -> list[SceneReview]:
    if await get_video(session, user_id, video_id) is None:
        raise SceneVideoError(404, "scene_video_not_found")
    query = (
        select(SceneReview)
        .where(SceneReview.user_id == user_id, SceneReview.video_id == video_id)
        .order_by(SceneReview.created_at, SceneReview.id)
    )
    return list((await session.execute(query)).scalars())


async def keep(session: AsyncSession, user_id: str, video_id: str, payload: SceneReviewIn) -> tuple[SceneReview, bool]:
    """The review and whether it is new (False: the render was already kept, its row is returned unchanged)."""
    await _lock_user_row(session, user_id)
    rows = await list_for_video(session, user_id, video_id)
    kept = next((r for r in rows if r.media_id == payload.media_id), None)
    if kept is not None:  # nothing written; the request's session ends, releasing the lock
        return kept, False
    if len(rows) >= SCENE_REVIEW_LIMIT:
        await session.rollback()
        raise ChatError(409, "scene_review_limit")
    row = SceneReview(
        id=str(uuid.uuid4()),
        user_id=user_id,
        video_id=video_id,
        media_id=payload.media_id,
        verdict=payload.verdict,
        findings=[f.model_dump() for f in payload.findings],
        summary=payload.summary,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row, True
