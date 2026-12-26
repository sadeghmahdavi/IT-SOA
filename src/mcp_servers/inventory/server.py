"""Inventory MCP server.

Run this module directly to serve the inventory tools over Streamable HTTP:

    python -m mcp_servers.inventory.server
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_ROOT = Path(__file__).resolve().parents[2]
if str(_SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(_SRC_ROOT))

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_servers.inventory.service import (
    InventoryService,
    InventoryServiceError,
    Reservation,
    StockLevel,
)

INVENTORY_HOST = "127.0.0.1"
INVENTORY_PORT = 8102
INVENTORY_PATH = "/mcp"


def create_inventory_server(service: InventoryService | None = None) -> FastMCP:
    """Build an Inventory MCP server bound to ``service``.

    A new :class:`InventoryService` loaded with the sample catalog is used when
    ``service`` is omitted. Tests pass their own instance so reservations in one
    test cannot change the stock seen by another test.
    """
    inventory_service = InventoryService() if service is None else service
    server = FastMCP(
        name="Inventory MCP Server",
        instructions=(
            "Checks product stock and reserves units. "
            "A reservation is refused when it would make stock negative."
        ),
    )

    @server.tool
    def check_stock(product_id: str) -> StockLevel:
        """Return the available quantity of a product.

        Args:
            product_id: Identifier of the product to look up.
        """
        try:
            return inventory_service.check_stock(product_id)
        except InventoryServiceError as exc:
            raise ToolError(str(exc)) from exc

    @server.tool
    def reserve_stock(product_id: str, quantity: int) -> Reservation:
        """Reserve units of a product and reduce its available stock.

        The quantity must be a positive integer. The reservation is rejected
        when the product is unknown or the requested quantity exceeds the
        available stock.

        Args:
            product_id: Identifier of the product to reserve.
            quantity: Number of units to reserve.
        """
        try:
            return inventory_service.reserve_stock(product_id, quantity)
        except InventoryServiceError as exc:
            raise ToolError(str(exc)) from exc

    return server


mcp = create_inventory_server()


def main() -> None:
    """Serve the inventory tools at http://127.0.0.1:8102/mcp."""
    mcp.run(
        transport="http",
        host=INVENTORY_HOST,
        port=INVENTORY_PORT,
        path=INVENTORY_PATH,
    )


if __name__ == "__main__":
    main()
