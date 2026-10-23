from auto_zenn_pipeline import publish, runner
from auto_zenn_pipeline.publish import (
    CommandRunner,
    PublishResult,
    article_branch_exists,
    build_sources_json,
    draft_tag_exists,
    publish_article,
)


def test_command_runner_reexported() -> None:
    # AC-1
    assert CommandRunner is runner.CommandRunner
    assert publish.CommandRunner is runner.CommandRunner


def test_public_functions_importable() -> None:
    # AC-18
    assert callable(publish_article)
    assert callable(build_sources_json)
    assert callable(article_branch_exists)
    assert callable(draft_tag_exists)
    assert PublishResult is not None
    assert not hasattr(publish, "publish")
    assert not hasattr(publish, "build_pr_body")
    assert not hasattr(publish, "remote_branch_exists")
    assert not hasattr(publish, "remote_tag_exists")
