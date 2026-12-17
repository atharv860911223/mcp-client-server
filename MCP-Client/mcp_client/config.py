from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, AnyHttpUrl, Discriminator

class StdioServerConfig(BaseModel):
    """Configuration for a local STDIO server."""
    model_config = ConfigDict(extra= "forbid")

    transport: Literal["stdio"]
    command: str
    args: list[str] = Field(default_factory=list)
    cwd: Path | None
    env: dict[str, str] = Field(default_factory=dict)

class HttpServerConfig(BaseModel):
    """Configuration for a remote Streamable HTTP server."""

    model_config = ConfigDict(extra="forbid")

    transport: Literal["http"]
    url: AnyHttpUrl
    headers: dict[str, str] = Field(default_factory=dict)

ServerConfig = Annotated[
    StdioServerConfig | HttpServerConfig,
    Field(discriminator="transport")
]

class AppConfig(BaseModel):
    """Application configration."""
    servers: dict[str, ServerConfig] = Field(default_factory=dict)

def load_config(config_path: Path) -> AppConfig:
    """Load and validate the server configuration."""
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    servers = AppConfig.model_validate_json(config_path.read_text())
    return servers
    