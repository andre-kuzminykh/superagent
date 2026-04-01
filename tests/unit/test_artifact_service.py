"""Unit tests for ArtifactService."""
from __future__ import annotations

import pytest


# ─── ArtifactService Tests ───


@pytest.mark.asyncio
async def test_create_artifact(artifact_service):
    """
    Requirement ID: FR-008
    Test Case ID: TC-FR-008-05
    Automation ID: AT-FR-008-UNIT-05
    Test Level: Unit
    Description: create_artifact returns an Artifact with correct type and content.
    """
    content = {"title": "Test Report", "body": "Report body content"}
    artifact = await artifact_service.create_artifact(
        run_id="run_001", artifact_type="report", content=content
    )

    assert artifact.artifact_type == "report"
    assert artifact.content == content
    assert artifact.artifact_id != ""
    assert artifact.delivery_status == "created"


@pytest.mark.asyncio
async def test_deliver_to_google_docs_without_client(artifact_service, sample_artifact):
    """
    Requirement ID: FR-008
    Test Case ID: TC-FR-008-06
    Automation ID: AT-FR-008-UNIT-06
    Test Level: Unit
    Description: deliver_to_google_docs sets delivery_status to 'failed' when no client is configured.
    """
    result = await artifact_service.deliver_to_google_docs(sample_artifact)

    assert result.delivery_status == "failed"


@pytest.mark.asyncio
async def test_render_artifact_markdown(artifact_service, sample_artifact):
    """
    Requirement ID: FR-008
    Test Case ID: TC-FR-008-07
    Automation ID: AT-FR-008-UNIT-07
    Test Level: Unit
    Description: render_artifact with 'markdown' format includes title, body, and sources.
    """
    rendered = await artifact_service.render_artifact(sample_artifact, format="markdown")

    assert "# EV Market Report: Saudi Arabia" in rendered
    assert "electric vehicle market" in rendered
    assert "## Sources" in rendered
    assert "https://example.com/ev-report-1" in rendered


@pytest.mark.asyncio
async def test_render_artifact_default(artifact_service, sample_artifact):
    """
    Requirement ID: FR-008
    Test Case ID: TC-FR-008-08
    Automation ID: AT-FR-008-UNIT-08
    Test Level: Unit
    Description: render_artifact with unknown format returns str(content).
    """
    rendered = await artifact_service.render_artifact(sample_artifact, format="html")

    assert isinstance(rendered, str)
    assert "title" in rendered


@pytest.mark.asyncio
async def test_deliver_fallback_telegram(artifact_service, sample_artifact):
    """
    Requirement ID: FR-008
    Test Case ID: TC-FR-008-09
    Automation ID: AT-FR-008-UNIT-09
    Test Level: Unit
    Description: deliver_fallback_telegram returns a truncated summary string.
    """
    summary = await artifact_service.deliver_fallback_telegram(sample_artifact)

    assert isinstance(summary, str)
    assert len(summary) <= 503  # 500 + "..."
