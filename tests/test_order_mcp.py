"""MCP client tests for the order server.

Each test builds a new FastMCP server around a new OrderService, so the
in-memory orders from one test are never visible to another.
"""

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from mcp_servers.order.server import create_order_server
from mcp_servers.order.service import OrderService


def _client() -> Client:
    return Client(create_order_server(OrderService()))


@pytest.mark.asyncio
async def test_successful_order_creation() -> None:
    async with _client() as client:
        result = await client.call_tool(
            "create_order",
            {"product_id": "P100", "quantity": 2},
        )

    order = result.structured_content
    assert order["product_id"] == "P100"
    assert order["quantity"] == 2
    assert order["status"] == "PENDING"
    assert isinstance(order["order_id"], str)
    assert order["order_id"]


@pytest.mark.asyncio
async def test_retrieve_existing_order() -> None:
    async with _client() as client:
        created = await client.call_tool(
            "create_order",
            {"product_id": "P200", "quantity": 1},
        )
        fetched = await client.call_tool(
            "get_order",
            {"order_id": created.structured_content["order_id"]},
        )

    assert fetched.structured_content == created.structured_content


@pytest.mark.asyncio
async def test_unknown_order_id() -> None:
    async with _client() as client:
        with pytest.raises(ToolError, match="does not exist"):
            await client.call_tool("get_order", {"order_id": "missing-order"})


@pytest.mark.asyncio
@pytest.mark.parametrize("quantity", [0, -3])
async def test_invalid_quantity(quantity: int) -> None:
    async with _client() as client:
        with pytest.raises(ToolError, match="positive integer"):
            await client.call_tool(
                "create_order",
                {"product_id": "P100", "quantity": quantity},
            )
