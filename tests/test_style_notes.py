"""Style notes: the add/list/delete routes, the 15-per-style cap, the duplicate check (migration 0058)."""
from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.db import get_session
from app.fastapi_app import create_fastapi_app
from app.models import StyleNote
from tests.test_chat import SECRET, USER_A, USER_B, Env, _create_tables, _h


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("INTERNAL_API_SECRET", SECRET)
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'notes.db'}", poolclass=NullPool)

    async def create() -> None:
        await _create_tables(engine)
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: StyleNote.__table__.create(c))

    asyncio.run(create())
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def _session():
        async with factory() as session:
            yield session

    app = create_fastapi_app()
    app.dependency_overrides[get_session] = _session
    with TestClient(app) as client:
        yield Env(client, factory)
    asyncio.run(engine.dispose())


def _url(user: str = USER_A, note_id: str = "") -> str:
    return f"/v1/users/{user}/style-notes" + (f"/{note_id}" if note_id else "")


def _add(env, text: str, style: str = "s1", user: str = USER_A):
    return env.client.post(_url(user), json={"style_id": style, "text": text}, headers=_h(user))


def _list(env, style: str = "s1", user: str = USER_A):
    return env.client.get(_url(user), params={"style_id": style}, headers=_h(user)).json()


def test_add_and_list_oldest_first(env):
    first = _add(env, "Bigger captions")
    assert first.status_code == 201, first.text
    assert set(first.json()) == {"id", "style_id", "text", "created_at"}
    _add(env, "Slower cuts")
    assert [n["text"] for n in _list(env)] == ["Bigger captions", "Slower cuts"]


def test_fifteen_notes_per_style_at_most(env):
    for n in range(15):
        assert _add(env, f"note {n}").status_code == 201
    r = _add(env, "one too many")
    assert r.status_code == 409 and r.json()["detail"] == "style_note_limit"
    assert _add(env, "fine here", style="s2").status_code == 201


def test_duplicate_text_is_refused(env):
    assert _add(env, "Bigger captions").status_code == 201
    r = _add(env, " bigger captions ")
    assert r.status_code == 409 and r.json()["detail"] == "style_note_duplicate"
    assert len(_list(env)) == 1


def test_text_length(env):
    assert _add(env, "").status_code == 422
    assert _add(env, "x" * 201).status_code == 422
    assert _add(env, "x" * 200).status_code == 201


def test_delete_removes_one(env):
    note = _add(env, "a").json()
    assert env.client.delete(_url(note_id=note["id"]), headers=_h()).status_code == 204
    assert _list(env) == []


def test_another_users_notes_are_never_listed_or_deleted(env):
    note = _add(env, "mine", user=USER_B).json()
    assert _list(env) == []
    assert env.client.delete(_url(note_id=note["id"]), headers=_h()).status_code == 404
    assert env.client.delete(_url(note_id="not-a-uuid"), headers=_h()).status_code == 404
    assert len(_list(env, user=USER_B)) == 1
