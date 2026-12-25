import logging
from contextlib import asynccontextmanager
from fastmcp.server.lifespan import lifespan

from mcp_server.services.workspace_service import WorkspaceService
from mcp_server.security.permissions import (WorkspacePolicy, WorkspacePermission, WorkspaceRole)
from mcp_server.settings import WORKSPACE_ROOT, WORKSPACE_ROLE_NAME

logger = logging.getLogger(__name__)

@lifespan
async def app_lifespan(server):
    logger.info("Developer Workspace Server starting")
    
    try:
        try:
            workspace_role = WorkspaceRole(WORKSPACE_ROLE_NAME)
        except ValueError as exc:
            valid_roles = ", ".join(
                role.value for role in WorkspaceRole
            )
            raise RuntimeError(
                f"Invalid workspace role '{WORKSPACE_ROLE_NAME}'. "
                f"Available roles: {valid_roles}"
            ) from exc

        workspace_policy = WorkspacePolicy.from_role(workspace_role)
        workspace_service = WorkspaceService(
            workspace_root=WORKSPACE_ROOT,
            policy=workspace_policy
        )
        logger.info(
            "Workspace role initialized | role=%s | permissions=%s",
            workspace_role.value,
            sorted(
                permission.value
                for permission in workspace_policy.allowed_permissions
            )
        )
        yield {
            "workspace_service": workspace_service,
            "workspace_policy": workspace_policy,
            "workspace_role": workspace_role       
        }
    
    finally:
        logger.info("Developer Workspace Server shutting down")