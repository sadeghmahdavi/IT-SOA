
import asyncio
from fastmcp import Client


async def main():
    # Connect to Order MCP Server
    async with Client("http://127.0.0.1:8101/mcp") as order_client:
        order_tools = await order_client.list_tools()
        print("\nORDER MCP TOOLS:")
        for tool in order_tools:
            print(f"- {tool.name}")

    # Connect to Inventory MCP Server
    async with Client("http://127.0.0.1:8102/mcp") as inventory_client:
        inventory_tools = await inventory_client.list_tools()
        print("\nINVENTORY MCP TOOLS:")
        for tool in inventory_tools:
            print(f"- {tool.name}")

        # Test inventory tool
        result = await inventory_client.call_tool(
            "check_stock",
            {"product_id": "P100"}
        )

        print("\nINVENTORY TEST:")
        print(result.structured_content)


if __name__ == "__main__":
    asyncio.run(main())
