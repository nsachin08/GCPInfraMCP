"""
Region and Zone tools for the GCP MCP Server.

Provides read-only tools for listing and inspecting GCP regions and
availability zones, including quota and status information.
"""

import logging
from typing import Optional

from google.cloud import compute_v1

from src.server import mcp
from src.auth import get_credentials, get_project_id
from src.gcp_clients import (
    get_regions_client,
    get_zones_client,
    proto_to_dict,
    format_response,
    run_sync,
)

logger = logging.getLogger("gcp-mcp-server")


# ========================================================================
# Regions
# ========================================================================

@mcp.tool()
async def list_regions(
    project_id: Optional[str] = None,
) -> str:
    """
    List all available GCP regions with their status and quotas.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing regions — project={project}")

    def _list():
        client = get_regions_client(credentials)
        regions: list = []
        request = compute_v1.ListRegionsRequest(project=project)
        for region in client.list(request=request):
            regions.append(proto_to_dict(region))
        return regions

    try:
        regions = await run_sync(_list)
        return format_response(regions, "regions")
    except Exception as exc:
        logger.error(f"Error listing regions: {exc}")
        return f"Error listing regions: {exc}"


@mcp.tool()
async def get_region(
    region_name: str,
    project_id: Optional[str] = None,
) -> str:
    """
    Get detailed information about a specific GCP region including status,
    available zones, and quotas.

    Args:
        region_name: Region name (e.g. 'us-central1').
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Getting region {region_name} — project={project}")

    def _get():
        client = get_regions_client(credentials)
        request = compute_v1.GetRegionRequest(
            project=project, region=region_name
        )
        return proto_to_dict(client.get(request=request))

    try:
        region = await run_sync(_get)
        return format_response(region, "region")
    except Exception as exc:
        logger.error(f"Error getting region {region_name}: {exc}")
        return f"Error getting region '{region_name}': {exc}"


# ========================================================================
# Zones
# ========================================================================

@mcp.tool()
async def list_zones(
    project_id: Optional[str] = None,
) -> str:
    """
    List all available GCP zones with their status.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing zones — project={project}")

    def _list():
        client = get_zones_client(credentials)
        zones: list = []
        request = compute_v1.ListZonesRequest(project=project)
        for zone in client.list(request=request):
            zones.append(proto_to_dict(zone))
        return zones

    try:
        zones = await run_sync(_list)
        return format_response(zones, "zones")
    except Exception as exc:
        logger.error(f"Error listing zones: {exc}")
        return f"Error listing zones: {exc}"


@mcp.tool()
async def get_zone(
    zone_name: str,
    project_id: Optional[str] = None,
) -> str:
    """
    Get detailed information about a specific GCP zone including its
    region, status, and available CPU platforms.

    Args:
        zone_name: Zone name (e.g. 'us-central1-a').
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Getting zone {zone_name} — project={project}")

    def _get():
        client = get_zones_client(credentials)
        request = compute_v1.GetZoneRequest(
            project=project, zone=zone_name
        )
        return proto_to_dict(client.get(request=request))

    try:
        zone = await run_sync(_get)
        return format_response(zone, "zone")
    except Exception as exc:
        logger.error(f"Error getting zone {zone_name}: {exc}")
        return f"Error getting zone '{zone_name}': {exc}"
