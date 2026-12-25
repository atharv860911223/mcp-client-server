from typing import Annotated

from fastmcp.dependencies import Depends, CurrentContext
from fastmcp.server.context import Context

from mcp_server.services.workspace_service import WorkspaceService


def get_workspace_service(ctx: Context = CurrentContext()) -> WorkspaceService:
    """Retrieve the application-scoped WorkspaceService."""
    
    return ctx.lifespan_context["workspace_service"]

WorkspaceServiceDep = Annotated[
    WorkspaceService,
    Depends(get_workspace_service)
]