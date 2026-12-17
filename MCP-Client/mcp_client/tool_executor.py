from typing import Any, Callable, Awaitable
from .connection_manager import ConnectionManager

import logging
from time import perf_counter

logger = logging.getLogger(__name__)

ProgressHandler = Callable[
    [float, float | None, str | None],
    Awaitable[None]
]

class ToolExecutor:

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager

    async def execute_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        *,
        timeout: float | None = None,
        progress_handler: ProgressHandler | None = None,
        raise_on_error: bool = True

    ):
        """Execute a tool on an MCP server."""

        if not tool_name.strip():
            raise ValueError("Tool name must be provided.")

        if timeout is not None and timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        start_time = perf_counter()
        logger.info(
            "Tool execution started | server=%s | tool=%s",
            server_name,
            tool_name
        )
        try:
            client = self.connection_manager.get_connection(server_name)

            result = await client.call_tool(
                name=tool_name,
                arguments=arguments,
                timeout=timeout,
                progress_handler=progress_handler,
                raise_on_error=raise_on_error
            )
            duration = perf_counter() - start_time
            if result.is_error:
                logger.warning(
                    "Tool execution returned an error | server=%s | tool=%s | duration=%.3fs",
                    server_name,
                    tool_name,
                    duration
                )
            else:
                logger.info(
                    "Tool execution successful | server=%s | tool=%s | duration=%.3fs",
                    server_name,
                    tool_name,
                    duration
                )
            
        except Exception:
            duration = perf_counter() - start_time
            logger.exception(
                "Tool execution failed | server=%s | tool=%s | duration=%.3fs",
                server_name,
                tool_name,
                duration
            )
            raise
            
        return result