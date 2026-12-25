import os
from pathlib import Path


WORKSPACE_ROOT = Path(
    os.environ.get(
        "MCP_WORKSPACE_ROOT",
        str(Path.cwd())
    )
).expanduser().resolve()


if not WORKSPACE_ROOT.is_dir():
    raise RuntimeError(
        "MCP_WORKSPACE_ROOT must point to an existing directory."
    )

WORKSPACE_ROLE_NAME = os.getenv(
    "MCP_WORKSPACE_ROLE",
    "reader"
).strip().lower()