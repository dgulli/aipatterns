"""Vertex AI Search Grounding wrapper.

Provides a configured VertexAiSearchTool for grounding agent
responses with enterprise document data.

Shared utility used by archetypes that need search grounding
(currently: src/archetypes/research/agent.py).
"""

from google.adk.tools import VertexAiSearchTool


def create_vertex_ai_search_tool(
    project_id: str,
    data_store_id: str,
    location: str = "global",
    collection: str = "default_collection",
) -> VertexAiSearchTool:
    """Create a Vertex AI Search grounding tool.

    Args:
        project_id: GCP project ID containing the data store.
        data_store_id: Vertex AI Search data store ID.
        location: Data store location (default: global).
        collection: Collection name (default: default_collection).

    Returns:
        Configured VertexAiSearchTool for use in ADK agents.
    """
    full_data_store_id = (
        f"projects/{project_id}/locations/{location}"
        f"/collections/{collection}/dataStores/{data_store_id}"
    )
    return VertexAiSearchTool(data_store_id=full_data_store_id)
