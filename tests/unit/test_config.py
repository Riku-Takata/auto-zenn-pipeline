import dataclasses
import re
from dataclasses import FrozenInstanceError, is_dataclass
from pathlib import Path

import pytest

from auto_zenn_pipeline.config import (
    Config,
    LimitsConfig,
    ModelsConfig,
    PrivacyConfig,
    load_config,
)
from auto_zenn_pipeline.errors import ConfigError

REPO_ROOT = Path(__file__).resolve().parents[2]

VALID_TOML = """[models]
article_writing = "claude-sonnet-5-5"
evaluation = "claude-opus-5-5"

[limits]
max_output_tokens_article = 16000
"""


def _write(dest_dir: Path, text: str, filename: str = "pipeline.toml") -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    p = dest_dir / filename
    p.write_text(text, encoding="utf-8")
    return p


def test_repo_pipeline_toml() -> None:
    # AC-12
    expected = Config(
        models=ModelsConfig(
            article_writing="claude-sonnet-5-5",
            evaluation="claude-opus-5-5",
        ),
        limits=LimitsConfig(
            max_output_tokens_article=16000,
        ),
        privacy=PrivacyConfig(exclude_repos=(), deny_terms=()),
    )
    assert load_config(REPO_ROOT / "pipeline.toml") == expected
    assert load_config(Path("pipeline.toml")) == expected


def test_repo_evaluation_comment() -> None:
    # AC-2
    content = (REPO_ROOT / "pipeline.toml").read_text(encoding="utf-8")
    lines = content.splitlines()
    found = False
    for idx, line in enumerate(lines):
        if line.strip().startswith("evaluation ="):
            # check same line after #
            if "#" in line:
                comment = line.split("#", 1)[1]
                if "Phase 2" in comment:
                    found = True
                    break
            # check previous line
            if (
                idx > 0
                and lines[idx - 1].strip().startswith("#")
                and "Phase 2" in lines[idx - 1]
            ):
                found = True
                break
    assert found, "evaluation = line must have a comment containing 'Phase 2'"


def test_dataclasses_frozen() -> None:
    # AC-10
    assert is_dataclass(ModelsConfig)
    assert is_dataclass(LimitsConfig)
    assert is_dataclass(Config)

    assert [f.name for f in dataclasses.fields(ModelsConfig)] == [
        "article_writing",
        "evaluation",
    ]
    assert [f.name for f in dataclasses.fields(LimitsConfig)] == [
        "max_output_tokens_article"
    ]

    models = ModelsConfig(article_writing="b", evaluation="c")
    limits = LimitsConfig(
        max_output_tokens_article=3,
    )
    config = Config(models=models, limits=limits)

    with pytest.raises(FrozenInstanceError):
        models.article_writing = "changed"  # type: ignore[misc]

    with pytest.raises(FrozenInstanceError):
        limits.max_output_tokens_article = 999  # type: ignore[misc]

    with pytest.raises(FrozenInstanceError):
        config.models = models  # type: ignore[misc]


def test_missing_file(tmp_path: Path) -> None:
    # AC-4, AC-5
    p = tmp_path / "nope.toml"
    with pytest.raises(ConfigError) as exc_info:
        load_config(p)
    assert exc_info.value.key == str(p)
    assert isinstance(exc_info.value, ConfigError)


def test_invalid_toml(tmp_path: Path) -> None:
    # AC-6
    p = _write(tmp_path, "[models\n")
    with pytest.raises(ConfigError) as exc_info:
        load_config(p)
    assert exc_info.value.key == str(p)


@pytest.mark.parametrize(
    "table_name,content",
    [
        (
            "models",
            """[limits]
max_output_tokens_article = 16000
""",
        ),
        (
            "limits",
            """[models]
article_writing = "claude-sonnet-5-5"
evaluation = "claude-opus-5-5"
""",
        ),
    ],
)
def test_missing_table(tmp_path: Path, table_name: str, content: str) -> None:
    # AC-7
    p = _write(tmp_path, content)
    with pytest.raises(ConfigError) as exc_info:
        load_config(p)
    assert exc_info.value.key == table_name


