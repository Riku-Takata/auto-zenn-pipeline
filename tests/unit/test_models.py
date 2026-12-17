import json
import subprocess
import sys
from pathlib import Path

from auto_zenn_pipeline import models
from auto_zenn_pipeline.models import (
    ArticleDraft,
    Candidate,
    CandidateList,
    SourceBundle,
    SourceItem,
    export_json_schemas,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_models_removed_and_kept() -> None:
    # AC-7
    removed = [
        "ChatMessage",
        "ChatHistory",
        "Commit",
        "GitContext",
        "AdrOption",
        "AdrDecision",
        "AiSteering",
        "AdrExtraction",
        "Adr",
    ]
    for name in removed:
        assert not hasattr(models, name)

    assert ArticleDraft is not None
    assert SourceItem is not None
    assert SourceBundle is not None
    assert Candidate is not None
    assert CandidateList is not None
    assert callable(export_json_schemas)


def test_article_draft_accepts_empty() -> None:
    ArticleDraft.model_validate(
        {"title": "", "emoji": "", "topics": [], "slug": "", "body": ""}
    )


def test_export_keys() -> None:
    # AC-8
    assert set(export_json_schemas()) == {
        "source_bundle.schema.json",
        "candidates.schema.json",
    }


def test_export_values_match_model_schema() -> None:
    # AC-8
    out = export_json_schemas()
    for name, m in (
        ("source_bundle.schema.json", SourceBundle),
        ("candidates.schema.json", CandidateList),
    ):
        expected = (
            json.dumps(m.model_json_schema(), ensure_ascii=False, indent=2) + "\n"
        )
        assert out[name] == expected


def _assert_schemas_match() -> None:
    schemas = REPO_ROOT / "schemas"
    expected = export_json_schemas()
    assert sorted(p.name for p in schemas.iterdir()) == sorted(expected)
    for name, value in expected.items():
        assert (schemas / name).read_text(encoding="utf-8") == value


def test_committed_schemas_match() -> None:
    _assert_schemas_match()


def test_export_script_from_repo_root() -> None:
    r = subprocess.run(
        [sys.executable, "scripts/export_schemas.py"], cwd=REPO_ROOT, check=False
    )
    assert r.returncode == 0
    _assert_schemas_match()


def test_export_script_from_other_cwd(tmp_path: Path) -> None:
    script = REPO_ROOT / "scripts" / "export_schemas.py"
    r = subprocess.run([sys.executable, str(script)], cwd=tmp_path, check=False)
    assert r.returncode == 0
    assert not (tmp_path / "schemas").exists()
    _assert_schemas_match()
