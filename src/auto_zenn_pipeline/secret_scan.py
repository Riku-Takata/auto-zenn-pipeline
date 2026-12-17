"""Known secret patterns used by the gate."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SecretPattern:
    name: str
    regex: re.Pattern[str]


PATTERNS: tuple[SecretPattern, ...] = (
    SecretPattern("anthropic_api_key", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    SecretPattern("openai_api_key", re.compile(r"sk-(proj-)?[A-Za-z0-9_-]{20,}")),
    SecretPattern("aws_access_key_id", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    SecretPattern(
        "github_token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")
    ),
    SecretPattern("github_token", re.compile(r"github_pat_[A-Za-z0-9_]{22,}")),
    SecretPattern("slack_token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    SecretPattern("google_api_key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    SecretPattern("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)
