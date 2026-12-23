from pathlib import Path
from datetime import datetime, timezone

from mcp_server.settings import WORKSPACE_ROOT
from mcp_server.schemas.workspace import (
    WorkspaceEntry,
    WorkspaceListing,
    WorkspaceFileContent, WorkspaceFileMetadata
)
from mcp_server.services.exceptions import (
    WorkspaceError,
    WorkspaceAccessDenied,
    WorkspacePathNotFound,
    WorkspacePathNotDirectory,
    WorkspaceInvalidPath, WorkspaceFileTooLarge, WorkspaceInvalidReadLimit,
    WorkspacePathNotFile, WorkspaceInvalidFileEncoding, WorkspaceUnsupportedFileType
)
DEFAULT_MAX_READ_BYTES = 64 * 1024
MAX_READ_BYTES = 1024 * 1024

IGNORED_NAMES = {
    "node_modules",
    "__pycache__",
    "dist",
    "build"
}

class WorkspaceService:

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).expanduser().resolve()

    def _resolve_workspace_path(self, relative_path: str) -> Path:

        requested_path = Path(relative_path)

        if requested_path.is_absolute():
            raise WorkspaceInvalidPath(
                "Absolute paths are not allowed."
            )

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

        # Resolve the requested path
        target = (self.workspace_root / requested_path).resolve()

        # Ensure the resolved path stays inside the workspace
        if not target.is_relative_to(self.workspace_root):
            raise WorkspaceAccessDenied(relative_path)

        # Check existence
        if not target.exists():
            raise WorkspacePathNotFound(relative_path)

        return target

    def list_workspace_entries(
        self,
        relative_path: str,
        limit: int = 100
    ) -> WorkspaceListing:

        """List files and directories inside the configured workspace."""

        if not 1 <= limit <= 200:
            raise ValueError("Limit must be between 1 and 200.")

        target = self._resolve_workspace_path(relative_path)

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

    def read_workspace_file(
        self,
        relative_path: str,
        max_bytes: int = DEFAULT_MAX_READ_BYTES
    ) -> WorkspaceFileContent:

        if (
            isinstance(max_bytes, bool)
            or not isinstance(max_bytes, int)
            or max_bytes <= 0
            or max_bytes > MAX_READ_BYTES
        ):
            raise WorkspaceInvalidReadLimit(max_bytes)

        file_path = self._resolve_workspace_path(relative_path)

        if not file_path.is_file():
            raise WorkspacePathNotFile(relative_path)

        size_bytes = file_path.stat().st_size

        if size_bytes > max_bytes:
            raise WorkspaceFileTooLarge(
                relative_path,
                size_bytes,
                max_bytes
            )

        with file_path.open("rb") as file:
            raw_content = file.read(max_bytes + 1)

        if len(raw_content) > max_bytes:
            raise WorkspaceFileTooLarge(
                relative_path,
                len(raw_content),
                max_bytes
            )

        if b"\x00" in raw_content:
            raise WorkspaceUnsupportedFileType(relative_path)

        try:
            content = raw_content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise WorkspaceInvalidFileEncoding(relative_path) from exc
 
        relative_result = file_path.relative_to(
            self.workspace_root
        ).as_posix()

        return WorkspaceFileContent(
            relative_path=relative_result,
            content=content,
            size_bytes=len(raw_content)
        )
    def get_workspace_file_metadata(
        self,
        relative_path: str
    ) -> WorkspaceFileMetadata:
        
        file_path = self._resolve_workspace_path(relative_path)

        if not file_path.is_file():
            raise WorkspacePathNotFile(relative_path)
        
        stat_result = file_path.stat()
        name = file_path.name
        extension = file_path.suffix or None
        target = file_path.relative_to(self.workspace_root).as_posix()
        last_mod = datetime.fromtimestamp(
            stat_result.st_mtime,
            tz=timezone.utc
        )
        size = stat_result.st_size

        return WorkspaceFileMetadata(
            relative_path = target,
            name = name,
            extension= extension,
            size_bytes = size,
            modified_at = last_mod
        )