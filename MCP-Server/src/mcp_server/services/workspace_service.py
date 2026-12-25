from pathlib import Path
from datetime import datetime, timezone
import os
import stat

from mcp_server.settings import WORKSPACE_ROOT
from mcp_server.schemas.workspace import (
    WorkspaceEntry, WorkspaceListing, WorkspaceFileContent, WorkspaceFileMetadata, 
    WorkspaceSearchResult, WorkspaceSearchMatch, WorkspaceContentMatch, WorkspaceContentSearchResult
)
from mcp_server.services.exceptions import (
    WorkspaceError, WorkspaceAccessDenied, WorkspacePathNotFound, WorkspacePathNotDirectory,
    WorkspaceInvalidPath, WorkspaceFileTooLarge, WorkspaceInvalidReadLimit,
    WorkspacePathNotFile, WorkspaceInvalidFileEncoding, WorkspaceUnsupportedFileType,
    WorkspaceInvalidSearchQuery, WorkspaceInvalidSearchLimit
)
from mcp_server.security.permissions import WorkspacePolicy, WorkspacePermission

DEFAULT_MAX_READ_BYTES = 64 * 1024
MAX_READ_BYTES = 1024 * 1024
MAX_FILE_BYTES = 1024 * 1024 
MAX_TOTAL_SCAN_BYTES = 50 * 1024 * 1024 
DEFAULT_MAX_SEARCH_RESULTS = 100
MAX_SEARCH_RESULTS = 500
MAX_SNIPPET_LENGTH = 300
IGNORED_NAMES = {
    "node_modules",
    "__pycache__",
    "dist",
    "build"
}

