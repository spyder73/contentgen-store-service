"""Style notes: short taste notes on a scene style, kept per (user, style) (migration 0058).

Every function is scoped by ``user_id``. At most ``STYLE_NOTE_LIMIT`` per style, enforced under the user's row lock
so two adds cannot both take the last place; a note that repeats another (ignoring case and outer spaces) is refused.
"""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import StyleNote
from ..schemas import STYLE_NOTE_LIMIT, StyleNoteIn
from .chat import ChatError
from .credits import _lock_user_row


def _same(text: str) -> str:
    return " ".join(text.split()).casefold()


async def list_for_style(session: AsyncSession, user_id: str, style_id: str) -> list[StyleNote]:
    query = (
        select(StyleNote)
        .where(StyleNote.user_id == user_id, StyleNote.style_id == style_id)
        .order_by(StyleNote.created_at, StyleNote.id)
    )
    return list((await session.execute(query)).scalars())


async def add(session: AsyncSession, user_id: str, payload: StyleNoteIn) -> StyleNote:
    await _lock_user_row(session, user_id)
    rows = await list_for_style(session, user_id, payload.style_id)
    if len(rows) >= STYLE_NOTE_LIMIT:
        await session.rollback()
        raise ChatError(409, "style_note_limit")
    if any(_same(r.text) == _same(payload.text) for r in rows):
        await session.rollback()
        raise ChatError(409, "style_note_duplicate")
    row = StyleNote(id=str(uuid.uuid4()), user_id=user_id, style_id=payload.style_id, text=payload.text.strip())
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


async def delete_one(session: AsyncSession, user_id: str, note_id: str) -> bool:
    try:
        uuid.UUID(note_id)
    except ValueError:
        return False
    removed = await session.execute(delete(StyleNote).where(StyleNote.user_id == user_id, StyleNote.id == note_id))
    if removed.rowcount == 0:
        await session.rollback()
        return False
    await session.commit()
    return True
