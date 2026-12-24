from typing import Literal
from datetime import datetime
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

class WorkspaceFileContent(BaseModel):
    relative_path: str
    content: str
    size_bytes: int
    encoding: str = "utf-8"

class WorkspaceFileMetadata(BaseModel):
    relative_path: str
    name: str
    extension: str | None
    size_bytes: int
    modified_at: datetime

class WorkspaceSearchMatch(BaseModel):
    relative_path: str
    name: str
    extension: str | None
    size_bytes: int
    modified_at: datetime

class WorkspaceSearchResult(BaseModel):
    query: str
    match_count: int
    truncated: bool
    matches: list[WorkspaceSearchMatch]

class WorkspaceContentMatch(BaseModel):
    relative_path: str
    line_number: int
    snippet: str
    snippet_truncated: bool = False

class WorkspaceContentSearchResult(BaseModel):
    query: str
    match_count: int
    files_scanned: int
    files_skipped: int
    bytes_scanned: int
    results_truncated: bool
    scan_complete: bool
    matches: list[WorkspaceContentMatch]