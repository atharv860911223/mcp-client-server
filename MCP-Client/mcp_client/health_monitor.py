import asyncio
import logging

from .connection_models import ConnectionState
from .connection_manager import ConnectionManager


logger = logging.getLogger(__name__)


class HealthMonitor:

    def __init__(
        self,
        connection_manager: ConnectionManager,
        interval_seconds: float = 30.0,
        timeout_seconds: float = 5.0
    ):

        if interval_seconds <= 0:
            raise ValueError("Monitoring interval must be positive.")

        if timeout_seconds <= 0:
            raise ValueError("Health check timeout must be positive.")

        self.connection_manager = connection_manager
        self.interval_seconds = interval_seconds
        self.timeout_seconds = timeout_seconds

        self._task: asyncio.Task | None = None

    @property
    def is_running(self) -> bool:
        return (
            self._task is not None
            and not self._task.done()
        )

    def start(self):
        """Start background health monitoring."""

        if self.is_running:
            return

        self._task = asyncio.create_task(
            self._monitor_loop(),
            name="mcp-health-monitor"
        )

    async def stop(self):
        """Stop background health monitoring."""

        if self._task is None:
            return

        self._task.cancel()

        try:
            await self._task

        except asyncio.CancelledError:
            pass

        finally:
            self._task = None

    async def _monitor_loop(self):
        """Periodically check all connected servers."""

        while True:

            connections = self.connection_manager.connections

            for name, record in list(connections.items()):

                if record.state != ConnectionState.CONNECTED:
                    continue

                try:
                    await self.connection_manager.check_health(
                        server_name=name,
                        timeout=self.timeout_seconds
                    )

                except asyncio.CancelledError:
                    raise

                except Exception:
                    logger.exception(
                        "Monitoring failed for server '%s'",
                        name
                    )

            await asyncio.sleep(self.interval_seconds)