import asyncio
import logging

from .connection_models import ConnectionState, RecoveryRecord
from .connection_manager import ConnectionManager
from .recovery_manager import RecoveryManager

logger = logging.getLogger(__name__)

class HealthMonitor:

    def __init__(
        self,
        connection_manager: ConnectionManager,
        recovery_manager: RecoveryManager,
        interval_seconds: float = 30.0,
        timeout_seconds: float = 5.0,
        failure_threshold: int = 3
    ):

        if interval_seconds <= 0:
            raise ValueError("Monitoring interval must be positive.")

        if timeout_seconds <= 0:
            raise ValueError("Health check timeout must be positive.")

        if failure_threshold <= 0:
            raise ValueError("Failure threshold must be positive.")

        self.connection_manager = connection_manager
        self.interval_seconds = interval_seconds
        self.timeout_seconds = timeout_seconds
        self.failure_threshold = failure_threshold
        self._task: asyncio.Task | None = None
        self.recovery_manager = recovery_manager
        self._recovery_tasks: dict[str, asyncio.Task] = {}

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

        if self._task is not None:

            self._task.cancel()

            try:
                await self._task

            except asyncio.CancelledError:
                pass
            
            except Exception:
                logger.exception("Health monitor terminated unexpectedly")

            finally:
                self._task = None

        recovery_tasks = list(self._recovery_tasks.values())

        if recovery_tasks:
            results = await asyncio.gather(
                *recovery_tasks,
                return_exceptions=True
            )
            for result in results:
                if isinstance(result, BaseException):
                    logger.error(
                        "Recovery task terminated with an error",
                        exc_info=(
                            type(result),
                            result,
                            result.__traceback__
                        )
                    )

    async def _monitor_loop(self):
        """Periodically check all connected servers."""

        while True:

            connections = self.connection_manager.connections

            for name, record in list(connections.items()):

                task = self._recovery_tasks.get(name)

                if task is not None and not task.done():
                    continue

                recovery_record = self.recovery_manager.recovery_records[name]

                now = datetime.now(timezone.utc)
                cooldown_until = recovery_record.cooldown_until
                if cooldown_until is not None:

                    if now < cooldown_until:
                        continue

                    if record.state == ConnectionState.FAILED:
                        self._schedule_recovery(name)
                        continue

                # Clear expired cooldown for other states.
                recovery_record.cooldown_until = None
                
                if record.state != ConnectionState.CONNECTED:
                    continue

                try:
                    is_healthy = await self.connection_manager.check_health(
                        server_name=name,
                        timeout=self.timeout_seconds
                    )
                    record = self.connection_manager.connections[name]
                    if (
                        not is_healthy
                        and record.consecutive_health_failures >= self.failure_threshold
                    ):
                        self._schedule_recovery(name)

                except asyncio.CancelledError:
                    raise

                except Exception:
                    logger.exception(
                        "Monitoring failed for server '%s'",
                        name
                    )

            await asyncio.sleep(self.interval_seconds)
    async def _run_recovery(self, server_name: str):
        current_task = asyncio.current_task()
        try:
            recovered = await self.recovery_manager.recover(server_name)
            if recovered:
                logger.info(
                    "Automatic recovery successful for '%s'",
                    server_name
                )
            else:
                logger.warning(
                    "Automatic recovery exhausted for '%s'",
                    server_name
                )
        except asyncio.CancelledError:
            logger.info(
                "Recovery task cancelled for '%s'",
                server_name
            )
            raise

        except Exception:
            logger.exception(
                "Unexpected recovery error for '%s'",
                server_name
            )
        finally:
            if self._recovery_tasks.get(server_name) is current_task:
                del self._recovery_tasks[server_name]


    def _schedule_recovery(self, server_name: str):
        existing_task = self._recovery_tasks.get(server_name)

        if existing_task is not None and not existing_task.done():
            return

        task = asyncio.create_task(
            self._run_recovery(server_name),
            name=f"recovery-{server_name}"
        )

        self._recovery_tasks[server_name] = task