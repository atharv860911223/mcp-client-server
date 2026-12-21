import asyncio
import logging

from datetime import datetime, timezone, timedelta

from .connection_manager import ConnectionManager
from .connection_models import RecoveryRecord


logger = logging.getLogger(__name__)


class RecoveryManager:

    def __init__(
        self,
        connection_manager: ConnectionManager,
        max_attempts: int = 3,
        base_delay: float = 2.0,
        max_delay: float = 30.0,
        cooldown_seconds: float = 60.0,
        health_timeout: float = 5.0
    ):

        # Validate configuration.
        self.connection_manager = connection_manager

        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.cooldown_seconds = cooldown_seconds
        self.health_timeout = health_timeout

        self.recovery_records = {
            name: RecoveryRecord()
            for name in connection_manager.connections
        }

        # Independent recovery locks for each server.
        self._locks = {
            name: asyncio.Lock()
            for name in connection_manager.connections
        }

        def _get_recovery_record(self, server_name: str) -> RecoveryRecord:

            if server_name not in self.recovery_records:
                raise ValueError(
                    f"Unknown server: {server_name}"
                )
            
            record = self.recovery_records[server_name]
            return record
        
        def _get_retry_delay(self, attempt: int) -> float:
            
            delay = min(self.base_delay*(2**(attempt-1)), self.max_delay)
            return delay

        async def recover(self, server_name: str) -> bool: 
            recovery_record = self._get_recovery_record(server_name)

            async with self._locks[server_name]:
                now = datetime.now(timezone.utc)
                if (
                    recovery_record.cooldown_until is not None
                    and now < recovery_record.cooldown_until
                ):
                    logger.info(
                        "Recovery cooldown active for '%s'",
                        server_name
                    )
                    return False
                recovery_record.cooldown_until = None
                recovery_record.is_recovering = True
                recovery_record.attempts_in_last_cycle = 0 
                try:

                    for attempt in range(1, self.max_attempts + 1):

                        recovery_record.attempts_in_last_cycle = attempt
                        recovery_record.last_attempt_at = datetime.now(timezone.utc)
                        try:

                            await self.connection_manager.reconnect(server_name)

                            is_healthy = await self.connection_manager.check_health(
                                server_name=server_name,
                                timeout=self.health_timeout
                            )

                            if not is_healthy:
                                connection_record = (
                                    self.connection_manager.connections[server_name]
                                )

                                raise RuntimeError(
                                    connection_record.last_health_error
                                    or "Post-reconnection health check failed."
                                )

                            # Recovery successful.
                            recovery_record.last_error = None
                            recovery_record.cooldown_until = None

                            logger.info(
                                "Recovery successful for '%s' on attempt %d",
                                server_name,
                                attempt
                            )

                            return True

                        except asyncio.CancelledError:
                            raise

                        except Exception as exc:

                            recovery_record.last_error = (
                                f"{type(exc).__name__}: {exc}"
                            )

                            logger.warning(
                                "Recovery attempt %d/%d failed for '%s': %s",
                                attempt,
                                self.max_attempts,
                                server_name,
                                recovery_record.last_error
                            )

                            # No need to sleep after the final attempt.
                            if attempt < self.max_attempts:

                                delay = self._get_retry_delay(attempt)

                                await asyncio.sleep(delay)

                    # All attempts exhausted.
                    recovery_record.cooldown_until = (
                        datetime.now(timezone.utc)
                        + timedelta(seconds=self.cooldown_seconds)
                    )

                    logger.error(
                        "Recovery exhausted for '%s'. Cooldown started.",
                        server_name
                    )

                    return False

                finally:
                    recovery_record.is_recovering = False