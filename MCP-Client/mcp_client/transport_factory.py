from fastmcp.client.transports import (
    StdioTransport, StreamableHttpTransport
)

from .config import (
    ServerConfig,
    StdioServerConfig,
    HttpServerConfig
)

def build_transport(config: ServerConfig) -> StdioTransport | StreamableHttpTransport:
    """Build an MCP transport from server configuration."""
    if isinstance(config, StdioServerConfig):
        transport = StdioTransport(
            command=config.command,
            args=config.args,
            env=config.env,
            cwd=config.cwd
        )
        return transport
    elif isinstance(config, HttpServerConfig):
        str(config.url)
        transport = StreamableHttpTransport(
            url=config.url,
            headers=config.headers
        )
        return transport
    else:
        raise TypeError(f"Unsupported configuration type: {type(config)}")
    