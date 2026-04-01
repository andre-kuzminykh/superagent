"""Integration tests for artifact creation, rendering, and delivery.

Tests the pipeline: artifact creation -> rendering -> delivery.
"""
from __future__ import annotations

import pytest

from app.orchestrator.artifact_service import ArtifactService


pytestmark = pytest.mark.asyncio


class TestCreateAndRenderArtifact:

    async def test_create_and_render_artifact(self, artifact_service):
        """
        Requirement ID: FR-8
        Test Case ID: TC-FR-8-INT-02
        Automation ID: AT-FR-8-INT-02
        Test Level: Integration
        Description: create_artifact produces an Artifact, and render_artifact
        converts it to markdown containing the title and body.
        """
        artifact = await artifact_service.create_artifact(
            run_id="run_001",
            artifact_type="report",
            content={
                "title": "EV Market Report",
                "body": "Electric vehicles are growing rapidly.",
                "sources": ["https://example.com/source1"],
            },
        )

        assert artifact.artifact_id
        assert artifact.delivery_status == "created"

        rendered = await artifact_service.render_artifact(artifact)
        assert "# EV Market Report" in rendered
        assert "Electric vehicles are growing rapidly." in rendered
        assert "https://example.com/source1" in rendered


class TestArtifactFallbackToTelegram:

    async def test_artifact_fallback_to_telegram(self, artifact_service):
        """
        Requirement ID: FR-8
        Test Case ID: TC-FR-8-INT-03
        Automation ID: AT-FR-8-INT-03
        Test Level: Integration
        Description: When no Google Docs client is available, deliver_fallback_telegram
        returns a truncated text summary of the artifact.
        """
        artifact = await artifact_service.create_artifact(
            run_id="run_002",
            artifact_type="report",
            content={
                "title": "Long Report",
                "body": "A" * 600,
            },
        )

        summary = await artifact_service.deliver_fallback_telegram(artifact)
        assert isinstance(summary, str)
        assert len(summary) <= 504  # 500 chars + "..."
        assert summary.endswith("...")


class TestArtifactDeliveryWithoutClientFails:

    async def test_artifact_delivery_without_client_fails(self, artifact_service):
        """
        Requirement ID: FR-8
        Test Case ID: TC-FR-8-INT-04
        Automation ID: AT-FR-8-INT-04
        Test Level: Integration
        Description: Attempting deliver_to_google_docs without a configured client
        results in the artifact delivery_status being set to 'failed'.
        """
        assert artifact_service.google_docs_client is None

        artifact = await artifact_service.create_artifact(
            run_id="run_003",
            artifact_type="report",
            content={"title": "Test", "body": "Test body"},
        )

        result = await artifact_service.deliver_to_google_docs(artifact)
        assert result.delivery_status == "failed"


class TestFullArtifactPipeline:

    async def test_full_artifact_pipeline(self, artifact_service):
        """
        Requirement ID: FR-8
        Test Case ID: TC-FR-8-INT-05
        Automation ID: AT-FR-8-INT-05
        Test Level: Integration
        Description: Full pipeline: create artifact, render it, then deliver via
        Telegram fallback. The returned summary contains artifact content.
        """
        # Step 1: Create
        artifact = await artifact_service.create_artifact(
            run_id="run_004",
            artifact_type="report",
            content={
                "title": "Saudi EV Market",
                "body": "The EV market in Saudi Arabia is expanding.",
                "sources": ["https://example.com/ev"],
            },
        )
        assert artifact.delivery_status == "created"

        # Step 2: Render
        rendered = await artifact_service.render_artifact(artifact)
        assert "# Saudi EV Market" in rendered

        # Step 3: Deliver fallback
        summary = await artifact_service.deliver_fallback_telegram(artifact)
        assert isinstance(summary, str)
        assert "Saudi EV Market" in summary
