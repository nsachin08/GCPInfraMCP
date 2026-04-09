"""
Networking tools for the GCP MCP Server.

Provides read-only tools for:
- VPC networks
- Subnets
- Firewall rules
- Routes
- IP addresses
- Load balancers (forwarding rules, backend services, URL maps, target pools, health checks)
- SSL certificates
- Cloud DNS zones and records
"""

import logging
from typing import Optional

from google.cloud import compute_v1

from src.server import mcp
from src.auth import get_credentials, get_project_id
from src.gcp_clients import (
    get_networks_client,
    get_subnetworks_client,
    get_firewalls_client,
    get_routes_client,
    get_addresses_client,
    get_forwarding_rules_client,
    get_global_forwarding_rules_client,
    get_target_pools_client,
    get_backend_services_client,
    get_url_maps_client,
    get_health_checks_client,
    get_ssl_certificates_client,
    get_dns_service,
    proto_to_dict,
    format_response,
    run_sync,
)

logger = logging.getLogger("gcp-mcp-server")


# ========================================================================
# VPC Networks
# ========================================================================

@mcp.tool()
async def list_vpcs(
    project_id: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List all VPC networks in the project.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Maximum number of VPCs to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing VPC networks — project={project}")

    def _list():
        client = get_networks_client(credentials)
        networks: list = []
        request = compute_v1.ListNetworksRequest(
            project=project, max_results=max_results
        )
        for net in client.list(request=request):
            networks.append(proto_to_dict(net))
            if len(networks) >= max_results:
                break
        return networks

    try:
        vpcs = await run_sync(_list)
        return format_response(vpcs, "vpcs")
    except Exception as exc:
        logger.error(f"Error listing VPCs: {exc}")
        return f"Error listing VPCs: {exc}"


@mcp.tool()
async def get_vpc(
    vpc_name: str,
    project_id: Optional[str] = None,
) -> str:
    """
    Get detailed information about a specific VPC network, including
    peerings, subnets, and routing configuration.

    Args:
        vpc_name: Name of the VPC network.
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Getting VPC {vpc_name} — project={project}")

    def _get():
        client = get_networks_client(credentials)
        request = compute_v1.GetNetworkRequest(
            project=project, network=vpc_name
        )
        return proto_to_dict(client.get(request=request))

    try:
        vpc = await run_sync(_get)
        return format_response(vpc, "vpc")
    except Exception as exc:
        logger.error(f"Error getting VPC {vpc_name}: {exc}")
        return f"Error getting VPC '{vpc_name}': {exc}"


# ========================================================================
# Subnets
# ========================================================================

@mcp.tool()
async def list_subnets(
    project_id: Optional[str] = None,
    region: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List subnets.  Provide a *region* to scope the query, or omit it to
    list subnets across **all** regions.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        region: Region filter (e.g. 'us-central1'). Omit for all regions.
        max_results: Maximum number of subnets to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing subnets — project={project}, region={region}")

    def _list():
        client = get_subnetworks_client(credentials)
        subnets: list = []

        if region:
            request = compute_v1.ListSubnetworksRequest(
                project=project, region=region, max_results=max_results
            )
            for subnet in client.list(request=request):
                subnets.append(proto_to_dict(subnet))
                if len(subnets) >= max_results:
                    break
        else:
            request = compute_v1.AggregatedListSubnetworksRequest(
                project=project, max_results=max_results
            )
            for region_name, scoped in client.aggregated_list(request=request):
                if scoped.subnetworks:
                    for subnet in scoped.subnetworks:
                        subnets.append(proto_to_dict(subnet))
                        if len(subnets) >= max_results:
                            break
                if len(subnets) >= max_results:
                    break

        return subnets

    try:
        subnets = await run_sync(_list)
        return format_response(subnets, "subnets")
    except Exception as exc:
        logger.error(f"Error listing subnets: {exc}")
        return f"Error listing subnets: {exc}"


@mcp.tool()
async def get_subnet(
    subnet_name: str,
    region: str,
    project_id: Optional[str] = None,
) -> str:
    """
    Get detailed information about a specific subnet.

    Args:
        subnet_name: Name of the subnet.
        region: Region of the subnet (e.g. 'us-central1').
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Getting subnet {subnet_name} in {region} — project={project}")

    def _get():
        client = get_subnetworks_client(credentials)
        request = compute_v1.GetSubnetworkRequest(
            project=project, region=region, subnetwork=subnet_name
        )
        return proto_to_dict(client.get(request=request))

    try:
        subnet = await run_sync(_get)
        return format_response(subnet, "subnet")
    except Exception as exc:
        logger.error(f"Error getting subnet {subnet_name}: {exc}")
        return f"Error getting subnet '{subnet_name}': {exc}"


# ========================================================================
# Firewall Rules
# ========================================================================

@mcp.tool()
async def list_firewalls(
    project_id: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List all VPC firewall rules in the project.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Maximum number of firewalls to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing firewalls — project={project}")

    def _list():
        client = get_firewalls_client(credentials)
        firewalls: list = []
        request = compute_v1.ListFirewallsRequest(
            project=project, max_results=max_results
        )
        for fw in client.list(request=request):
            firewalls.append(proto_to_dict(fw))
            if len(firewalls) >= max_results:
                break
        return firewalls

    try:
        firewalls = await run_sync(_list)
        return format_response(firewalls, "firewalls")
    except Exception as exc:
        logger.error(f"Error listing firewalls: {exc}")
        return f"Error listing firewalls: {exc}"


@mcp.tool()
async def get_firewall(
    firewall_name: str,
    project_id: Optional[str] = None,
) -> str:
    """
    Get detailed information about a specific firewall rule including
    source/destination ranges, allowed/denied protocols, and priority.

    Args:
        firewall_name: Name of the firewall rule.
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Getting firewall {firewall_name} — project={project}")

    def _get():
        client = get_firewalls_client(credentials)
        request = compute_v1.GetFirewallRequest(
            project=project, firewall=firewall_name
        )
        return proto_to_dict(client.get(request=request))

    try:
        firewall = await run_sync(_get)
        return format_response(firewall, "firewall")
    except Exception as exc:
        logger.error(f"Error getting firewall {firewall_name}: {exc}")
        return f"Error getting firewall '{firewall_name}': {exc}"


# ========================================================================
# Routes
# ========================================================================

@mcp.tool()
async def list_routes(
    project_id: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List all routes in the project, including system-generated and
    custom static routes.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Maximum number of routes to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing routes — project={project}")

    def _list():
        client = get_routes_client(credentials)
        routes: list = []
        request = compute_v1.ListRoutesRequest(
            project=project, max_results=max_results
        )
        for route in client.list(request=request):
            routes.append(proto_to_dict(route))
            if len(routes) >= max_results:
                break
        return routes

    try:
        routes = await run_sync(_list)
        return format_response(routes, "routes")
    except Exception as exc:
        logger.error(f"Error listing routes: {exc}")
        return f"Error listing routes: {exc}"


# ========================================================================
# IP Addresses
# ========================================================================

@mcp.tool()
async def list_addresses(
    project_id: Optional[str] = None,
    region: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List reserved/static IP addresses.

    Provide a *region* to scope the query, or omit it for an aggregated
    list across all regions.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        region: Region filter (e.g. 'us-central1'). Omit for all regions.
        max_results: Maximum number of addresses to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing addresses — project={project}, region={region}")

    def _list():
        client = get_addresses_client(credentials)
        addresses: list = []

        if region:
            request = compute_v1.ListAddressesRequest(
                project=project, region=region, max_results=max_results
            )
            for addr in client.list(request=request):
                addresses.append(proto_to_dict(addr))
                if len(addresses) >= max_results:
                    break
        else:
            request = compute_v1.AggregatedListAddressesRequest(
                project=project, max_results=max_results
            )
            for region_name, scoped in client.aggregated_list(request=request):
                if scoped.addresses:
                    for addr in scoped.addresses:
                        addresses.append(proto_to_dict(addr))
                        if len(addresses) >= max_results:
                            break
                if len(addresses) >= max_results:
                    break

        return addresses

    try:
        addresses = await run_sync(_list)
        return format_response(addresses, "addresses")
    except Exception as exc:
        logger.error(f"Error listing addresses: {exc}")
        return f"Error listing addresses: {exc}"


# ========================================================================
# Load Balancers — Forwarding Rules (Frontend)
# ========================================================================

@mcp.tool()
async def list_forwarding_rules(
    project_id: Optional[str] = None,
    region: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List **regional** forwarding rules (load-balancer frontends).

    Provide a *region* to scope the query, or omit it for an aggregated
    list.  For **global** HTTP(S) load balancers use
    ``list_global_forwarding_rules``.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        region: Region filter. Omit for all regions.
        max_results: Maximum number of rules to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing forwarding rules — project={project}, region={region}")

    def _list():
        client = get_forwarding_rules_client(credentials)
        rules: list = []

        if region:
            request = compute_v1.ListForwardingRulesRequest(
                project=project, region=region, max_results=max_results
            )
            for rule in client.list(request=request):
                rules.append(proto_to_dict(rule))
                if len(rules) >= max_results:
                    break
        else:
            request = compute_v1.AggregatedListForwardingRulesRequest(
                project=project, max_results=max_results
            )
            for region_name, scoped in client.aggregated_list(request=request):
                if scoped.forwarding_rules:
                    for rule in scoped.forwarding_rules:
                        rules.append(proto_to_dict(rule))
                        if len(rules) >= max_results:
                            break
                if len(rules) >= max_results:
                    break

        return rules

    try:
        rules = await run_sync(_list)
        return format_response(rules, "forwarding_rules")
    except Exception as exc:
        logger.error(f"Error listing forwarding rules: {exc}")
        return f"Error listing forwarding rules: {exc}"


@mcp.tool()
async def list_global_forwarding_rules(
    project_id: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List **global** forwarding rules — the frontend of global HTTP(S),
    SSL-proxy, and TCP-proxy load balancers.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Maximum number of rules to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing global forwarding rules — project={project}")

    def _list():
        client = get_global_forwarding_rules_client(credentials)
        rules: list = []
        request = compute_v1.ListGlobalForwardingRulesRequest(
            project=project, max_results=max_results
        )
        for rule in client.list(request=request):
            rules.append(proto_to_dict(rule))
            if len(rules) >= max_results:
                break
        return rules

    try:
        rules = await run_sync(_list)
        return format_response(rules, "global_forwarding_rules")
    except Exception as exc:
        logger.error(f"Error listing global forwarding rules: {exc}")
        return f"Error listing global forwarding rules: {exc}"


# ========================================================================
# Load Balancers — Backend Services
# ========================================================================

@mcp.tool()
async def list_backend_services(
    project_id: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List backend services (load-balancer backends).

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Maximum number of backend services to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing backend services — project={project}")

    def _list():
        client = get_backend_services_client(credentials)
        services: list = []
        request = compute_v1.ListBackendServicesRequest(
            project=project, max_results=max_results
        )
        for svc in client.list(request=request):
            services.append(proto_to_dict(svc))
            if len(services) >= max_results:
                break
        return services

    try:
        services = await run_sync(_list)
        return format_response(services, "backend_services")
    except Exception as exc:
        logger.error(f"Error listing backend services: {exc}")
        return f"Error listing backend services: {exc}"


# ========================================================================
# Load Balancers — URL Maps
# ========================================================================

@mcp.tool()
async def list_url_maps(
    project_id: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List URL maps (HTTP(S) load-balancer routing configuration).

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Maximum number of URL maps to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing URL maps — project={project}")

    def _list():
        client = get_url_maps_client(credentials)
        url_maps: list = []
        request = compute_v1.ListUrlMapsRequest(
            project=project, max_results=max_results
        )
        for um in client.list(request=request):
            url_maps.append(proto_to_dict(um))
            if len(url_maps) >= max_results:
                break
        return url_maps

    try:
        url_maps = await run_sync(_list)
        return format_response(url_maps, "url_maps")
    except Exception as exc:
        logger.error(f"Error listing URL maps: {exc}")
        return f"Error listing URL maps: {exc}"


# ========================================================================
# Load Balancers — Target Pools (classic network LBs)
# ========================================================================

@mcp.tool()
async def list_target_pools(
    project_id: Optional[str] = None,
    region: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List target pools (backends for classic Network load balancers).

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        region: Region filter. Omit for all regions.
        max_results: Maximum number of target pools to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing target pools — project={project}, region={region}")

    def _list():
        client = get_target_pools_client(credentials)
        pools: list = []

        if region:
            request = compute_v1.ListTargetPoolsRequest(
                project=project, region=region, max_results=max_results
            )
            for pool in client.list(request=request):
                pools.append(proto_to_dict(pool))
                if len(pools) >= max_results:
                    break
        else:
            request = compute_v1.AggregatedListTargetPoolsRequest(
                project=project, max_results=max_results
            )
            for region_name, scoped in client.aggregated_list(request=request):
                if scoped.target_pools:
                    for pool in scoped.target_pools:
                        pools.append(proto_to_dict(pool))
                        if len(pools) >= max_results:
                            break
                if len(pools) >= max_results:
                    break

        return pools

    try:
        pools = await run_sync(_list)
        return format_response(pools, "target_pools")
    except Exception as exc:
        logger.error(f"Error listing target pools: {exc}")
        return f"Error listing target pools: {exc}"


# ========================================================================
# Health Checks
# ========================================================================

@mcp.tool()
async def list_health_checks(
    project_id: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List health checks used by load balancers.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Maximum number of health checks to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing health checks — project={project}")

    def _list():
        client = get_health_checks_client(credentials)
        checks: list = []
        request = compute_v1.ListHealthChecksRequest(
            project=project, max_results=max_results
        )
        for hc in client.list(request=request):
            checks.append(proto_to_dict(hc))
            if len(checks) >= max_results:
                break
        return checks

    try:
        checks = await run_sync(_list)
        return format_response(checks, "health_checks")
    except Exception as exc:
        logger.error(f"Error listing health checks: {exc}")
        return f"Error listing health checks: {exc}"


# ========================================================================
# SSL Certificates
# ========================================================================

@mcp.tool()
async def list_ssl_certificates(
    project_id: Optional[str] = None,
    max_results: int = 100,
) -> str:
    """
    List SSL certificates used by HTTPS load balancers.

    Args:
        project_id: GCP project ID (defaults to the service account's project).
        max_results: Maximum number of certificates to return (default 100).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing SSL certificates — project={project}")

    def _list():
        client = get_ssl_certificates_client(credentials)
        certs: list = []
        request = compute_v1.ListSslCertificatesRequest(
            project=project, max_results=max_results
        )
        for cert in client.list(request=request):
            certs.append(proto_to_dict(cert))
            if len(certs) >= max_results:
                break
        return certs

    try:
        certs = await run_sync(_list)
        return format_response(certs, "ssl_certificates")
    except Exception as exc:
        logger.error(f"Error listing SSL certificates: {exc}")
        return f"Error listing SSL certificates: {exc}"


# ========================================================================
# Cloud DNS
# ========================================================================

@mcp.tool()
async def list_dns_zones(
    project_id: Optional[str] = None,
) -> str:
    """
    List Cloud DNS managed zones (both public and private).

    Args:
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing DNS zones — project={project}")

    def _list():
        service = get_dns_service(credentials)
        result = service.managedZones().list(project=project).execute()
        return result.get("managedZones", [])

    try:
        zones = await run_sync(_list)
        return format_response(zones, "dns_zones")
    except Exception as exc:
        logger.error(f"Error listing DNS zones: {exc}")
        return f"Error listing DNS zones: {exc}"


@mcp.tool()
async def list_dns_records(
    zone_name: str,
    project_id: Optional[str] = None,
) -> str:
    """
    List DNS resource record sets in a managed zone.

    Args:
        zone_name: Name of the Cloud DNS managed zone.
        project_id: GCP project ID (defaults to the service account's project).
    """
    credentials = get_credentials()
    project = project_id or get_project_id()
    logger.info(f"Listing DNS records — zone={zone_name}, project={project}")

    def _list():
        service = get_dns_service(credentials)
        result = (
            service.resourceRecordSets()
            .list(project=project, managedZone=zone_name)
            .execute()
        )
        return result.get("rrsets", [])

    try:
        records = await run_sync(_list)
        return format_response(records, "dns_records")
    except Exception as exc:
        logger.error(f"Error listing DNS records for zone '{zone_name}': {exc}")
        return f"Error listing DNS records for zone '{zone_name}': {exc}"
