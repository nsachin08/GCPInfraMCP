"""
GCP Infrastructure MCP Server — Main Entry Point
=================================================

An MCP (Model Context Protocol) server that exposes 30+ read-only tools
for querying Google Cloud Platform infrastructure: compute instances,
VPCs, subnets, firewalls, GKE clusters, DNS, load balancers, Cloud Asset
Inventory, and more.

Authentication
--------------
Clients authenticate by sending a **Bearer token** in the HTTP
``Authorization`` header.  The token is the **base64-encoded** content
of a GCP service account JSON key file.

Transport
---------
The server uses **SSE (Server-Sent Events)** transport:
* ``GET  /sse``         — establish the SSE stream
* ``POST /messages/``   — send MCP messages to the server
* ``GET  /health``      — simple health-check endpoint

Usage::

    python main.py [--host 0.0.0.0] [--port 8080] [--log-level info]
"""

import argparse
import logging
import sys

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from src.server import mcp
from src.auth import (
    decode_auth_token,
    current_credentials,
    current_project_id,
)
from mcp.server.sse import SseServerTransport  # type: ignore[import-untyped]

# -----------------------------------------------------------------------
# Import tool modules — each module registers its tools on the shared
# ``mcp`` instance at import time via the ``@mcp.tool()`` decorator.
# -----------------------------------------------------------------------
import src.tools.compute      # noqa: F401 — Compute Engine tools
import src.tools.networking    # noqa: F401 — VPC, firewall, DNS, LB tools
import src.tools.gke           # noqa: F401 — GKE cluster tools
import src.tools.regions       # noqa: F401 — Region and zone tools
import src.tools.inventory     # noqa: F401 — Cloud Asset Inventory tools

# -----------------------------------------------------------------------
# Logging configuration
# -----------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(name)-22s  %(levelname)-8s  %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("gcp-mcp-server")

# -----------------------------------------------------------------------
# SSE transport — the ``/messages/`` path is where the MCP client will
# POST tool-call requests after establishing the SSE connection.
# -----------------------------------------------------------------------
sse_transport = SseServerTransport("/messages/")


# -----------------------------------------------------------------------
# HTTP handlers
# -----------------------------------------------------------------------

async def handle_sse(request: Request):
    """
    Handle an incoming SSE connection.

    1. Extract the ``Authorization: Bearer <token>`` header.
    2. Decode the base64 token into a GCP service account key.
    3. Store the resulting credentials in context-vars so every tool
       invoked during this session can access them.
    4. Run the MCP server communication loop over the SSE streams.
    """
    auth_header = request.headers.get("authorization", "")
    credentials, project_id = decode_auth_token(auth_header)

    if not credentials:
        logger.warning("SSE connection rejected — invalid or missing auth")
        return JSONResponse(
            {
                "error": (
                    "Authentication required. Provide a valid Bearer token "
                    "containing a base64-encoded GCP service account key."
                )
            },
            status_code=401,
        )

    # Bind credentials to this async context (visible to all tools)
    current_credentials.set(credentials)
    current_project_id.set(project_id)

    logger.info(f"SSE session established — project={project_id}")

    # Hand off to the MCP protocol loop
    async with sse_transport.connect_sse(
        request.scope, request.receive, request._send
    ) as (read_stream, write_stream):
        await mcp._mcp_server.run(
            read_stream,
            write_stream,
            mcp.create_initialization_options(),
        )


async def handle_messages(request: Request):
    """Route incoming MCP messages to the correct SSE session."""
    await sse_transport.handle_post_message(
        request.scope, request.receive, request._send
    )


async def handle_health(request: Request):
    """Lightweight health-check endpoint for monitoring / load balancers."""
    return JSONResponse(
        {"status": "healthy", "server": "gcp-infrastructure-mcp"}
    )


# -----------------------------------------------------------------------
# Starlette ASGI application
# -----------------------------------------------------------------------
app = Starlette(
    routes=[
        Route("/sse", endpoint=handle_sse),
        Route("/messages/", endpoint=handle_messages, methods=["POST"]),
        Route("/health", endpoint=handle_health),
    ],
)


# -----------------------------------------------------------------------
# CLI entry point
# -----------------------------------------------------------------------

def main():
    """Parse CLI arguments and start the uvicorn server."""
    parser = argparse.ArgumentParser(
        description="GCP Infrastructure MCP Server"
    )
    parser.add_argument(
        "--host", default="0.0.0.0",
        help="Host to bind to (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port", type=int, default=8080,
        help="Port to listen on (default: 8080)",
    )
    parser.add_argument(
        "--log-level", default="info",
        choices=["debug", "info", "warning", "error"],
        help="Logging level (default: info)",
    )
    args = parser.parse_args()

    # Apply the chosen log level globally
    logging.getLogger().setLevel(getattr(logging, args.log_level.upper()))

    logger.info(
        f"Starting GCP Infrastructure MCP Server on "
        f"{args.host}:{args.port}"
    )

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level=args.log_level,
    )


if __name__ == "__main__":
    main()
