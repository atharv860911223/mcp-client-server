class WorkspaceError(Exception):
    """Base exception for all workspace-related errors."""
    pass


class WorkspaceAccessDenied(WorkspaceError):

    def __init__(
        self,
        relative_path: str,
        reason: str = "Access to this path is not permitted."
    ):
        self.relative_path = relative_path
        self.reason = reason

        super().__init__(
            f"Access denied for '{relative_path}': {reason}"
        )


class WorkspacePathNotFound(WorkspaceError):

    def __init__(self, relative_path: str):
        self.relative_path = relative_path

        super().__init__(
            f"Workspace path '{relative_path}' does not exist."
        )


class WorkspacePathNotDirectory(WorkspaceError):

    def __init__(self, relative_path: str):
        self.relative_path = relative_path

        super().__init__(
            f"Workspace path '{relative_path}' is not a directory."
        )

class WorkspacePathNotFile(WorkspaceError):

    def __init__(self, relative_path: str):
        self.relative_path = relative_path

        super().__init__(f"Workspace path '{relative_path}' is not a file.")


class WorkspaceInvalidPath(WorkspaceError):

    def __init__(self, reason: str):
        self.reason = reason

        super().__init__(reason)

class WorkspaceUnsupportedFileType(WorkspaceError):
    def __init__(self, relative_path: str):
        self.relative_path = relative_path

        super().__init__("Workspace path '{relative_path}' dosen't follow UTF-8 encodding.")

class WorkspaceInvalidFileEncoding(WorkspaceError):
    def __init__(self, relative_path: str):
        self.relative_path = relative_path

        super().__init__("Workspace path '{relative_path}' has invalid encodding.")
    
class WorkspaceInvalidReadLimit(WorkspaceError):
    def __init__(self, max_bytes: str):
        self.max_bytes = max_bytes

        super().__init__("The valid read limit must be less that '{max_bytes}' and positive")

class WorkspaceFileTooLarge(WorkspaceError):
    def __init__(self, relative_path: str, file_size: str, max_bytes: str):
        
        self.relative_path = relative_path
        self.file_size = file_size
        self.max_bytes = max_bytes

        super().__init__("Workspace file path '{relative_path}' has file size: '{file_size}' larger than the max bytes: {max_bytes}")

class WorkspaceInvalidSearchQuery(WorkspaceError):
    def __init__(self, reason: str = "Search query must be a non-empty string."):
        self.reason = reason
        super().__init__(reason)

class WorkspaceInvalidSearchLimit(WorkspaceError):
    def __init__(self, requested_limit: object, maximum: int):
        self.requested_limit = requested_limit
        self.maximum = maximum

        super().__init__(
            f"Search result limit must be between 1 and {maximum}. "
            f"Received: {requested_limit!r}."
        )

class WorkspacePermissionDenied(WorkspaceError):

    def __init__(self, permission: str):
        self.permission = permission

        super().__init__(
            f"Access denied. Required permission: {permission}"
        )