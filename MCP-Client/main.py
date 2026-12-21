import asyncio
from pathlib import Path
import logging

from mcp.shared.exceptions import MCPError
from mcp_client.config import load_config
from fastmcp.exceptions import ToolError
from mcp_client.cli import MCPCLI

from mcp_client.connection_manager import ConnectionManager
from mcp_client.discovery import DiscoveryManager
from mcp_client.tool_executor import ToolExecutor
from mcp_client.resource_manager import ResourceManager
from mcp_client.prompt_manager import PromptManager
from mcp_client.recovery_manager import RecoveryManager

BASE_DIR = Path(__file__).resolve().parent

async def main():

    config = load_config(BASE_DIR / "config" / "servers.json")

    connection_manager = ConnectionManager(config)
    discovery_manager = DiscoveryManager(connection_manager)
    tool_executor = ToolExecutor(connection_manager)
    resource_manager = ResourceManager(connection_manager)
    prompt_manager = PromptManager(connection_manager)
    recovery_manager = RecoveryManager(connection_manager)
    cli = MCPCLI(
        connection_manager=connection_manager,
        discovery_manager=discovery_manager,
        tool_executor=tool_executor,
        resource_manager=resource_manager,
        prompt_manager=prompt_manager,
        recovery_manager=recovery_manager
    )

    await cli.run()

if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    asyncio.run(main())
