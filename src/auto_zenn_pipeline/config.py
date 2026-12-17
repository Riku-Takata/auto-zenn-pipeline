"""Configuration loading and validation."""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from auto_zenn_pipeline.errors import ConfigError


@dataclass(frozen=True)
class PrivacyConfig:
    exclude_repos: tuple[str, ...] = ()
    deny_terms: tuple[str, ...] = ()


@dataclass(frozen=True, init=False)
class ModelsConfig:
    article_writing: str
    evaluation: str

    def __init__(
        self, article_writing: str, evaluation: str, **_legacy: object
    ) -> None:
        # Older callers also pass keys removed in T-030; accept and drop them.
        object.__setattr__(self, "article_writing", article_writing)
        object.__setattr__(self, "evaluation", evaluation)


@dataclass(frozen=True, init=False)
class LimitsConfig:
    max_output_tokens_article: int

    def __init__(self, max_output_tokens_article: int, **_legacy: object) -> None:
        # Older callers also pass keys removed in T-030; accept and drop them.
        object.__setattr__(self, "max_output_tokens_article", max_output_tokens_article)


@dataclass(frozen=True)
class Config:
    models: ModelsConfig
    limits: LimitsConfig
    privacy: PrivacyConfig = field(default_factory=PrivacyConfig)


def _table(data: dict[str, Any], name: str) -> dict[str, Any]:
    val = data.get(name)
    if not isinstance(val, dict):
        raise ConfigError(name)
    return val


def _model_name(table: dict[str, Any], key: str) -> str:
    dotted = f"models.{key}"
    if key not in table:
        raise ConfigError(dotted)
    value: object = table[key]
    if not isinstance(value, str):
        raise ConfigError(dotted)
    if value.strip() == "":
        raise ConfigError(dotted)
    if "latest" in value.lower():
        raise ConfigError(dotted)
    return value


def _positive_int(table: dict[str, Any], key: str) -> int:
    dotted = f"limits.{key}"
    if key not in table:
        raise ConfigError(dotted)
    value: object = table[key]
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(dotted)
    if value <= 0:
        raise ConfigError(dotted)
    return value


def _string_tuple(table: dict[str, Any], key: str) -> tuple[str, ...]:
    dotted = f"privacy.{key}"
    if key not in table:
        return ()
    value: object = table[key]
    if not isinstance(value, list):
        raise ConfigError(dotted)
    for elem in value:
        if not isinstance(elem, str) or elem.strip() == "":
            raise ConfigError(dotted)
    return tuple(value)


def _privacy(data: dict[str, Any]) -> PrivacyConfig:
    if "privacy" not in data:
        return PrivacyConfig()
    val = data.get("privacy")
    if not isinstance(val, dict):
        raise ConfigError("privacy")
    return PrivacyConfig(
        exclude_repos=_string_tuple(val, "exclude_repos"),
        deny_terms=_string_tuple(val, "deny_terms"),
    )


def load_config(path: Path) -> Config:
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise ConfigError(str(path)) from exc

    models_table = _table(data, "models")
    limits_table = _table(data, "limits")

    models = ModelsConfig(
        article_writing=_model_name(models_table, "article_writing"),
        evaluation=_model_name(models_table, "evaluation"),
    )
    limits = LimitsConfig(
        max_output_tokens_article=_positive_int(
            limits_table, "max_output_tokens_article"
        ),
    )
    privacy = _privacy(data)
    return Config(models=models, limits=limits, privacy=privacy)
