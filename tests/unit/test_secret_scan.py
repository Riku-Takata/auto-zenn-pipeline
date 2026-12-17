"""Unit tests for secret scanning."""

import re
from dataclasses import FrozenInstanceError, fields, is_dataclass

import pytest

from auto_zenn_pipeline import secret_scan
from auto_zenn_pipeline.secret_scan import PATTERNS, SecretPattern


def test_public_api() -> None:
    # AC-16
    assert not hasattr(secret_scan, "scan")
    assert is_dataclass(SecretPattern)
    field_names = [f.name for f in fields(SecretPattern)]
    assert field_names == ["name", "regex"]

    pattern = SecretPattern("test", re.compile("test"))
    with pytest.raises(FrozenInstanceError):
        pattern.name = "other"  # type: ignore[misc]

    assert isinstance(PATTERNS, tuple)
    for p in PATTERNS:
        assert isinstance(p, SecretPattern)
        assert isinstance(p.regex, re.Pattern)


def test_pattern_names_order() -> None:
    assert [p.name for p in PATTERNS] == [
        "anthropic_api_key",
        "openai_api_key",
        "aws_access_key_id",
        "github_token",
        "github_token",
        "slack_token",
        "google_api_key",
        "private_key",
    ]
