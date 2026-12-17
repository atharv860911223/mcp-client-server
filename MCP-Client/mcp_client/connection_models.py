from enum import Enum
from dataclasses import dataclass
from datetime import datetime

from contextlib import AsyncExitStack
from fastmcp import Client


class ConnectionState(str, Enum):

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTING = "disconnecting"
    FAILED = "failed"

class HealthStatus(str, Enum):

    UNKNOWN = "unknown"
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"

@dataclass
class ConnectionRecord:

    state: ConnectionState = ConnectionState.DISCONNECTED

    client: Client | None = None
    stack: AsyncExitStack | None = None

    connected_at: datetime | None = None
    last_error: str | None = None
    
    health_status: HealthStatus = HealthStatus.UNKNOWN
    last_health_check_at: datetime | None = None
    last_health_latency_ms: float | None = None
    last_health_error: str | None = None