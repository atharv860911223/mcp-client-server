from fastmcp import (FastMCP, Context)
import asyncio
mcp = FastMCP("MCPClientTestServer")


# ----------------------------
# TOOLS
# ----------------------------

@mcp.tool
def add_numbers(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b


@mcp.tool
def greet(name: str) -> str:
    """Generate a greeting for a person."""
    return f"Hello, {name}!"

@mcp.tool
async def slow_operation(delay: float) -> str:
    """Simulate a long-running operation."""

    await asyncio.sleep(delay)

    return f"Completed after {delay} seconds."

@mcp.tool
async def process_items(items: list[str], ctx: Context) -> dict:
    """Process items while reporting progress."""

    total = len(items)
    results = []

    for i, item in enumerate(items, start=1):
        await asyncio.sleep(0.5)

        results.append(item.upper())

        await ctx.report_progress(
            progress=i,
            total=total,
            message=f"Processed {item}"
        )

    return {
        "processed": len(results),
        "results": results
    }

from fastmcp.exceptions import ToolError


@mcp.tool
def divide(a: float, b: float) -> float:
    """Divide two numbers."""

    if b == 0:
        raise ToolError(
            "Cannot divide by zero. Provide a non-zero divisor."
        )

    return a / b

# ----------------------------
# RESOURCES
# ----------------------------

@mcp.resource("demo://server-info")
def get_server_info() -> dict:
    """Get information about this MCP server."""
    return {
        "name": "MCPClientTestServer",
        "version": "1.0",
        "status": "running"
    }

# ----------------------------
# RESOURCE TEMPLATES
# ----------------------------

@mcp.resource("users://{user_id}/profile")
def get_user_profile(user_id: int) -> dict:
    """Get a user's profile using their ID."""
    return {
        "user_id": user_id,
        "username": f"user_{user_id}",
        "status": "active"
    }


# ----------------------------
# PROMPTS
# ----------------------------

@mcp.prompt
def summarize_text(text: str) -> str:
    """Generate a prompt for summarizing text."""
    return f"Summarize the following text:\n\n{text}"



if __name__ == "__main__":
    mcp.run()