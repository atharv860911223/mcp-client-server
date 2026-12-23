from mcp_server.dependencies import WorkspaceServiceDep
import logging
import asyncio
from pathlib import Path
from mcp_server.services.exceptions import WorkspaceError
from fastmcp.exceptions import ResourceError
logger = logging.getLogger(__name__)

def get_workspace_overview(
    workspace: WorkspaceServiceDep
) -> dict:
    return {
        "workspace_name": workspace.workspace_root.name,

        "access_mode": "read-only",

        "capabilities": [
            "list_directories",
            "inspect_directories"
        ],

        "path_policy": {
            "absolute_paths_allowed": False,
            "parent_directory_traversal_allowed": False,
            "hidden_paths_allowed": False,
            "workspace_boundary_enforced": True
        }
    }

async def get_workspace_directory(
    relative_path: str,
    workspace: WorkspaceServiceDep
) -> dict:

    try:
        listing = await asyncio.to_thread(
            workspace.list_workspace_entries,
            relative_path
        )
    except WorkspaceError as exc:
        logger.warning(
            "Failed to inspect directory | path=%s | error=%s",
            relative_path,
            type(exc).__name__
        )
        raise ResourceError(str(exc)) from exc

    except Exception:
        logger.exception("Failed to inspect directory: %s", relative_path)
        raise
    
    
    data = listing.model_dump(mode="json")
    
    
    return data
