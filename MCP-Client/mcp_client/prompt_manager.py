import logging
from time import perf_counter
from typing import Any

from .connection_manager import ConnectionManager

logger = logging.getLogger(__name__)


class PromptManager:

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager

    async def get_prompt(
        self,
        server_name: str,
        prompt_name: str,
        arguments: dict[str, Any] | None = None
    ):
        """Retrieve a rendered prompt from an MCP server."""
        if not prompt_name or not prompt_name.strip():
            raise ValueError("Prompt name must be provided")

        start_time = perf_counter()

        logger.info(
            "Prompt fetching started | server=%s | prompt=%s",
            server_name,
            prompt_name
        )

        try:
            client = self.connection_manager.get_connection(server_name)

            result = await client.get_prompt(
                prompt_name,
                arguments=arguments
            )

            duration = perf_counter() - start_time

            logger.info(
                "Prompt fetched successfully | server=%s | prompt name=%s | duration=%.3fs",
                server_name,
                prompt_name,
                duration
            )
            return result
        except Exception:
            duration = perf_counter() - start_time

            logger.exception(
                "Prompt fetching failed | server=%s | prompt name=%s | duration=%.3fs",
                server_name,
                prompt_name,
                duration
            )
            raise