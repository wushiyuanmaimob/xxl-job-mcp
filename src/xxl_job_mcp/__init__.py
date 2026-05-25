"""XXL-Job MCP Server - Production-ready MCP server for XXL-Job."""

__version__ = "0.1.0"

from xxl_job_mcp.config import XXLJobConfig
from xxl_job_mcp.exceptions import XXLJobError

__all__ = ["XXLJobConfig", "XXLJobError", "__version__"]
