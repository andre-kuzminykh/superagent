"""Creates and delivers artifacts to external systems."""
from __future__ import annotations

import uuid
from typing import Any

from app.models.state_models import Artifact


class ArtifactService:
    def __init__(self, google_docs_client: Any = None):
        self.google_docs_client = google_docs_client

    async def create_artifact(
        self,
        run_id: str,
        artifact_type: str,
        content: dict[str, Any],
    ) -> Artifact:
        artifact_id = str(uuid.uuid4())
        return Artifact(
            artifact_id=artifact_id,
            artifact_type=artifact_type,
            content=content,
            delivery_status="created",
        )

    async def deliver_to_google_docs(
        self, artifact: Artifact, folder_id: str = ""
    ) -> Artifact:
        if not self.google_docs_client:
            artifact.delivery_status = "failed"
            return artifact

        try:
            # In production, use Google Docs API
            doc_url = f"https://docs.google.com/document/d/{artifact.artifact_id}"
            artifact.artifact_url = doc_url
            artifact.delivery_status = "delivered"
        except Exception:
            artifact.delivery_status = "failed"
        return artifact

    async def render_artifact(
        self, artifact: Artifact, format: str = "markdown"
    ) -> str:
        content = artifact.content
        if format == "markdown":
            parts = []
            if "title" in content:
                parts.append(f"# {content['title']}")
            if "body" in content:
                parts.append(content["body"])
            if "sources" in content:
                parts.append("\n## Sources")
                for src in content["sources"]:
                    parts.append(f"- {src}")
            return "\n\n".join(parts)
        return str(content)

    async def deliver_fallback_telegram(self, artifact: Artifact) -> str:
        rendered = await self.render_artifact(artifact)
        summary = rendered[:500]
        if len(rendered) > 500:
            summary += "..."
        return summary
