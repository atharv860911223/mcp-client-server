from pathlib import Path

from mcp_server.settings import WORKSPACE_ROOT
from mcp_server.schemas.workspace import (
    WorkspaceEntry,
    WorkspaceListing
)
from mcp_server.services.exceptions import (
    WorkspaceError,
    WorkspaceAccessDenied,
    WorkspacePathNotFound,
    WorkspacePathNotDirectory,
    WorkspaceInvalidPath,
)


IGNORED_NAMES = {
    "node_modules",
    "__pycache__",
    "dist",
    "build"
}

class WorkspaceService:

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).expanduser().resolve()

    def list_workspace_entries(
        self,
        relative_path: str,
        limit: int = 100
    ) -> WorkspaceListing:

        """List files and directories inside the configured workspace."""

        if not 1 <= limit <= 200:
            raise ValueError("Limit must be between 1 and 200.")

        requested_path = Path(relative_path)

        if requested_path.is_absolute():
            raise WorkspaceInvalidPath("Absolute paths are not allowed.")

        if ".." in requested_path.parts:
            raise WorkspaceAccessDenied(
                relative_path,
                "Parent-directory traversal is not allowed."
            )

        if any(part.startswith(".") for part in requested_path.parts):
            raise WorkspaceAccessDenied(
                relative_path,
                "Access to hidden paths is not allowed."
            )

        target = (self.workspace_root / requested_path).resolve()

        if not target.is_relative_to(self.workspace_root):
            raise WorkspaceAccessDenied(relative_path)

        if not target.exists():
            raise WorkspacePathNotFound(relative_path)


        if not target.is_dir():
            raise WorkspacePathNotDirectory(relative_path)

        entries = []

        for child in target.iterdir():

            if child.name.startswith("."):
                continue

            if child.name in IGNORED_NAMES:
                continue

            # Do not follow symbolic links.
            if child.is_symlink():
                continue

            if child.is_dir():
                kind = "directory"

            elif child.is_file():
                kind = "file"

            else:
                continue

            entries.append(
                WorkspaceEntry(
                    name=child.name,
                    kind=kind
                )
            )

        entries.sort(key=lambda item: item.name.casefold())

        truncated = len(entries) > limit
        entries = entries[:limit]

        relative_result = (
            target.relative_to(self.workspace_root).as_posix()
        )

        return WorkspaceListing(
            relative_path=relative_result or ".",
            entries=entries,
            returned_count=len(entries),
            truncated=truncated
        )

