"""Kept scene reviews: keep, list, the same-render shortcut, the 3-per-video cap, owner scope (migration 0058)."""
from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.schema import CreateTable

from app.db import get_session
from app.fastapi_app import create_fastapi_app
from app.models import ClipPrompt, MediaItem, RenderTemplate, SceneReview, SceneVideo
from tests.test_chat import SECRET, USER_A, USER_B, Env, _create_tables, _h


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("INTERNAL_API_SECRET", SECRET)
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'reviews.db'}", poolclass=NullPool)

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_conn, _record):  # pragma: no cover - trivial
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async def create() -> None:
        await _create_tables(engine)
        async with engine.begin() as conn:
            for table in (RenderTemplate, ClipPrompt, MediaItem):
                ddl = str(CreateTable(table.__table__).compile(dialect=conn.dialect))
                await conn.exec_driver_sql(ddl.replace("'{}'::jsonb", "'{}'"))
            await conn.run_sync(lambda c: SceneVideo.__table__.create(c))
            ddl = str(CreateTable(SceneReview.__table__).compile(dialect=conn.dialect))
            await conn.exec_driver_sql(ddl.replace("'[]'::jsonb", "'[]'"))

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


def _video(env: Env, user: str = USER_A) -> str:
    r = env.client.post(f"/v1/users/{user}/scene-videos", json={}, headers=_h(user))
    assert r.status_code == 200, r.text
    return r.json()["id"]


FINDING = {"start": 1.0, "end": 2.5, "item": "caption", "severity": "must", "what": "Cut off", "fix": "Shorten"}


def _body(media: str = "m1", **over) -> dict:
    return {"media_id": media, "verdict": "fix", "findings": [FINDING], "summary": "One issue", **over}


def _post(env: Env, vid: str, user: str = USER_A, **kw):
    return env.client.post(f"/v1/users/{user}/scene-videos/{vid}/reviews", json=_body(**kw), headers=_h(user))


def _list(env: Env, vid: str, user: str = USER_A):
    return env.client.get(f"/v1/users/{user}/scene-videos/{vid}/reviews", headers=_h(user))


def test_keep_and_list(env):
    vid = _video(env)
    r = _post(env, vid)
    assert r.status_code == 201, r.text
    row = r.json()
    assert set(row) == {"id", "video_id", "media_id", "verdict", "findings", "summary", "created_at"}
    assert row["video_id"] == vid and row["findings"] == [FINDING]
    _post(env, vid, media="m2", verdict="ready", findings=[])
    assert [x["media_id"] for x in _list(env, vid).json()] == ["m1", "m2"]


def test_the_same_render_returns_the_kept_review(env):
    vid = _video(env)
    first = _post(env, vid).json()
    again = _post(env, vid, verdict="ready", findings=[], summary="changed")
    assert again.status_code == 200 and again.json() == first
    assert len(_list(env, vid).json()) == 1


def test_three_reviews_per_video_at_most(env):
    vid = _video(env)
    for n in range(3):
        assert _post(env, vid, media=f"m{n}").status_code == 201
    r = _post(env, vid, media="m9")
    assert r.status_code == 409 and r.json()["detail"] == "scene_review_limit"
    assert _post(env, vid, media="m1").status_code == 200  # a kept render still answers at the cap


def test_findings_and_verdict_validated(env):
    vid = _video(env)
    assert _post(env, vid, verdict="maybe").status_code == 422
    assert _post(env, vid, findings=[FINDING] * 11).status_code == 422
    assert _post(env, vid, findings=[{**FINDING, "severity": "nice"}]).status_code == 422
    assert _post(env, vid, findings=[FINDING] * 10).status_code == 201


def test_another_users_video_is_404(env):
    vid = _video(env)
    r = _post(env, vid, user=USER_B)
    assert r.status_code == 404 and r.json()["detail"] == "scene_video_not_found"
    assert _list(env, vid, user=USER_B).status_code == 404
    assert _post(env, "not-a-uuid").status_code == 404


def test_reviews_go_with_their_video(env):
    vid = _video(env)
    _post(env, vid)

    async def drop() -> int:
        async with env.factory() as s:
            await s.delete(await s.get(SceneVideo, vid))
            await s.commit()
            return (await s.execute(select(func.count()).select_from(SceneReview))).scalar_one()

    assert asyncio.run(drop()) == 0
