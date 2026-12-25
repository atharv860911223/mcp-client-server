from enum import StrEnum
from dataclasses import dataclass

from mcp_server.services.exceptions import WorkspacePermissionDenied

class WorkspacePermission(StrEnum):
    DIRECTORY_READ = "workspace:directory:read"
    FILE_READ = "workspace:file:read"
    FILE_METADATA = "workspace:file:metadata"
    SEARCH_NAME = "workspace:search:name"
    SEARCH_CONTENT = "workspace:search:content"

class WorkspaceRole(StrEnum):
    INSPECTOR = "inspector"
    READER = "reader"

ROLE_PERMISSIONS = {
    WorkspaceRole.INSPECTOR: frozenset({
        WorkspacePermission.DIRECTORY_READ,
        WorkspacePermission.FILE_METADATA,
        WorkspacePermission.SEARCH_NAME,
    }),

    WorkspaceRole.READER: frozenset({
        WorkspacePermission.DIRECTORY_READ,
        WorkspacePermission.FILE_METADATA,
        WorkspacePermission.SEARCH_NAME,
        WorkspacePermission.FILE_READ,
        WorkspacePermission.SEARCH_CONTENT,
    }),
}

@dataclass(frozen=True, slots=True)
class WorkspacePolicy:
    allowed_permissions: frozenset[WorkspacePermission]
    
    def __post_init__(self):
        permissions = frozenset(self.allowed_permissions)

        if not all(
            isinstance(permission, WorkspacePermission)
            for permission in permissions
        ):
            raise TypeError(
                "allowed_permissions must contain WorkspacePermission values."
            )

        object.__setattr__(self, "allowed_permissions", permissions)

    def require(self, permission: WorkspacePermission) -> None:
        if permission not in self.allowed_permissions:
            raise WorkspacePermissionDenied(permission.value)

    @classmethod
    def from_role(cls, role: WorkspaceRole) -> "WorkspacePolicy":

        if not isinstance(role, WorkspaceRole):
            raise TypeError("role must be a WorkspaceRole.")

        return cls(
            allowed_permissions=ROLE_PERMISSIONS[role]
        )