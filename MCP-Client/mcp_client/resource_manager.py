import logging
from typing import Any
from time import perf_counter
from uritemplate import expand, variables
from uritemplate import expand, variables as get_template_variables

from .connection_manager import ConnectionManager

logger = logging.getLogger(__name__)

class ResourceManager:

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager

    async def read_resource(
        self,
        server_name: str,
        uri: str
    ):
        """Read a resource from an MCP server."""
        if not uri or not uri.strip():
            raise ValueError("URI must be provided.")
        
        start_time = perf_counter()

        logger.info(
            "Resource read started | server=%s | uri=%s",
            server_name,
            uri
        )

        try:
            client = self.connection_manager.get_connection(server_name)

            contents = await client.read_resource(uri)

            duration = perf_counter() - start_time

            logger.info(
                "Resource read successful | server=%s | uri=%s | content_blocks=%d | duration=%.3fs",
                server_name,
                uri,
                len(contents),
                duration
            )

            return contents

        except Exception:
            duration = perf_counter() - start_time

            logger.exception(
                "Resource read failed | server=%s | uri=%s | duration=%.3fs",
                server_name,
                uri,
                duration
            )

            raise

    async def read_resource_template(
        self,
        server_name: str,
        uri_template: str,
        parameters: dict[str, str | int | float] | None = None
    ):
        """Resolve and read an MCP resource template."""

        if not uri_template or not uri_template.strip():
            raise ValueError("uri_template must be provided.")
        
        parameters = parameters or {}

        template_variables = set(get_template_variables(uri_template))
        provided_variables = set(parameters.keys())
        
        missing = template_variables - provided_variables
        unexpected = provided_variables - template_variables

        if missing:
            raise ValueError(
                f"Missing template parameters: {missing}"
            )

        if unexpected:
            raise ValueError(
                f"Unexpected template parameters: {unexpected}"
            )

        string_parameters = {
            key: str(value)
            for key, value in parameters.items()
        }
        
        uri = expand(uri_template, string_parameters)
        logger.info(
            "Resource template resolved | server=%s | uri=%s",
            server_name,
            uri
        )

        return await self.read_resource(server_name, uri)