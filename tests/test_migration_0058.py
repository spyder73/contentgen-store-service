"""Migration 0058: style notes and kept scene reviews."""
from __future__ import annotations

import importlib.util
from pathlib import Path

from app.models import SceneReview, StyleNote
from tests.test_chat import _render

PATH = Path(__file__).resolve().parents[1] / "alembic" / "versions" / "0058_scene_review.py"
_spec = importlib.util.spec_from_file_location("migration_0058", PATH)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)


def test_0058_chains_off_0057():
    assert m.revision == "0058" and m.down_revision == "0057"


def test_upgrade_creates_both_tables():
    up = _render(m.upgrade)
    for part in (
        "CREATE TABLE style_notes", "ix_style_notes_user_style", "CREATE TABLE scene_reviews",
        "ck_scene_reviews_verdict", "verdict IN ('ready', 'fix')", "uq_scene_reviews_video_media",
        "REFERENCES scene_videos (id) ON DELETE CASCADE", "REFERENCES users (id) ON DELETE CASCADE",
    ):
        assert part in up, part


def test_downgrade_drops_both():
    down = _render(m.downgrade)
    assert "DROP TABLE scene_reviews" in down and "DROP TABLE style_notes" in down


def test_the_models_mirror_it():
    n = StyleNote.__table__.columns
    assert not n["style_id"].nullable and not n["text"].nullable
    r = SceneReview.__table__.columns
    assert not r["findings"].nullable and not r["summary"].nullable and not r["verdict"].nullable
    uniques = [tuple(c.name for c in u.columns) for u in SceneReview.__table__.constraints
               if u.__class__.__name__ == "UniqueConstraint"]
    assert ("video_id", "media_id") in uniques
