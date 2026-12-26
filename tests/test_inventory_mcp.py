"""MCP client tests for the inventory server.

Each test builds a new FastMCP server around a new InventoryService loaded
with the sample catalog, so reservations cannot leak between tests.
"""

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from mcp_servers.inventory.server import create_inventory_server
from mcp_servers.inventory.service import InventoryService


def _client() -> Client:
    return Client(create_inventory_server(InventoryService()))


@pytest.mark.asyncio
async def test_check_existing_product_stock() -> None:
    async with _client() as client:
        result = await client.call_tool("check_stock", {"product_id": "P100"})

    assert result.structured_content == {"product_id": "P100", "available_quantity": 10}


@pytest.mark.asyncio
async def test_unknown_product() -> None:
    async with _client() as client:
        with pytest.raises(ToolError, match="Unknown product 'MISSING'"):
            await client.call_tool("check_stock", {"product_id": "MISSING"})


@pytest.mark.asyncio
async def test_successful_stock_reservation() -> None:
    async with _client() as client:
        reserved = await client.call_tool(
            "reserve_stock",
            {"product_id": "P100", "quantity": 4},
        )
        remaining = await client.call_tool("check_stock", {"product_id": "P100"})

    assert reserved.structured_content == {
        "product_id": "P100",
        "reserved_quantity": 4,
        "remaining_stock": 6,
        "status": "RESERVED",
    }
    assert remaining.structured_content["available_quantity"] == 6


@pytest.mark.asyncio
async def test_insufficient_inventory() -> None:
    async with _client() as client:
        with pytest.raises(ToolError, match="Insufficient stock"):
            await client.call_tool(
                "reserve_stock",
                {"product_id": "P200", "quantity": 6},
            )
        stock = await client.call_tool("check_stock", {"product_id": "P200"})

    assert stock.structured_content["available_quantity"] == 5


@pytest.mark.asyncio
@pytest.mark.parametrize("quantity", [0, -2])
async def test_invalid_quantity(quantity: int) -> None:
    async with _client() as client:
        with pytest.raises(ToolError, match="positive integer"):
            await client.call_tool(
                "reserve_stock",
                {"product_id": "P100", "quantity": quantity},
            )
        stock = await client.call_tool("check_stock", {"product_id": "P100"})

    assert stock.structured_content["available_quantity"] == 10


@pytest.mark.asyncio
async def test_inventory_never_becomes_negative() -> None:
    async with _client() as client:
        with pytest.raises(ToolError, match="Insufficient stock"):
            await client.call_tool(
                "reserve_stock",
                {"product_id": "P300", "quantity": 1},
            )
        empty = await client.call_tool("check_stock", {"product_id": "P300"})

        exhausted = await client.call_tool(
            "reserve_stock",
            {"product_id": "P200", "quantity": 5},
        )
        with pytest.raises(ToolError, match="Insufficient stock"):
            await client.call_tool(
                "reserve_stock",
                {"product_id": "P200", "quantity": 1},
            )
        depleted = await client.call_tool("check_stock", {"product_id": "P200"})

    assert empty.structured_content["available_quantity"] == 0
    assert exhausted.structured_content["remaining_stock"] == 0
    assert depleted.structured_content["available_quantity"] == 0
