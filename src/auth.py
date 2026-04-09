"""
Authentication module for the GCP MCP Server.

Handles:
- Decoding base64-encoded GCP service account keys from Authorization headers
- Managing per-session credentials via Python contextvars
- Providing credential accessors for tool functions

The authentication flow:
1. MCP client connects with Authorization: Bearer <base64_encoded_sa_key>
2. Server decodes the base64 token to get the JSON service account key
3. Creates google.oauth2.service_account.Credentials from the key
4. Stores credentials in contextvars for the duration of the session
5. Tool functions retrieve credentials via get_credentials() / get_project_id()
"""

import base64
import json
import logging
import contextvars
from typing import Optional, Tuple

from google.oauth2 import service_account

logger = logging.getLogger("gcp-mcp-server")

# ---------------------------------------------------------------------------
# Context variables — set once per SSE session, readable by any tool function
# running within that session's async context.
# ---------------------------------------------------------------------------
current_credentials: contextvars.ContextVar[Optional[service_account.Credentials]] = (
    contextvars.ContextVar("current_credentials", default=None)
)
current_project_id: contextvars.ContextVar[Optional[str]] = (
    contextvars.ContextVar("current_project_id", default=None)
)

# GCP OAuth scopes required for read-only infrastructure access
GCP_SCOPES = [
    "https://www.googleapis.com/auth/cloud-platform",
    "https://www.googleapis.com/auth/compute.readonly",
    "https://www.googleapis.com/auth/ndev.clouddns.readonly",
]


def decode_auth_token(
    auth_header: str,
) -> Tuple[Optional[service_account.Credentials], Optional[str]]:
    """
    Decode a base64-encoded service account key from the Authorization header.

    Expected format: ``Authorization: Bearer <base64_encoded_sa_json>``

    Args:
        auth_header: Full value of the HTTP Authorization header.

    Returns:
        A tuple of ``(credentials, project_id)`` on success,
        or ``(None, None)`` on any failure.
    """
    if not auth_header or not auth_header.startswith("Bearer "):
        logger.warning("Missing or invalid Authorization header format")
        return None, None

    token = auth_header[7:].strip()
    if not token:
        logger.warning("Empty Bearer token received")
        return None, None

    try:
        # Step 1: Base64-decode the token to get the raw JSON bytes
        decoded_bytes = base64.b64decode(token)
        sa_info = json.loads(decoded_bytes)

        # Step 2: Validate essential fields present in a service account key
        required_fields = ["type", "project_id", "private_key", "client_email"]
        for field in required_fields:
            if field not in sa_info:
                logger.error(
                    f"Service account key missing required field: {field}"
                )
                return None, None

        if sa_info.get("type") != "service_account":
            logger.error(
                f"Invalid credential type: {sa_info.get('type')}. "
                "Expected 'service_account'"
            )
            return None, None

        # Step 3: Build scoped credentials
        credentials = service_account.Credentials.from_service_account_info(
            sa_info, scopes=GCP_SCOPES
        )
        project_id = sa_info["project_id"]

        logger.info(
            f"Authenticated service account: {sa_info.get('client_email')} "
            f"(project: {project_id})"
        )
        return credentials, project_id

    except (base64.binascii.Error, ValueError) as exc:
        logger.error(f"Failed to decode base64 token: {exc}")
        return None, None
    except json.JSONDecodeError as exc:
        logger.error(f"Failed to parse service account JSON: {exc}")
        return None, None
    except Exception as exc:
        logger.error(f"Unexpected error creating credentials: {exc}")
        return None, None


# ---------------------------------------------------------------------------
# Convenience accessors used by every tool function
# ---------------------------------------------------------------------------

def get_credentials() -> service_account.Credentials:
    """
    Return the GCP credentials for the current session.

    Raises:
        ValueError: If no credentials have been set (client not authenticated).
    """
    creds = current_credentials.get()
    if creds is None:
        raise ValueError(
            "No GCP credentials available. "
            "Ensure the request includes a valid Authorization header "
            "with a base64-encoded service account key."
        )
    return creds


def get_project_id() -> str:
    """
    Return the GCP project ID extracted from the current session's
    service account key.

    Raises:
        ValueError: If no project ID is available.
    """
    project_id = current_project_id.get()
    if project_id is None:
        raise ValueError(
            "No GCP project ID available. Check your service account key."
        )
    return project_id
