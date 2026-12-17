from .connection_manager import ConnectionManager

class DiscoveryManager:
    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager

    async def list_tools(self, server_name: str):
        """Discover tools exposed by a server."""
        client = self.connection_manager.get_connection(server_name)

        tools = await client.list_tools()

        return tools

    async def list_resources(self, server_name: str):
        """Discover resources exposed by a server."""
        client = self.connection_manager.get_connection(server_name)

        resources = await client.list_resources()

        return resources

    async def list_resource_templates(self, server_name: str):
        """Discover resource templates exposed by a server."""
        client = self.connection_manager.get_connection(server_name)

        resource_templates = await client.list_resource_templates()

        return resource_templates

    async def list_prompts(self, server_name: str):
        """Discover prompts exposed by a server."""
        client = self.connection_manager.get_connection(server_name)

        prompts = await client.list_prompts()

        return prompts