import asyncio
import logging

from typing import Annotated

from pydantic import Field
from fastmcp.exceptions import ToolError
from fastmcp.dependencies import CurrentContext
from fastmcp.server.context import Context

from mcp_server.schemas.workspace import (
    WorkspaceListing, WorkspaceBatchListing, WorkspaceFileContent, 
    WorkspaceFileMetadata, WorkspaceSearchResult, WorkspaceContentSearchResult
)
from mcp_server.dependencies import WorkspaceServiceDep

from mcp_server.services.exceptions import WorkspaceError

logger = logging.getLogger(__name__)

def list_workspace_directory(
    workspace: WorkspaceServiceDep,

    relative_path: Annotated[
        str,
        Field(
            description="Directory path relative to the configured workspace.",
            min_length=1,
            max_length=512
        )
    ] = ".",

    limit: Annotated[
        int,
        Field(
            description="Maximum number of entries to return.",
            ge=1,
            le=200
        )
    ] = 100

) -> WorkspaceListing:
    """
    List files and directories inside the configured workspace.

    Only relative paths within the permitted workspace are supported.
    File contents are never returned.
    """

    try:
        return workspace.list_workspace_entries(
            relative_path=relative_path,
            limit=limit
        )

    except WorkspaceError as exc:
        raise ToolError(str(exc)) from exc

    except Exception:
        logger.exception("Unexpected workspace tool failure")
        raise


async def inspect_workspace_directories(
    relative_paths: Annotated[
        list[str],
        Field(
            min_length=1,
            max_length=20,
            description="Workspace-relative directories to inspect."
        )
    ],
    workspace: WorkspaceServiceDep,
    ctx: Context = CurrentContext(),

    limit: Annotated[
        int,
        Field(ge=1, le=200)
    ] = 100

) -> WorkspaceBatchListing:
    """
    Inspect multiple directories inside the configured workspace.

    Reports progress and logging information during execution.
    """

    total = len(relative_paths)

    listings = []

    await ctx.info(
        f"Starting workspace inspection for {total} directories."
    )

    for index, relative_path in enumerate(relative_paths, start=1):

        try:

            listing = await asyncio.to_thread(
                workspace.list_workspace_entries,
                relative_path,
                limit
            )
            listings.append(listing)
        except WorkspaceError as exc:

            await ctx.error(
                f"Failed to inspect directory: {relative_path}"
            )
            raise ToolError(str(exc)) from exc

        except Exception:
            logger.exception("Failed to inspect directory: %s", relative_path)
            raise

        logger.info(
            "Completed %d/%d: %s",
            index,
            total,
            relative_path,
        )

        await ctx.report_progress(
            progress=index,
            total=total,
            message=f"Completed {index}/{total}: {relative_path}",
        )
            

    return WorkspaceBatchListing(
        listings=listings,
        requested_count=total,
        completed_count=len(listings)
    )

async def read_workspace_file(
    workspace: WorkspaceServiceDep,
    relative_path: Annotated[
        str,
        Field(
            description="File path relative to the configured workspace.",
            min_length=1,
            max_length=512
        )
    ] = "."

) -> WorkspaceFileContent:
    try:
        return await asyncio.to_thread(
                workspace.read_workspace_file,
                relative_path
            )
    
    except WorkspaceError as exc:
        raise ToolError(str(exc)) from exc

    except Exception:
        logger.exception("Unexpected workspace tool failure")
        raise

async def get_workspace_file_metadata(
    relative_path: str,
    workspace: WorkspaceServiceDep
) -> WorkspaceFileMetadata:
    try:
        return await asyncio.to_thread(
                workspace.get_workspace_file_metadata,
                relative_path
            )
    
    except WorkspaceError as exc:
        raise ToolError(str(exc)) from exc

    except Exception:
        logger.exception("Unexpected workspace tool failure")
        raise

async def search_workspace_files(
    workspace: WorkspaceServiceDep,
    query: str,
    max_results: int = 100,
    case_sensitive: bool = False    
) -> WorkspaceSearchResult:
    try:
        return await asyncio.to_thread(
                workspace.search_workspace_files,
                query,
                max_results=max_results,
               case_sensitive=case_sensitive
            )
    
    except WorkspaceError as exc:
        raise ToolError(str(exc)) from exc

    except Exception:
        logger.exception("Unexpected workspace tool failure")
        raise

async def search_workspace_file_contents(
    workspace: WorkspaceServiceDep,
    query: str,
    max_results: int = 100,
    case_sensitive: bool = False    
) -> WorkspaceContentSearchResult:
    try:
        return await asyncio.to_thread(
                workspace.search_workspace_file_contents,
                query,
                max_results=max_results,
                case_sensitive=case_sensitive
            )
    
    except WorkspaceError as exc:
        raise ToolError(str(exc)) from exc

    except Exception:
        logger.exception("Unexpected workspace tool failure")
        raise

