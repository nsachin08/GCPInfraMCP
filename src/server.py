"""
MCP Server instance for GCP Infrastructure.

This module creates the shared FastMCP server instance that all tool modules
import and register their tools on. Keeping it in a separate module avoids
circular imports between main.py and the tool modules.
"""

from mcp.server.fastmcp import FastMCP

# Shared MCP server instance — every tools_*.py file imports this object
# and uses its @mcp.tool() decorator to register tools.
mcp = FastMCP("gcp-infrastructure-server")
