def summarize_workspace_directory(
    relative_path: str,
    directory_listing: str
) -> str:
    """
    Creates a prompt for analyzing a workspace directory.

    Args:
        relative_path: Directory path relative to the workspace root.
        directory_listing: JSON-serialized directory listing.

    Returns:
        A prompt instructing an LLM to analyze the directory.
    """

    return f"""
You are a software engineer helping analyze a developer workspace.

Your task is to analyze the structure of the supplied directory
and explain its likely organization and purpose.

## Directory Information

Relative path:
{relative_path}

Directory listing (JSON):
```json
{directory_listing}
"""