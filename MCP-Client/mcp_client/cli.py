import logging
import shlex
import json
from typing import Any
from datetime import datetime, timezone

from .connection_manager import ConnectionManager
from .discovery import DiscoveryManager
from .tool_executor import ToolExecutor
from .prompt_manager import PromptManager
from .resource_manager import ResourceManager
from .connection_models import ConnectionState, HealthStatus
from .health_monitor import HealthMonitor
from .recovery_manager import RecoveryManager

logger = logging.getLogger(__name__)


class MCPCLI:

    def __init__(
        self,
        connection_manager: ConnectionManager,
        discovery_manager: DiscoveryManager,
        tool_executor: ToolExecutor,
        prompt_manager: PromptManager,
        resource_manager: ResourceManager,
        recovery_manager: RecoveryManager
    ):
        self.connection_manager = connection_manager
        self.discovery_manager = discovery_manager
        self.tool_executor = tool_executor
        self.resource_manager = resource_manager
        self.prompt_manager = prompt_manager
        self._progress_line_open = False
        self.recovery_manager = recovery_manager
        self.health_monitor = HealthMonitor(
            connection_manager=self.connection_manager,
            recovery_manager=self.recovery_manager
        )

    async def handle_command(self, command: str):
        """Parse and execute CLI commands."""

        parts = shlex.split(command)

        if not parts:
            return

        action = parts[0].lower()
        args = parts[1:]

        if action == "help":
            self.show_help()

        elif action == "servers":
            self.show_status()

        elif action == "connect":
            if len(args) != 1:
                raise ValueError("Usage: connect <server_name>")

            await self.connect_server(args[0])

        elif action == "disconnect":
            if len(args) != 1:
                raise ValueError("Usage: disconnect <server_name>")

            await self.disconnect_server(args[0])

        elif action == "disconnect-all":
            await self.connection_manager.disconnect_all()
            print("All servers disconnected.")

        elif action == "tools":
            if len(args) != 1:
                raise ValueError("Usage: tools <server_name>")

            await self.list_tools(args[0])

        elif action == "resources":
            if len(args) != 1:
                raise ValueError("Usage: resources <server_name>")

            await self.list_resources(args[0])

        elif action == "templates":
            if len(args) != 1:
                raise ValueError("Usage: templates <server_name>")

            await self.list_resource_templates(args[0])

        elif action == "prompts":
            if len(args) != 1:
                raise ValueError("Usage: prompts <server_name>")

            await self.list_prompts(args[0])

        elif action == "call":
            
            if len(args) != 3:
                raise ValueError(
                    "Usage: call <server_name> <tool_name> '<json_arguments>'"
                )

            try:
                arguments = json.loads(args[2])
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON arguments: {e}") from e

            if not isinstance(arguments, dict):
                raise ValueError("Tool arguments must be a JSON object.")

            await self.call_tool(
                server_name=args[0],
                tool_name=args[1],
                arguments=arguments
            )
        
        elif action == "read":
            
            if len(args) != 2:
                raise ValueError(
                    "Usage: read <server_name> <uri> "
                )
            await self.read_resource(
                server_name=args[0],
                uri=args[1]
            )
    
        elif action == "read-template":

            if len(args) != 3:
                raise ValueError(
                    "Usage: read-template <server_name> <uri-template> '<json_parameters>'"
                )
            try:
                parameters = json.loads(args[2])
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON parameters: {e}") from e
            
            if not isinstance(parameters, dict):
                raise ValueError("uri-template parameters must be a JSON object.")
            
            await self.read_resource_template(
                server_name=args[0],
                uri_template=args[1],
                parameters=parameters
            )            
        
        elif action == "prompt":

            if len(args) != 3:
                raise ValueError(
                    "Usage: prompt <server_name> <prompt_name> '<json_arguments>'"
                )
            try:
                arguments = json.loads(args[2])
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON parameters: {e}") from e
            
            if not isinstance(arguments, dict):
                raise ValueError("prompt arguments must be a JSON object.")
            
            await self.get_prompt(
                server_name=args[0],
                prompt_name=args[1],
                arguments=arguments
            )   
        
        elif action == "health":
            if len(args) > 1:
                raise ValueError(
                    "Usage for specific server: health <server_name>.\n"
                    "Usage for all server: health."
                )
            elif len(args) == 1:
                await self.check_health(server_name=args[0])
            else:
                await self.check_health()
        
        elif action == "reconnect":
            if len(args) != 1:
                raise ValueError(
                    "Usage: reconnect <server_name>."
                )
            
            await self.reconnect(server_name=args[0])
        
        elif action == "monitor":
            if len(args) != 1:
                raise ValueError(
                    "Usage: monitor start/stop/status."
                )
            await self.monitor_control(action=args[0])

        else:
            print(f"Unknown command: {action}")
            print("Type 'help' to see available commands.")


    async def monitor_control(self, action: str):
        if action == "start":
            if self.health_monitor.is_running:
                print("Health Monitoring is already running.")
                return

            self.health_monitor.start()
            print("Health Monitoring: STARTED")
        elif action == "stop":
            if not self.health_monitor.is_running:
                print("Health Monitoring is not running.")
                return

            await self.health_monitor.stop()
            print("Health Monitoring: STOPPED")
        elif action == "status":
            status = (
                "RUNNING" 
                if self.health_monitor.is_running
                else "STOPPED"
            )

            print("\nHealth Monitor Status")
            print(f"Monitoring: {status}")
            print(
                f"Check interval: "
                f"{self.health_monitor.interval_seconds} seconds"
            )
            print(
                f"Check timeout: "
                f"{self.health_monitor.timeout_seconds} seconds"
            )
            print(
                f"Failure threshold: "
                f"{self.health_monitor.failure_threshold}"
            )
            connected_servers = [
                name
                for name, record
                in self.connection_manager.connections.items()
                if record.state == ConnectionState.CONNECTED
            ]

            print(f"Connected servers: {len(connected_servers)}")

        else: 
            print("Monitor has no command {action}")

    async def run(self):
        """Start the interactive CLI."""

        print("\nWelcome to MCP Client!")
        print("Type 'help' to see available commands.\n")

        try:
            while True:
                try:
                    command = input("MCP> ").strip()

                    if not command:
                        continue

                    if command.lower() in ("exit", "quit"):
                        break

                    await self.handle_command(command)

                except Exception as e:
                    logger.exception("CLI command failed")
                    print(f"Error: {type(e).__name__}: {e}")

        except (KeyboardInterrupt, EOFError):
            print("\nShutting down MCP Client...")

        finally:
           
            await self.shutdown()
    
    @staticmethod
    def _format_duration(total_seconds: int) -> str:
        """Format a duration into a readable string."""

        days, remainder = divmod(total_seconds, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, seconds = divmod(remainder, 60)

        if days:
            return f"{days}d {hours:02}h {minutes:02}m {seconds:02}s"

        return f"{hours:02}h {minutes:02}m {seconds:02}s"


    def show_status(self):
        """Display detailed status of all configured MCP servers."""

        print("\nMCP Server Status")

        connections = self.connection_manager.connections

        if not connections:
            print("No servers configured.")
            return

        now = datetime.now(timezone.utc)

        for name, record in connections.items():

            server_config = self.connection_manager.config.servers[name]

            print(f"\n{name}")
            print(f"  Transport: {server_config.transport}")
            print(f"  State: {record.state.value}")

            if record.state == ConnectionState.CONNECTED:

                if record.connected_at is not None:

                    connected_at = record.connected_at

                    # Compatibility with any older naive timestamps.
                    if connected_at.tzinfo is None:
                        connected_at = connected_at.replace(
                            tzinfo=timezone.utc
                        )

                    total_seconds = max(
                        0,
                        int((now - connected_at).total_seconds())
                    )

                    print(f"  Connected since: {connected_at:%Y-%m-%d %H:%M:%S} UTC")
                    print(
                        f"  Connected for: "
                        f"{self._format_duration(total_seconds)}"
                    )

                else:
                    print("  Connection timestamp: unavailable")

            if record.last_error:
                print(f"  Last error: {record.last_error}")


    async def connect_server(self, server_name: str):
        """Connect to an MCP server."""

        await self.connection_manager.connect(server_name)

        print(f"Connected to '{server_name}'.")


    async def disconnect_server(self, server_name: str):
        """Disconnect from an MCP server."""

        await self.connection_manager.disconnect(server_name)

        print(f"Disconnected from '{server_name}'.")

    async def list_tools(self, server_name: str):
        """Display tools exposed by a server."""

        tools = await self.discovery_manager.list_tools(server_name)

        print(f"\nTools on {server_name}:")

        for tool in tools:
            print(f"\nName: {tool.name}")
            print(f"Description: {tool.description}")
            print(f"Input schema: {tool.input_schema}")


    async def list_resources(self, server_name: str):
        """Display resources exposed by a server."""

        resources = await self.discovery_manager.list_resources(server_name)

        print(f"\nResources on {server_name}:")

        for resource in resources:
            print(f"\nName: {resource.name}")
            print(f"URI: {resource.uri}")


    async def list_resource_templates(self, server_name: str):
        """Display resource templates."""

        templates = await self.discovery_manager.list_resource_templates(
            server_name
        )

        print(f"\nResource templates on {server_name}:")

        for template in templates:
            print(f"\nName: {template.name}")
            print(f"URI template: {template.uri_template}")


    async def list_prompts(self, server_name: str):
        """Display prompts exposed by a server."""

        prompts = await self.discovery_manager.list_prompts(server_name)

        print(f"\nPrompts on {server_name}:")

        for prompt in prompts:
            print(f"\nName: {prompt.name}")
            print(f"Description: {prompt.description}")
            print(f"Arguments: {prompt.arguments}")

    async def show_progress(
        progress: float,
        total: float | None,
        message: str | None
    ):
        if total is not None and total > 0:
            percentage = (progress / total) * 100

            print(
                f"Progress: {percentage:.1f}% "
                f"({progress}/{total}) - {message or ''}"
            )
        else:
            print(f"Progress: {progress} - {message or ''}")

    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: dict
    ):
        """Execute an MCP tool."""

        self._progress_line_open = False

        try:
            result = await self.tool_executor.execute_tool(
                server_name=server_name,
                tool_name=tool_name,
                arguments=arguments,
                progress_handler=self.display_progress
            )

        finally:
            if self._progress_line_open:
                print()
                self._progress_line_open = False

        print("\nTool execution result:")

        if result.structured_content is not None:
            print(
                json.dumps(
                    result.structured_content,
                    indent=2,
                    default=str
                )
            )
        elif result.data is not None:
            print(result.data)
        else:
            for content in result.content:
                if hasattr(content, "text"):
                    print(content.text)
                else:
                    print(content)

    def display_resource_contents(self, contents):
        """Display MCP resource contents."""

        print("\nResource Contents:")

        if not contents:
            print("No content returned.")
            return

        for index, content in enumerate(contents, start=1):

            print(f"\n--- Content {index} ---")

            if hasattr(content, "text"):
                print(content.text)

            elif hasattr(content, "blob"):
                mime_type = (
                    getattr(content, "mimeType", None)
                    or getattr(content, "mime_type", None)
                    or "unknown"
                )

                print("Binary resource received.")
                print(f"MIME type: {mime_type}")
                print(f"Payload length: {len(content.blob)}")

            else:
                print(content)
        
    async def read_resource(
        self,
        server_name: str,
        uri: str
    ):
        """Read and display an MCP resource."""
        contents = await self.resource_manager.read_resource(
            server_name = server_name,
            uri = uri
        )
        self.display_resource_contents(contents)

        return contents


    async def read_resource_template(
        self,
        server_name: str,
        uri_template: str,
        parameters: dict[str, str | int | float]
    ):
        """Resolve and read an MCP resource template."""
        contents = await self.resource_manager.read_resource_template(
            server_name = server_name,
            uri_template = uri_template,
            parameters = parameters
        )
        self.display_resource_contents(contents)

        return contents

    async def get_prompt(
        self,
        server_name: str,
        prompt_name: str,
        arguments: dict[str, Any] | None = None
    ):
        """Retrieve and display a rendered MCP prompt."""
        result = await self.prompt_manager.get_prompt(
            server_name=server_name,
            prompt_name=prompt_name,
            arguments=arguments
        )

        print("\nRendered Prompt:")

        for index, message in enumerate(result.messages, start=1):

            print(f"\n--- Message {index} ---")
            print(f"Role: {message.role}")

            content = message.content

            if hasattr(content, "text"):
                print(f"Content: {content.text}")
            else:
                print(f"Content: {content}")

    async def display_progress(
        self,
        progress: float,
        total: float | None,
        message: str | None
    ):
        """Display tool execution progress in the terminal."""

        if total is not None and total > 0:

            percentage = min(progress / total, 1.0) * 100

            width = 30
            filled = int(width * percentage / 100)

            bar = "█" * filled + "░" * (width - filled)

            output = (
                f"[{bar}] {percentage:5.1f}% "
                f"({progress:g}/{total:g})"
            )

        else:
            output = f"Progress: {progress:g}"

        if message:
            output += f" | {message}"

        print(f"\r\033[K{output}", end="", flush=True)

        self._progress_line_open = True

        if total is not None and total > 0 and progress >= total:
            print()
            self._progress_line_open = False

    def display_health(self, name: str, record):
        """Display health information for a server."""

        print(f"\n{name}")
        print(f"  Connection: {record.state.value}")

        if record.health_status == HealthStatus.UNKNOWN:
            print("  Health: not checked")
            return

        print(f"  Health: {record.health_status.value}")

        if record.last_health_latency_ms is not None:
            print(f"  Latency: {record.last_health_latency_ms:.2f} ms")

        if record.last_health_error:
            print(f"  Error: {record.last_health_error}")

    async def check_health(self, server_name: str | None = None):

        connections = self.connection_manager.connections

        if not connections:
            print("No servers configured.")
            return

        if server_name:
            if server_name not in connections:
                print(f"Server '{server_name}' is not configured.")
                return

            record = connections[server_name]

            if record.state == ConnectionState.CONNECTED:
                await self.connection_manager.check_health(server_name)

            self.display_health(server_name, record)

        else:
            print("\nMCP Health Check")

            for name, record in connections.items():

                if record.state == ConnectionState.CONNECTED:
                    await self.connection_manager.check_health(name)

                self.display_health(name, record)

    async def reconnect(self, server_name: str):
        connections = self.connection_manager.connections

        if not connections:
            print("No servers configured.")
            return

        if server_name not in connections:
            print(f"Server '{server_name}' is not configured.")
            return

        print(f"Reconnecting to {server_name}...")
        
        try:
            await self.connection_manager.reconnect(server_name)

        except Exception as exc:
            print(
                f"Failed to reconnect to {server_name}.\n"
                f"Reason: {type(exc).__name__}: {exc}"
            )
        else:
            print(f"Successfully reconnected to {server_name}.")

    def show_help(self):
        """Display available CLI commands."""

        commands = {
            "help": "Show available commands",
            "servers": "List configured MCP servers",
            "connect <server>": "Connect to a server",
            "disconnect <server>": "Disconnect from a server",
            "disconnect-all": "Disconnect all servers",
            "tools <server>": "Discover server tools",
            "resources <server>": "Discover server resources",
            "templates <server>": "Discover resource templates",
            "prompts <server>": "Discover server prompts",
            "exit": "Exit the application"
        }

        print("\nAvailable commands:\n")

        for command, description in commands.items():
            print(f"{command:<30} {description}")
            
    async def shutdown(self):

        logger.info("Starting MCP client shutdown")

        errors = []

        try:
            await self.health_monitor.stop()

        except Exception as exc:
            errors.append(exc)
            logger.exception("Failed to stop health monitor")

        try:
            await self.connection_manager.disconnect_all()

        except Exception as exc:
            errors.append(exc)
            logger.exception("Failed to disconnect MCP servers")

        if errors:
            raise ExceptionGroup(
                "MCP client shutdown encountered errors.",
                errors
            )

        logger.info("MCP client shutdown completed")