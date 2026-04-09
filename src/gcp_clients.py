"""
GCP client factory and utility functions.

Centralises the creation of authenticated Google Cloud API clients and
provides helpers for converting protobuf/proto-plus response objects into
plain Python dictionaries suitable for JSON serialisation.
"""

import asyncio
import json
import logging
from typing import Any, Callable, Dict, List

from google.cloud import compute_v1
from google.cloud import container_v1
from google.cloud import asset_v1
from google.oauth2 import service_account
from googleapiclient.discovery import build

logger = logging.getLogger("gcp-mcp-server")


# ---------------------------------------------------------------------------
# Proto / response conversion helpers
# ---------------------------------------------------------------------------

def proto_to_dict(obj: Any) -> Dict:
    """
    Convert a GCP proto-plus or protobuf response object to a plain dict.

    Tries multiple strategies in order:
    1. Proto-plus ``to_dict()`` (google-cloud-compute, google-cloud-container …)
    2. Protobuf ``MessageToDict`` via the ``_pb`` attribute
    3. Falls back to ``str(obj)`` wrapped in a dict
    """
    # Strategy 1: proto-plus objects expose a class-level to_dict
    try:
        if hasattr(type(obj), "to_dict"):
            return type(obj).to_dict(obj)
    except Exception:
        pass

    # Strategy 2: raw protobuf message via _pb attribute
    try:
        if hasattr(obj, "_pb"):
            from google.protobuf.json_format import MessageToDict
            return MessageToDict(obj._pb, preserving_proto_field_name=True)
    except Exception:
        pass

    # Strategy 3: already a dict
    if isinstance(obj, dict):
        return obj

    # Fallback
    return {"value": str(obj)}


def clean_dict(d: Any) -> Any:
    """
    Recursively strip ``None``, empty strings, empty lists, and empty dicts
    from a nested structure.  Makes tool output cleaner and easier to read.
    """
    if isinstance(d, dict):
        cleaned = {}
        for key, val in d.items():
            cleaned_val = clean_dict(val)
            if cleaned_val is not None and cleaned_val != "" and cleaned_val != [] and cleaned_val != {}:
                cleaned[key] = cleaned_val
        return cleaned
    if isinstance(d, list):
        return [clean_dict(item) for item in d if item is not None]
    return d


def format_response(data: Any, resource_type: str = "resources") -> str:
    """
    Wrap API response data in a standard envelope and serialise to JSON.

    For lists the envelope includes a ``count`` field.
    """
    if isinstance(data, list):
        cleaned = [clean_dict(item) if isinstance(item, dict) else item for item in data]
        result = {"count": len(cleaned), resource_type: cleaned}
    elif isinstance(data, dict):
        result = clean_dict(data)
    else:
        result = {"data": str(data)}

    return json.dumps(result, indent=2, default=str)


async def run_sync(func: Callable, *args: Any, **kwargs: Any) -> Any:
    """
    Run a **synchronous** function in a thread-pool executor.

    Uses ``asyncio.to_thread`` which copies the current context (including
    ``contextvars``) into the worker thread — this is critical so that
    per-session credentials remain accessible.
    """
    return await asyncio.to_thread(func, *args, **kwargs)


# ---------------------------------------------------------------------------
# Compute Engine client factories
# ---------------------------------------------------------------------------

def get_instances_client(credentials: service_account.Credentials) -> compute_v1.InstancesClient:
    """Create a Compute Engine Instances client."""
    return compute_v1.InstancesClient(credentials=credentials)


def get_networks_client(credentials: service_account.Credentials) -> compute_v1.NetworksClient:
    """Create a Compute Engine Networks (VPC) client."""
    return compute_v1.NetworksClient(credentials=credentials)


def get_subnetworks_client(credentials: service_account.Credentials) -> compute_v1.SubnetworksClient:
    """Create a Compute Engine Subnetworks client."""
    return compute_v1.SubnetworksClient(credentials=credentials)


def get_firewalls_client(credentials: service_account.Credentials) -> compute_v1.FirewallsClient:
    """Create a Compute Engine Firewalls client."""
    return compute_v1.FirewallsClient(credentials=credentials)


