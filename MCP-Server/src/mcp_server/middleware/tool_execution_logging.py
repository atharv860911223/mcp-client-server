import logging
import asyncio
from time import perf_counter

from fastmcp.server.middleware import (
    Middleware,
    MiddlewareContext
)

class ToolExecutionLoggingMiddleware(Middleware):

    def __init__(self):

        self.logger = logging.getLogger(__name__)

    async def on_call_tool(
        self,
        context: MiddlewareContext,
        call_next
    ):
        tool_name = context.message.name
        argument_names = list((context.message.arguments or {}).keys())

        start_time = perf_counter()


        try:
            self.logger.info(
                "Tool execution started | tool=%s | arguments=%s",
                tool_name,
                argument_names
            )
            result = await call_next(context)

            duration = perf_counter() - start_time
            self.logger.info(
                "Tool execution successful | tool=%s | arguments=%s | duration=%.3fs",
                tool_name,
                argument_names,
                duration
            )
            return result
        except asyncio.CancelledError:
            self.logger.warning("Tool execution cancelled | tool=%s", tool_name)
            raise
        except Exception as e:
            duration = perf_counter() - start_time
            self.logger.exception(
                "Tool execution failed | tool=%s | duration=%.3fs | exception=%s",
                tool_name,
                duration,
                type(e).__name__
            )

            raise