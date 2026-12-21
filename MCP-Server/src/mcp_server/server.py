from fastmcp import FastMCP

from mcp.types import ToolAnnotations

from mcp_server.tools.workspace_tools import (
    list_workspace_directory,
    inspect_workspace_directories
)
from mcp_server.middleware.tool_execution_logging import ToolExecutionLoggingMiddleware
from mcp_server.middleware.request_logging import RequestLoggingMiddleware
from mcp_server.middleware.request_logging import RequestLoggingMiddleware
from mcp_server.resources.workspace_resources import get_workspace_overview

mcp = FastMCP(
    name="Developer Workspace Server",
    instructions=(
        "A read-only developer workspace server. "
        "It can list files and directories within its "
        "configured workspace."
    ),
    mask_error_details=True
)

mcp.add_middleware(RequestLoggingMiddleware())
mcp.add_middleware(ToolExecutionLoggingMiddleware())

mcp.tool(
    annotations=ToolAnnotations(
        title="List Workspace Directory",
        readOnlyHint=True,
        idempotentHint=True,
        openWorldHint=False
    ),
    timeout=10
)(list_workspace_directory)

mcp.tool(
    annotations=ToolAnnotations(
        title="Inspect Workspace Directories",
        readOnlyHint=True,
        idempotentHint=True,
        openWorldHint=False
    ),
    timeout=30
)(inspect_workspace_directories)

mcp.resource(
    uri="workspace://overview",
    name="workspace_overview",
    description="Provides an overview of the configured developer workspace.",
    mime_type="application/json"
)(get_workspace_overview)


if __name__ == "__main__":
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    mcp.run(transport="stdio")