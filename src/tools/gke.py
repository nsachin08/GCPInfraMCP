"""
GKE (Google Kubernetes Engine) tools for the GCP MCP Server.

Provides read-only tools for:
- Listing and inspecting GKE clusters
- Node pool details
- GKE server configuration (supported K8s versions, etc.)
"""

import logging
from typing import Optional

from src.server import mcp
from src.auth import get_credentials, get_project_id
from src.gcp_clients import (
    get_cluster_manager_client,
    proto_to_dict,
    format_response,
    run_sync,
)

logger = logging.getLogger("gcp-mcp-server")


@mcp.tool()
async def list_gke_clusters(
    project_id: Optional[str] = None,
    location: Optional[str] = None,
) -> str:
    """
    List GKE clusters.

    When *location* is provided only clusters in that zone or region are
    returned.  Omit it (or pass '-') to list clusters across **all**
    locations.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        location: Zone or region (e.g. 'us-central1-a' or 'us-central1').
                  Omit for all locations.
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    loc = location or "-"  # "-" = wildcard for all locations
    logger.info(f"Listing GKE clusters — project={project}, location={loc}")

    def _list():
        client = get_cluster_manager_client(credentials)
        parent = f"projects/{project}/locations/{loc}"
        response = client.list_clusters(parent=parent)
        return [proto_to_dict(c) for c in response.clusters]

    try:
        clusters = await run_sync(_list)
        return format_response(clusters, "clusters")
    except Exception as exc:
        logger.error(f"Error listing GKE clusters: {exc}")
        return f"Error listing GKE clusters: {exc}"


@mcp.tool()
async def get_gke_cluster(
    cluster_name: str,
    location: str,
    project_id: Optional[str] = None,
) -> str:
    """
    Get comprehensive details of a specific GKE cluster including node
    configuration, networking, add-ons, security settings, and
    maintenance policy.

    Args:
        cluster_name: Name of the GKE cluster.
        location: Zone or region of the cluster (e.g. 'us-central1-a').
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(
        f"Getting GKE cluster {cluster_name} in {location} — project={project}"
    )

    def _get():
        client = get_cluster_manager_client(credentials)
        name = f"projects/{project}/locations/{location}/clusters/{cluster_name}"
        return proto_to_dict(client.get_cluster(name=name))

    try:
        cluster = await run_sync(_get)
        return format_response(cluster, "cluster")
    except Exception as exc:
        logger.error(f"Error getting GKE cluster {cluster_name}: {exc}")
        return f"Error getting GKE cluster '{cluster_name}': {exc}"


@mcp.tool()
async def list_gke_node_pools(
    cluster_name: str,
    location: str,
    project_id: Optional[str] = None,
) -> str:
    """
    List node pools for a GKE cluster, including machine type,
    autoscaling configuration, and node count.

    Args:
        cluster_name: Name of the GKE cluster.
        location: Zone or region of the cluster (e.g. 'us-central1-a').
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(
        f"Listing node pools for cluster {cluster_name} in {location}"
    )

    def _list():
        client = get_cluster_manager_client(credentials)
        parent = (
            f"projects/{project}/locations/{location}/clusters/{cluster_name}"
        )
        response = client.list_node_pools(parent=parent)
        return [proto_to_dict(np) for np in response.node_pools]

    try:
        pools = await run_sync(_list)
        return format_response(pools, "node_pools")
    except Exception as exc:
        logger.error(f"Error listing node pools: {exc}")
        return f"Error listing node pools for '{cluster_name}': {exc}"


@mcp.tool()
async def get_gke_server_config(
    location: str,
    project_id: Optional[str] = None,
) -> str:
    """
    Get GKE server configuration for a location — lists supported
    Kubernetes versions, default cluster version, valid image types, etc.

    Args:
        location: Zone or region (e.g. 'us-central1-a').
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(
        f"Getting GKE server config — location={location}, project={project}"
    )

    def _get():
        client = get_cluster_manager_client(credentials)
        name = f"projects/{project}/locations/{location}"
        return proto_to_dict(client.get_server_config(name=name))

    try:
        config = await run_sync(_get)
        return format_response(config, "server_config")
    except Exception as exc:
        logger.error(f"Error getting GKE server config: {exc}")
        return f"Error getting GKE server config: {exc}"
