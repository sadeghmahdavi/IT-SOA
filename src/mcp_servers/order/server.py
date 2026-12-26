"""Order MCP server.

Run this module directly to serve the order tools over Streamable HTTP:

    python -m mcp_servers.order.server
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_ROOT = Path(__file__).resolve().parents[2]
if str(_SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(_SRC_ROOT))

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_servers.order.service import OrderRecord, OrderService, OrderServiceError

ORDER_HOST = "127.0.0.1"
ORDER_PORT = 8101
ORDER_PATH = "/mcp"


def create_order_server(service: OrderService | None = None) -> FastMCP:
    """Build an Order MCP server bound to ``service``.

    A new :class:`OrderService` is used when ``service`` is omitted. Tests pass
    their own instance so each test starts with an empty order store.
    """
    order_service = OrderService() if service is None else service
    server = FastMCP(
        name="Order MCP Server",
        instructions=(
            "Creates orders and retrieves them by ID. "
            "A new order is stored with status PENDING."
        ),
    )

    @server.tool
    def create_order(product_id: str, quantity: int) -> OrderRecord:
        """Create an order for a product.

        The product ID must be a non-empty string and the quantity must be a
        positive integer. The new order is stored in memory with status PENDING.

        Args:
            product_id: Identifier of the product to order.
            quantity: Number of units to order.
        """
        try:
            return order_service.create_order(product_id, quantity)
        except OrderServiceError as exc:
            raise ToolError(str(exc)) from exc

    @server.tool
    def get_order(order_id: str) -> OrderRecord:
        """Return one stored order.

        Args:
            order_id: Identifier returned by create_order.
        """
        try:
            return order_service.get_order(order_id)
        except OrderServiceError as exc:
            raise ToolError(str(exc)) from exc

    return server


mcp = create_order_server()


def main() -> None:
    """Serve the order tools at http://127.0.0.1:8101/mcp."""
    mcp.run(transport="http", host=ORDER_HOST, port=ORDER_PORT, path=ORDER_PATH)


if __name__ == "__main__":
    main()