def get_routes_client(credentials: service_account.Credentials) -> compute_v1.RoutesClient:
    """Create a Compute Engine Routes client."""
    return compute_v1.RoutesClient(credentials=credentials)


def get_addresses_client(credentials: service_account.Credentials) -> compute_v1.AddressesClient:
    """Create a Compute Engine Addresses client."""
    return compute_v1.AddressesClient(credentials=credentials)


def get_forwarding_rules_client(credentials: service_account.Credentials) -> compute_v1.ForwardingRulesClient:
    """Create a Compute Engine Forwarding Rules client."""
    return compute_v1.ForwardingRulesClient(credentials=credentials)


def get_global_forwarding_rules_client(credentials: service_account.Credentials) -> compute_v1.GlobalForwardingRulesClient:
    """Create a Compute Engine Global Forwarding Rules client."""
    return compute_v1.GlobalForwardingRulesClient(credentials=credentials)


def get_target_pools_client(credentials: service_account.Credentials) -> compute_v1.TargetPoolsClient:
    """Create a Compute Engine Target Pools client."""
    return compute_v1.TargetPoolsClient(credentials=credentials)


def get_backend_services_client(credentials: service_account.Credentials) -> compute_v1.BackendServicesClient:
    """Create a Compute Engine Backend Services client."""
    return compute_v1.BackendServicesClient(credentials=credentials)


def get_url_maps_client(credentials: service_account.Credentials) -> compute_v1.UrlMapsClient:
    """Create a Compute Engine URL Maps client."""
    return compute_v1.UrlMapsClient(credentials=credentials)


def get_health_checks_client(credentials: service_account.Credentials) -> compute_v1.HealthChecksClient:
    """Create a Compute Engine Health Checks client."""
    return compute_v1.HealthChecksClient(credentials=credentials)


def get_disks_client(credentials: service_account.Credentials) -> compute_v1.DisksClient:
    """Create a Compute Engine Disks client."""
    return compute_v1.DisksClient(credentials=credentials)


def get_instance_templates_client(credentials: service_account.Credentials) -> compute_v1.InstanceTemplatesClient:
    """Create a Compute Engine Instance Templates client."""
    return compute_v1.InstanceTemplatesClient(credentials=credentials)


def get_regions_client(credentials: service_account.Credentials) -> compute_v1.RegionsClient:
    """Create a Compute Engine Regions client."""
    return compute_v1.RegionsClient(credentials=credentials)


def get_zones_client(credentials: service_account.Credentials) -> compute_v1.ZonesClient:
    """Create a Compute Engine Zones client."""
    return compute_v1.ZonesClient(credentials=credentials)


def get_ssl_certificates_client(credentials: service_account.Credentials) -> compute_v1.SslCertificatesClient:
    """Create a Compute Engine SSL Certificates client."""
    return compute_v1.SslCertificatesClient(credentials=credentials)


# ---------------------------------------------------------------------------
# GKE client factory
# ---------------------------------------------------------------------------

def get_cluster_manager_client(credentials: service_account.Credentials) -> container_v1.ClusterManagerClient:
    """Create a GKE Cluster Manager client."""
    return container_v1.ClusterManagerClient(credentials=credentials)


# ---------------------------------------------------------------------------
# Cloud Asset Inventory client factory
# ---------------------------------------------------------------------------

def get_asset_client(credentials: service_account.Credentials) -> asset_v1.AssetServiceClient:
    """Create a Cloud Asset Inventory client."""
    return asset_v1.AssetServiceClient(credentials=credentials)


# ---------------------------------------------------------------------------
# Cloud DNS client factory (uses the discovery-based client)
# ---------------------------------------------------------------------------

def get_dns_service(credentials: service_account.Credentials):
    """
    Create a Cloud DNS API service client via ``googleapiclient.discovery``.

    ``cache_discovery=False`` avoids file-lock issues in multi-threaded
    environments.
    """
    return build("dns", "v1", credentials=credentials, cache_discovery=False)