@pytest.mark.parametrize(
    "line_to_remove,expected_key",
    [
        ('article_writing = "claude-sonnet-5-5"\n', "models.article_writing"),
        ('evaluation = "claude-opus-5-5"\n', "models.evaluation"),
        ("max_output_tokens_article = 16000\n", "limits.max_output_tokens_article"),
    ],
)
def test_missing_key(tmp_path: Path, line_to_remove: str, expected_key: str) -> None:
    # AC-14
    assert line_to_remove in VALID_TOML
    content = VALID_TOML.replace(line_to_remove, "")
    p = _write(tmp_path, content)
    with pytest.raises(ConfigError) as exc_info:
        load_config(p)
    assert exc_info.value.key == expected_key


@pytest.mark.parametrize(
    "key",
    ["max_output_tokens_article"],
)
@pytest.mark.parametrize(
    "bad_value",
    ['"8000"', "true", "8000.0"],
)
def test_limits_wrong_type(tmp_path: Path, key: str, bad_value: str) -> None:
    # AC-15
    content = re.sub(rf"{key}\s*=.*", f"{key} = {bad_value}", VALID_TOML)
    p = _write(tmp_path, content)
    with pytest.raises(ConfigError) as exc_info:
        load_config(p)
    assert exc_info.value.key == f"limits.{key}"


@pytest.mark.parametrize(
    "key",
    ["article_writing", "evaluation"],
)
@pytest.mark.parametrize(
    "bad_value",
    ["123"],
)
def test_models_wrong_type(tmp_path: Path, key: str, bad_value: str) -> None:
    # AC-15
    content = re.sub(rf"{key}\s*=.*", f"{key} = {bad_value}", VALID_TOML)
    p = _write(tmp_path, content)
    with pytest.raises(ConfigError) as exc_info:
        load_config(p)
    assert exc_info.value.key == f"models.{key}"


@pytest.mark.parametrize(
    "key",
    ["article_writing", "evaluation"],
)
@pytest.mark.parametrize(
    "bad_value",
    ['""', '"   "', '"claude-sonnet-latest"', '"Claude-Sonnet-LATEST"'],
)
def test_models_invalid_name(tmp_path: Path, key: str, bad_value: str) -> None:
    # AC-15
    content = re.sub(rf"{key}\s*=.*", f"{key} = {bad_value}", VALID_TOML)
    p = _write(tmp_path, content)
    with pytest.raises(ConfigError) as exc_info:
        load_config(p)
    assert exc_info.value.key == f"models.{key}"


@pytest.mark.parametrize(
    "key",
    ["max_output_tokens_article"],
)
@pytest.mark.parametrize(
    "bad_value",
    ["0", "-1"],
)
def test_limits_non_positive(tmp_path: Path, key: str, bad_value: str) -> None:
    # AC-15
    content = re.sub(rf"{key}\s*=.*", f"{key} = {bad_value}", VALID_TOML)
    p = _write(tmp_path, content)
    with pytest.raises(ConfigError) as exc_info:
        load_config(p)
    assert exc_info.value.key == f"limits.{key}"


def test_extra_keys_ignored(tmp_path: Path) -> None:
    # AC-13
    extra_toml = """[models]
adr_extraction = "claude-sonnet-5-5"
article_writing = "claude-sonnet-5-5"
evaluation = "claude-opus-5-5"
extra = "x"

[limits]
max_log_chars = 300000
max_output_tokens_adr = 8000
max_output_tokens_article = 16000

[other]
foo = 1
"""
    p_valid = _write(tmp_path / "valid", VALID_TOML)
    p_extra = _write(tmp_path / "extra", extra_toml)
    expected = load_config(p_valid)
    assert load_config(p_extra) == expected


def test_legacy_keyword_arguments_ignored() -> None:
    legacy_models = ModelsConfig(
        adr_extraction="claude-sonnet-5-5",
        article_writing="claude-sonnet-5-5",
        evaluation="claude-opus-5-5",
    )
    models = ModelsConfig(
        article_writing="claude-sonnet-5-5", evaluation="claude-opus-5-5"
    )
    assert legacy_models == models
    assert [f.name for f in dataclasses.fields(legacy_models)] == [
        "article_writing",
        "evaluation",
    ]
    assert not hasattr(legacy_models, "adr_extraction")

    legacy_limits = LimitsConfig(
        max_log_chars=300000,
        max_output_tokens_adr=8000,
        max_output_tokens_article=16000,
    )
    limits = LimitsConfig(max_output_tokens_article=16000)
    assert legacy_limits == limits
    assert [f.name for f in dataclasses.fields(legacy_limits)] == [
        "max_output_tokens_article"
    ]
    assert not hasattr(legacy_limits, "max_log_chars")
