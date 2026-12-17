import inspect
import json
from typing import Any

import pytest

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore[assignment]

from auto_zenn_pipeline import article
from auto_zenn_pipeline.article import render_markdown
from auto_zenn_pipeline.models import ArticleDraft


def _draft(
    *,
    title: str = "T",
    emoji: str = "🧭",
    topics: list[str] | None = None,
    slug: str = "valid-slug-123",
    body: str = "本文",
) -> ArticleDraft:
    return ArticleDraft(
        title=title,
        emoji=emoji,
        topics=["python", "githubactions"] if topics is None else topics,
        slug=slug,
        body=body,
    )


def _parse_frontmatter(out: str) -> dict[str, Any]:
    lines = out.split("\n")
    assert lines[0] == "---"
    second_idx = lines.index("---", 1)
    fm_text = "\n".join(lines[1:second_idx])

    if yaml is not None:
        data: Any = yaml.safe_load(fm_text)
        assert isinstance(data, dict)
        return data

    result: dict[str, Any] = {}
    for line in lines[1:second_idx]:
        if not line:
            continue
        key, val = line.split(": ", 1)
        if key == "published":
            result[key] = val == "true"
        elif key == "type":
            result[key] = json.loads(val) if val.startswith('"') else val
        elif key in ("title", "emoji", "topics"):
            result[key] = json.loads(val)
        else:
            result[key] = val
    return result


def test_public_api_and_constants() -> None:
    assert callable(article.bundle_fallback_slug)
    assert callable(article.choose_bundle_slug)
    assert callable(article.render_markdown)
    assert article.SLUG_PATTERN.pattern == r"^[a-z0-9_-]{12,50}$"
    assert article.SLUG_MAX_LEN == 50


def test_render_returns_str() -> None:
    draft = _draft()
    out = render_markdown(draft)
    assert isinstance(out, str)

    sig = inspect.signature(render_markdown)
    assert len(sig.parameters) == 1


def test_render_exact() -> None:
    draft = ArticleDraft(
        title="T",
        emoji="🧭",
        topics=["python", "githubactions"],
        slug="valid-slug-123",
        body="本文",
    )
    expected = (
        '---\ntitle: "T"\nemoji: "🧭"\ntype: "tech"\ntopics: '
        '["python", "githubactions"]\npublished: true\n---\n\n本文\n'
    )
    assert render_markdown(draft) == expected


def test_render_frontmatter_yaml() -> None:
    draft = _draft(
        title="T",
        emoji="🧭",
        topics=["python", "githubactions"],
    )
    out = render_markdown(draft)
    data = _parse_frontmatter(out)

    assert isinstance(data, dict)
    assert list(data.keys()) == ["title", "emoji", "type", "topics", "published"]
    assert data["title"] == draft.title
    assert data["emoji"] == draft.emoji
    assert data["type"] == "tech"
    assert data["topics"] == draft.topics
    assert data["published"] is True


def test_render_title_roundtrip() -> None:
    title = 'a "q": #x\n2行目'
    draft = _draft(title=title)
    out = render_markdown(draft)
    data = _parse_frontmatter(out)

    assert isinstance(data, dict)
    assert data["title"] == title


@pytest.mark.parametrize("body", ["本文\n\n\n", "本文"])
def test_render_body_trailing_newlines(body: str) -> None:
    draft = _draft(body=body)
    out = render_markdown(draft)

    lines = out.split("\n")
    second_idx = lines.index("---", 1)
    assert lines[second_idx + 1] == ""
    assert lines[second_idx + 2] == "本文"

    assert out.endswith("---\n\n本文\n")
    assert not out.endswith("\n\n")


def test_render_omits_slug() -> None:
    draft = _draft(slug="unique-slug-xyz-999")
    out = render_markdown(draft)
    assert "unique-slug-xyz-999" not in out


def test_article_does_not_import_yaml() -> None:
    src = inspect.getsource(article)
    assert "import yaml" not in src
    assert "from yaml" not in src
