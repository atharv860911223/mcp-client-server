from fastmcp import FastMCP

from mcp.types import ToolAnnotations

from mcp_server.tools.workspace_tools import (
    list_workspace_directory,
    inspect_workspace_directories,
    read_workspace_file,
    get_workspace_file_metadata,
    search_workspace_files, search_workspace_file_contents
)
from mcp_server.middleware.tool_execution_logging import ToolExecutionLoggingMiddleware
from mcp_server.middleware.request_logging import RequestLoggingMiddleware
from mcp_server.middleware.request_logging import RequestLoggingMiddleware
from mcp_server.resources.workspace_resources import get_workspace_overview, get_workspace_directory
from mcp_server.prompts.workspace_prompts import summarize_workspace_directory
from .lifespan import app_lifespan

mcp = FastMCP(
    name="Developer Workspace Server",
    instructions=(
        "A read-only developer workspace server. "
        "It can list files and directories within its configured workspace."
    ),
    lifespan=app_lifespan,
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

mcp.tool(
    annotations=ToolAnnotations(
        title="Read Workspace Files",
        readOnlyHint=True,
        idempotentHint=True,
        openWorldHint=False
    ),
    timeout=30
)(read_workspace_file)

mcp.tool(
    annotations=ToolAnnotations(
        title="Search file in the workspace",
        readOnlyHint=True,
        idempotentHint=True,
        openWorldHint=False
    ),
    timeout=10
)(search_workspace_files)

mcp.tool(
    annotations=ToolAnnotations(
        title="Get Workspace File Metadata",
        readOnlyHint=True,
        idempotentHint=True,
        openWorldHint=False
    ),
    timeout=10
)(get_workspace_file_metadata)

mcp.tool(
    annotations=ToolAnnotations(
        title="Search Workspace File Contents",
        readOnlyHint=True,
        idempotentHint=True,
        openWorldHint=False
    ),
    timeout=30
)(search_workspace_file_contents)

mcp.resource(
    uri="workspace://overview",
    name="workspace_overview",
    description="Provides an overview of the configured developer workspace.",
    mime_type="application/json"
)(get_workspace_overview)

mcp.resource(
    uri="workspace://directory/{relative_path*}",
    name="workspace_directory",
    description="Returns the entries of a directory within the configured workspace.",
    mime_type="application/json"
)(get_workspace_directory)

mcp.prompt(
    name="summarize_workspace_directory",
    description="Creates a prompt for analyzing a workspace directory listing."
)(summarize_workspace_directory)

if __name__ == "__main__":
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    mcp.run(transport="stdio")