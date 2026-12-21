import logging
import asyncio
from time import perf_counter

from fastmcp.server.middleware import (
    Middleware,
    MiddlewareContext
)

class RequestLoggingMiddleware(Middleware):

    def __init__(self):

        self.logger = logging.getLogger(__name__)

    async def on_request(
        self,
        context: MiddlewareContext,
        call_next
    ):
        method = context.method
        source = context.source

        start_time = perf_counter()

        try:
            self.logger.info("Request started | method=%s | source=%s",
                method,
                source
            )
            result = await call_next(context)

            duration = perf_counter() - start_time
            self.logger.info(
                "Request finished | method=%s | source=%s | duration=%.3fs",
                method,
                source,
                duration
            )
            return result
        except asyncio.CancelledError:
            duration = perf_counter() - start_time
            self.logger.warning(
                "Request cancelled | method=%s | source=%s | duration=%.3fs",
                method,
                source,
                duration
            )
            raise
        except Exception as e:
            duration = perf_counter() - start_time
            self.logger.exception(
                "Request failed | method=%s | source=%s | duration=%.3fs | exception=%s",
                method,
                source,
                duration,
                type(e).__name__
            )
            
            raise