class WorkspaceService:

    def __init__(self, workspace_root: Path, policy: WorkspacePolicy):
        self.workspace_root = Path(workspace_root).expanduser().resolve()
        self.policy = policy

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

        self.policy.require(WorkspacePermission.DIRECTORY_READ)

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

        self.policy.require(WorkspacePermission.FILE_READ)
        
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
        
        self.policy.require(WorkspacePermission.FILE_METADATA)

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
    
    def search_workspace_files(
        self,
        query: str,
        max_results: int = DEFAULT_MAX_SEARCH_RESULTS,
        case_sensitive: bool = False
    ) -> WorkspaceSearchResult:
        
        self.policy.require(WorkspacePermission.SEARCH_NAME)

        if not isinstance(query, str) or not query.strip():
            raise WorkspaceInvalidSearchQuery()

        if (
            isinstance(max_results, bool)
            or not isinstance(max_results, int)
            or max_results <= 0
            or max_results > MAX_SEARCH_RESULTS
        ):
            raise WorkspaceInvalidSearchLimit(
                max_results,
                MAX_SEARCH_RESULTS
            )

        matches = []
    
        for current_root, dirnames, filenames in os.walk(
            self.workspace_root,
            topdown=True,
            followlinks=False
        ):
            dirnames[:] = sorted(
                dirname
                for dirname in dirnames
                if not dirname.startswith(".")
                and not (Path(current_root) / dirname).is_symlink()
            )
            for filename in filenames:
                if filename.startswith("."):
                    continue

                file_path = Path(current_root) / filename

                if file_path.is_symlink() or not file_path.is_file():
                    continue
                
                search_query = query if case_sensitive else query.casefold()
                filename_to_check = filename if case_sensitive else filename.casefold()

                if search_query not in filename_to_check:
                    continue
                stat_result = file_path.stat()

                relative_path = file_path.relative_to(
                    self.workspace_root
                ).as_posix()

                extension = file_path.suffix or None

                modified_at = datetime.fromtimestamp(
                    stat_result.st_mtime,
                    tz=timezone.utc
                )
                
                matches.append(
                    WorkspaceSearchMatch(
                        relative_path=relative_path,
                        name=file_path.name,
                        extension=extension,
                        size_bytes=stat_result.st_size,
                        modified_at=modified_at
                    )
                )
                
        truncated = len(matches) > max_results
        matches = matches[:max_results]
        
        return WorkspaceSearchResult(
            query=query,
            match_count=len(matches),
            truncated=truncated,
            matches=matches
        )

    def search_workspace_file_contents(
        self,
        query: str,
        max_results: int = DEFAULT_MAX_SEARCH_RESULTS,
        case_sensitive: bool = False
    ) -> WorkspaceContentSearchResult:

        self.policy.require(WorkspacePermission.SEARCH_CONTENT)

        if not isinstance(query, str) or not query.strip():
            raise WorkspaceInvalidSearchQuery()

        if (
            isinstance(max_results, bool)
            or not isinstance(max_results, int)
            or max_results <= 0
            or max_results > MAX_SEARCH_RESULTS
        ):
            raise WorkspaceInvalidSearchLimit(
                max_results,
                MAX_SEARCH_RESULTS
            )

        if not isinstance(case_sensitive, bool):
            raise ValueError("case_sensitive must be a boolean.")

        search_query = query if case_sensitive else query.casefold()

        matches = []
        files_scanned = 0
        files_skipped = 0
        bytes_scanned = 0

        scan_complete = True
        budget_exhausted = False

        def handle_walk_error(error: OSError) -> None:
            nonlocal scan_complete
            scan_complete = False

        for current_root, dirnames, filenames in os.walk(
            self.workspace_root,
            topdown=True,
            followlinks=False,
            onerror=handle_walk_error
        ):
            
            dirnames[:] = sorted(
                dirname
                for dirname in dirnames
                if not dirname.startswith(".")
                and not (Path(current_root) / dirname).is_symlink()
            )

            filenames.sort()

            for filename in filenames:

                if filename.startswith("."):
                    continue

                file_path = Path(current_root) / filename

                try:
                    path_stat = file_path.lstat()

                except OSError:
                    files_skipped += 1
                    scan_complete = False
                    continue

                if (
                    stat.S_ISLNK(path_stat.st_mode)
                    or not stat.S_ISREG(path_stat.st_mode)
                ):
                    continue

                if path_stat.st_size > MAX_FILE_BYTES:
                    files_skipped += 1
                    scan_complete = False
                    continue

                remaining_budget = MAX_TOTAL_SCAN_BYTES - bytes_scanned

                if remaining_budget <= 0:
                    scan_complete = False
                    budget_exhausted = True
                    break

                if path_stat.st_size > remaining_budget:
                    files_skipped += 1
                    scan_complete = False
                    continue
                try:
                    with file_path.open("rb") as file:

                        opened_stat = os.fstat(file.fileno())

                        
                        if (
                            opened_stat.st_dev != path_stat.st_dev
                            or opened_stat.st_ino != path_stat.st_ino
                            or not stat.S_ISREG(opened_stat.st_mode)
                        ):
                            raise OSError("File changed during inspection.")

                        raw_content = file.read(path_stat.st_size)
                        final_stat = os.fstat(file.fileno())

                except OSError:
                    files_skipped += 1
                    scan_complete = False
                    continue

                bytes_scanned += len(raw_content)

                if (
                    len(raw_content) != path_stat.st_size
                    or final_stat.st_size != path_stat.st_size
                    or final_stat.st_mtime_ns != path_stat.st_mtime_ns
                ):
                    files_skipped += 1
                    scan_complete = False
                    continue

                if b"\x00" in raw_content:
                    files_skipped += 1
                    scan_complete = False
                    continue

                try:
                    content = raw_content.decode("utf-8")

                except UnicodeDecodeError:
                    files_skipped += 1
                    scan_complete = False
                    continue

                files_scanned += 1

                relative_path = file_path.relative_to(
                    self.workspace_root
                ).as_posix()

                for line_number, line in enumerate(
                    content.splitlines(),
                    start=1
                ):

                    line_to_check = (
                        line if case_sensitive else line.casefold()
                    )

                    if search_query not in line_to_check:
                        continue

                    # Return the beginning of the original line
                    snippet_truncated = len(line) > MAX_SNIPPET_LENGTH
                    snippet = line[:MAX_SNIPPET_LENGTH]

                    # Store at most max_results + 1 matches
                    if len(matches) < max_results + 1:

                        matches.append(
                            WorkspaceContentMatch(
                                relative_path=relative_path,
                                line_number=line_number,
                                snippet=snippet,
                                snippet_truncated=snippet_truncated
                            )
                        )

            if budget_exhausted:
                break

        # 11. Construct final response
        results_truncated = len(matches) > max_results
        matches = matches[:max_results]

        return WorkspaceContentSearchResult(
            query=query,
            match_count=len(matches),
            files_scanned=files_scanned,
            files_skipped=files_skipped,
            bytes_scanned=bytes_scanned,
            results_truncated=results_truncated,
            scan_complete=scan_complete,
            matches=matches
        )