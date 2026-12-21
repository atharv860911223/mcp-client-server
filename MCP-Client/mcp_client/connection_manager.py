import logging
from contextlib import AsyncExitStack
from time import perf_counter
import time
from datetime import datetime, timezone
import asyncio
from fastmcp import Client

from .connection_models import HealthStatus, ConnectionRecord, ConnectionState, RecoveryRecord
from .config import AppConfig
from .transport_factory import build_transport


logger = logging.getLogger(__name__)
# This creates a logger named:
# mcp_client.connection_manager

class ConnectionManager:

    def __init__(self, config: AppConfig):
        self.config = config
        self.connections: dict[str, ConnectionRecord] = {
            server_name: ConnectionRecord()
            for server_name in config.servers
        }
        self._locks = {
            name: asyncio.Lock()
            for name in config.servers
        }
    def _get_record(self, server_name: str) -> ConnectionRecord:
        """Retrieve a server's connection record."""

        if server_name not in self.connections:
            raise ValueError(f"Unknown server: {server_name}")

        return self.connections[server_name]

    def get_connection_state(self, server_name: str) -> ConnectionState:
        """Get the current connection state."""

        record = self._get_record(server_name)

        return record.state

    def get_connection(self, server_name: str) -> Client:
        """Retrieve an active MCP client."""

        record = self._get_record(server_name)

        if record.state != ConnectionState.CONNECTED or record.client is None:
            raise RuntimeError(
                f"Server '{server_name}' is not connected."
            )

        return record.client
    
    async def connect(self, server_name: str) -> Client:

        self._get_record(server_name)

        async with self._locks[server_name]:
            return await self._connect_locked(server_name)

    async def _connect_locked(self, server_name: str):
        """Connect to an MCP server."""

        record = self._get_record(server_name)

        if record.stack is not None or record.client is not None:
            raise RuntimeError(
                f"Previous connection resources still exist for '{server_name}'. "
                "Retry disconnection before establishing a new connection."
            )
        
        if record.state == ConnectionState.CONNECTED:
            if record.client is not None and record.stack is not None:
                return record.client

            raise RuntimeError(
                    f"Inconsistent connection state for '{server_name}'."
                )
        
        
        record.state = ConnectionState.CONNECTING
        stack = AsyncExitStack()
        client = None
        start_time = perf_counter()

        logger.info(
            "Connecting to MCP server | server=%s",
            server_name
        )
        try:

            transport = build_transport(self.config.servers[server_name])
            client = Client(transport)
            await stack.enter_async_context(client)

            record.client = client
            record.stack = stack
            record.state = ConnectionState.CONNECTED
            record.connected_at = datetime.now(timezone.utc)
            record.last_error = None

            record.health_status = HealthStatus.UNKNOWN
            record.last_health_check_at = None
            record.last_health_latency_ms = None
            record.last_health_error = None
            record.consecutive_health_failures = 0
            duration = perf_counter() - start_time
            logger.info(
                "Connected to MCP server | server=%s | duration=%.3fs",
                server_name,
                duration
            )

            return client

        except BaseException as exc:
            try:
                await stack.aclose()

            except BaseException:
                record.stack = stack
                record.client = client
                logger.exception(
                    "Failed to clean up partial connection | server=%s",
                    server_name
                )
            else:
                record.client = None
                record.stack = None

            record.connected_at = None
            if isinstance(exc, asyncio.CancelledError):
                record.state = (
                    ConnectionState.FAILED
                    if record.stack is not None
                    else ConnectionState.DISCONNECTED
                )
                record.last_error = "Connection attempt cancelled."

            else:
                record.state = ConnectionState.FAILED
                record.last_error = f"{type(exc).__name__}: {exc}"

            raise


    async def disconnect(self, server_name: str):

        self._get_record(server_name)

        async with self._locks[server_name]:

            await self._disconnect_locked(server_name)

    async def _disconnect_locked(self, server_name: str):
        """Disconnect from an MCP server."""

        record = self._get_record(server_name)

        if record.stack is None:
            record.client = None
            record.connected_at = None
            record.state = ConnectionState.DISCONNECTED
            record.last_error = None

            logger.debug(
                "No active connection to close | server=%s",
                server_name
            )
            return
        
        record.state = ConnectionState.DISCONNECTING

        logger.info(
            "Disconnecting from MCP server | server=%s",
            server_name
        )

        try:
            
            await record.stack.aclose()

        except BaseException as exc:
            record.connected_at = None
            record.state = ConnectionState.FAILED
            record.last_error = f"{type(exc).__name__}: {exc}"
            logger.exception(
                "Disconnection failed | server=%s",
                server_name
            )

            raise

        else:
            record.client = None
            record.stack = None
            record.connected_at = None
            record.state = ConnectionState.DISCONNECTED
            record.last_error = None
            record.consecutive_health_failures = 0

            logger.info(
                "Disconnected from MCP server | server=%s",
                server_name
            )

    async def disconnect_all(self):
        """Disconnect from all active MCP servers."""
        errors = []
        for server_name in list(self.connections):
            try:
                await self.disconnect(server_name)
            except Exception as exc:
                errors.append(
                    RuntimeError(
                        f"Failed to disconnect '{server_name}': {exc}"
                    )
                )
        if errors:
            raise ExceptionGroup(
                "Some MCP servers failed to disconnect",
                [error for _, error in errors]
            )
        logger.info("All MCP servers disconnected successfully.")

    async def check_health(self, server_name: str, timeout: float = 5.0 ) -> bool:
        
        self._get_record(server_name)
        
        if timeout <= 0:
            raise ValueError("Health check timeout must be positive.")
        
        async with self._locks[server_name]:
            record = self._get_record(server_name)
            if (
                record.state != ConnectionState.CONNECTED
                or record.client is None
            ):
                raise RuntimeError(
                    f"Server '{server_name}' is not connected."
                )
            
            """Check whether a connected MCP server is responding."""

            start_time = time.perf_counter()

            try:
                # Send a lightweight MCP request.
                await asyncio.wait_for(
                    record.client.list_tools(),
                    timeout=timeout
                )

            except TimeoutError:
                record.health_status = HealthStatus.UNHEALTHY
                record.last_health_error = (
                    f"Health check timed out after {timeout} seconds."
                )
                record.consecutive_health_failures += 1
                logger.warning(
                    "Health check timed out for server '%s'",
                    server_name
                )

                return False

            except Exception as exc:
                record.health_status = HealthStatus.UNHEALTHY
                record.last_health_error = f"{type(exc).__name__}: {exc}"
                record.consecutive_health_failures += 1
                logger.exception(
                    "Health check failed for server '%s'",
                    server_name
                )

                return False

            else:
                record.health_status = HealthStatus.HEALTHY
                record.last_health_error = None
                record.consecutive_health_failures = 0
                logger.info(
                    "Health check successful for server '%s'",
                    server_name
                )

                return True

            finally:
                record.last_health_check_at = datetime.now(timezone.utc)

                record.last_health_latency_ms = (
                    time.perf_counter() - start_time
                ) * 1000

    async def reconnect(self, server_name: str) -> Client:

        self._get_record(server_name)

        async with self._locks[server_name]:

            await self._disconnect_locked(server_name)

            client = await self._connect_locked(server_name)

            return client
                
