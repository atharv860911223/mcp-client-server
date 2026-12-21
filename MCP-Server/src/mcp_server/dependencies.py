from typing import Annotated

from fastmcp.dependencies import Depends

from mcp_server.settings import WORKSPACE_ROOT
from mcp_server.services.workspace_service import WorkspaceService


def get_workspace_service() -> WorkspaceService:
    """Provide a WorkspaceService instance."""

    return WorkspaceService(
        workspace_root=WORKSPACE_ROOT
    )

WorkspaceServiceDep = Annotated[
    WorkspaceService,
    Depends(get_workspace_service)
]