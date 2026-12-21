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


class WorkspaceInvalidPath(WorkspaceError):

    def __init__(self, reason: str):
        self.reason = reason

        super().__init__(reason)