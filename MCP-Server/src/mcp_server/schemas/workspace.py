from typing import Literal

from pydantic import BaseModel


class WorkspaceEntry(BaseModel):

    name: str
    kind: Literal["file", "directory"]


class WorkspaceListing(BaseModel):

    relative_path: str
    entries: list[WorkspaceEntry]
    returned_count: int
    truncated: bool

class WorkspaceBatchListing(BaseModel):

    listings: list[WorkspaceListing]

    requested_count: int
    completed_count: int