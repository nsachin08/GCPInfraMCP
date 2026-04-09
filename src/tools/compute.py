"""
Compute Engine tools for the GCP MCP Server.

Provides read-only tools for:
- Listing and inspecting VM instances
- Persistent disks
- Instance templates
- Machine types
"""

import logging
from typing import Optional

from google.cloud import compute_v1

from src.server import mcp
from src.auth import get_credentials, get_project_id
from src.gcp_clients import (
    get_instances_client,
    get_disks_client,
    get_instance_templates_client,
    proto_to_dict,
    format_response,
    run_sync,
)

logger = logging.getLogger("gcp-mcp-server")


# ========================================================================
# VM Instances
# ========================================================================

@mcp.tool()
async def list_compute_instances(
    project_id: Optional[str] = None,
    zone: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List Compute Engine VM instances.

    When *zone* is provided only instances in that zone are returned.
    Otherwise an aggregated list across **all** zones is returned.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        zone: Specific zone, e.g. 'us-central1-a'. Omit for all zones.
        max_results: Cap on the number of instances returned (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing compute instances — project={project}, zone={zone}")

    def _list():
        client = get_instances_client(credentials)
        instances: list = []

        if zone:
            # Zone-scoped list
            request = compute_v1.ListInstancesRequest(
                project=project, zone=zone, max_results=max_results
            )
            for instance in client.list(request=request):
                instances.append(proto_to_dict(instance))
                if len(instances) >= max_results:
                    break
        else:
            # Aggregated list across every zone
            request = compute_v1.AggregatedListInstancesRequest(
                project=project, max_results=max_results
            )
            for zone_name, scoped in client.aggregated_list(request=request):
                if scoped.instances:
                    for instance in scoped.instances:
                        instances.append(proto_to_dict(instance))
                        if len(instances) >= max_results:
                            break
                if len(instances) >= max_results:
                    break

        return instances

    try:
        instances = await run_sync(_list)
        return format_response(instances, "instances")
    except Exception as exc:
        logger.error(f"Error listing compute instances: {exc}")
        return f"Error listing compute instances: {exc}"


@mcp.tool()
async def get_compute_instance(
    instance_name: str,
    zone: str,
    project_id: Optional[str] = None,
) -> str:
    """
    Get full details of a specific Compute Engine VM instance.

    Args:
        instance_name: Name of the VM instance.
        zone: Zone the instance resides in (e.g. 'us-central1-a').
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Getting instance {instance_name} in {zone} — project={project}")

    def _get():
        client = get_instances_client(credentials)
        request = compute_v1.GetInstanceRequest(
            project=project, zone=zone, instance=instance_name
        )
        return proto_to_dict(client.get(request=request))

    try:
        instance = await run_sync(_get)
        return format_response(instance, "instance")
    except Exception as exc:
        logger.error(f"Error getting instance {instance_name}: {exc}")
        return f"Error getting instance '{instance_name}': {exc}"


# ========================================================================
# Persistent Disks
# ========================================================================

@mcp.tool()
async def list_disks(
    project_id: Optional[str] = None,
    zone: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List persistent disks.

    When *zone* is provided only disks in that zone are returned.
    Otherwise an aggregated list across all zones is returned.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        zone: Specific zone (e.g. 'us-central1-a'). Omit for all zones.
        max_results: Cap on the number of disks returned (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing disks — project={project}, zone={zone}")

    def _list():
        client = get_disks_client(credentials)
        disks: list = []

        if zone:
            request = compute_v1.ListDisksRequest(
                project=project, zone=zone, max_results=max_results
            )
            for disk in client.list(request=request):
                disks.append(proto_to_dict(disk))
                if len(disks) >= max_results:
                    break
        else:
            request = compute_v1.AggregatedListDisksRequest(
                project=project, max_results=max_results
            )
            for zone_name, scoped in client.aggregated_list(request=request):
                if scoped.disks:
                    for disk in scoped.disks:
                        disks.append(proto_to_dict(disk))
                        if len(disks) >= max_results:
                            break
                if len(disks) >= max_results:
                    break

        return disks

    try:
        disks = await run_sync(_list)
        return format_response(disks, "disks")
    except Exception as exc:
        logger.error(f"Error listing disks: {exc}")
        return f"Error listing disks: {exc}"


# ========================================================================
# Instance Templates
# ========================================================================

@mcp.tool()
async def list_instance_templates(
    project_id: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List Compute Engine instance templates.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Cap on the number of templates returned (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing instance templates — project={project}")

    def _list():
        client = get_instance_templates_client(credentials)
        templates: list = []
        request = compute_v1.ListInstanceTemplatesRequest(
            project=project, max_results=max_results
        )
        for tpl in client.list(request=request):
            templates.append(proto_to_dict(tpl))
            if len(templates) >= max_results:
                break
        return templates

    try:
        templates = await run_sync(_list)
        return format_response(templates, "instance_templates")
    except Exception as exc:
        logger.error(f"Error listing instance templates: {exc}")
        return f"Error listing instance templates: {exc}"


# ========================================================================
# Machine Types
# ========================================================================

@mcp.tool()
async def list_machine_types(
    zone: str,
    project_id: Optional[str] = None,
    max_results: int = 50,
) -> str:
    """
    List available machine types in a zone.

    Args:
        zone: Zone to query (e.g. 'us-central1-a').
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Cap on the number of types returned (default 50).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing machine types — project={project}, zone={zone}")

    def _list():
        client = compute_v1.MachineTypesClient(credentials=credentials)
        types_list: list = []
        request = compute_v1.ListMachineTypesRequest(
            project=project, zone=zone, max_results=max_results
        )
        for mt in client.list(request=request):
            types_list.append(proto_to_dict(mt))
            if len(types_list) >= max_results:
                break
        return types_list

    try:
        machine_types = await run_sync(_list)
        return format_response(machine_types, "machine_types")
    except Exception as exc:
        logger.error(f"Error listing machine types: {exc}")
        return f"Error listing machine types: {exc}"
