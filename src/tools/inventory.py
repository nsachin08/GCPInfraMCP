"""
Cloud Asset Inventory tools for the GCP MCP Server.

Provides read-only tools for:
- Searching cloud resources using full-text queries
- Listing assets by type
- Generating a high-level infrastructure summary with resource counts

These tools use the Cloud Asset Inventory API which provides a unified
view across all GCP resource types.
"""

import logging
from typing import Optional

from google.cloud import asset_v1

from src.server import mcp
from src.auth import get_credentials, get_project_id
from src.gcp_clients import (
    get_asset_client,
    proto_to_dict,
    format_response,
    run_sync,
)

logger = logging.getLogger("gcp-mcp-server")


@mcp.tool()
async def search_cloud_resources(
    query: str,
    project_id: Optional[str] = None,
    asset_types: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    Search for cloud resources using Cloud Asset Inventory.

    Supports full-text search across resource names, descriptions, labels,
    and other metadata fields.

    Example queries:
    - ``name:my-instance``    — resources whose name contains "my-instance"
    - ``labels.env:prod``     — resources labelled env=prod
    - ``state:RUNNING``       — running resources
    - ``networkTags:web``     — instances with the "web" network tag

    Args:
        query: Cloud Asset Inventory search query string.
        project_id: GCP project ID (defaults to the service account's project).
        asset_types: Comma-separated asset types to filter, e.g.
                     'compute.googleapis.com/Instance,compute.googleapis.com/Network'.
        max_results: Cap on the number of results returned (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Searching cloud resources — query='{query}', project={project}")

    def _search():
        client = get_asset_client(credentials)

        request_params = {
            "scope": f"projects/{project}",
            "query": query,
            "page_size": min(max_results, 500),
        }

        # Optionally restrict to specific asset types
        if asset_types:
            request_params["asset_types"] = [
                t.strip() for t in asset_types.split(",")
            ]

        request = asset_v1.SearchAllResourcesRequest(**request_params)

        resources: list = []
        for resource in client.search_all_resources(request=request):
            resources.append(proto_to_dict(resource))
            if len(resources) >= max_results:
                break

        return resources

    try:
        resources = await run_sync(_search)
        return format_response(resources, "resources")
    except Exception as exc:
        logger.error(f"Error searching cloud resources: {exc}")
        return f"Error searching cloud resources: {exc}"


@mcp.tool()
async def list_cloud_assets(
    project_id: Optional[str] = None,
    asset_types: Optional[str] = None,
    content_type: str = "RESOURCE",
    max_results: int = 100,
) -> str:
    """
    List cloud assets using the Cloud Asset Inventory API.

    Returns a comprehensive inventory of resources in the project,
    optionally filtered by asset type.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        asset_types: Comma-separated asset types, e.g.
                     'compute.googleapis.com/Instance,container.googleapis.com/Cluster'.
        content_type: What to return — 'RESOURCE', 'IAM_POLICY', or 'ORG_POLICY'
                      (default 'RESOURCE').
        max_results: Cap on the number of assets returned (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing cloud assets — project={project}, types={asset_types}")

    def _list():
        client = get_asset_client(credentials)

        # Map the human-readable content_type string to the protobuf enum
        ct_map = {
            "RESOURCE": asset_v1.ContentType.RESOURCE,
            "IAM_POLICY": asset_v1.ContentType.IAM_POLICY,
            "ORG_POLICY": asset_v1.ContentType.ORG_POLICY,
        }
        ct = ct_map.get(
            content_type.upper(), asset_v1.ContentType.RESOURCE
        )

        request_params = {
            "parent": f"projects/{project}",
            "content_type": ct,
            "page_size": min(max_results, 1000),
        }

        if asset_types:
            request_params["asset_types"] = [
                t.strip() for t in asset_types.split(",")
            ]

        request = asset_v1.ListAssetsRequest(**request_params)

        assets: list = []
        for asset in client.list_assets(request=request):
            assets.append(proto_to_dict(asset))
            if len(assets) >= max_results:
                break

        return assets

    try:
        assets = await run_sync(_list)
        return format_response(assets, "assets")
    except Exception as exc:
        logger.error(f"Error listing cloud assets: {exc}")
        return f"Error listing cloud assets: {exc}"


@mcp.tool()
async def get_infrastructure_summary(
    project_id: Optional[str] = None,
) -> str:
    """
    Generate a high-level infrastructure summary for the project.

    Returns the **count** of key resource types (instances, networks,
    subnets, firewalls, disks, clusters, DNS zones, etc.) — useful for
    a quick audit or overview.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Building infrastructure summary — project={project}")

    def _summarize():
        client = get_asset_client(credentials)

        # Resource types that matter for a Terraform / infrastructure overview
        resource_types = [
            "compute.googleapis.com/Instance",
            "compute.googleapis.com/Network",
            "compute.googleapis.com/Subnetwork",
            "compute.googleapis.com/Firewall",
            "compute.googleapis.com/Disk",
            "compute.googleapis.com/ForwardingRule",
            "compute.googleapis.com/Address",
            "compute.googleapis.com/HealthCheck",
            "compute.googleapis.com/InstanceTemplate",
            "compute.googleapis.com/Route",
            "compute.googleapis.com/BackendService",
            "compute.googleapis.com/UrlMap",
            "compute.googleapis.com/SslCertificate",
            "compute.googleapis.com/TargetPool",
            "container.googleapis.com/Cluster",
            "container.googleapis.com/NodePool",
            "dns.googleapis.com/ManagedZone",
        ]

        summary: dict = {}

        for rtype in resource_types:
            friendly = rtype.split("/")[-1]  # e.g. "Instance"
            try:
                request = asset_v1.SearchAllResourcesRequest(
                    scope=f"projects/{project}",
                    asset_types=[rtype],
                    page_size=1000,
                )
                count = sum(1 for _ in client.search_all_resources(request=request))
                summary[friendly] = count
            except Exception as exc:
                logger.warning(f"Could not count {rtype}: {exc}")
                summary[friendly] = f"error: {exc}"

        return {"project_id": project, "resource_counts": summary}

    try:
        summary = await run_sync(_summarize)
        return format_response(summary, "infrastructure_summary")
    except Exception as exc:
        logger.error(f"Error building infrastructure summary: {exc}")
        return f"Error building infrastructure summary: {exc}"
