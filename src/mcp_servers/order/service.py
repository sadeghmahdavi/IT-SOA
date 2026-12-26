"""Order business logic, independent of the MCP transport."""

from typing import TypedDict
from uuid import uuid4


class OrderRecord(TypedDict):
    """Stored representation of one order."""

    order_id: str
    product_id: str
    quantity: int
    status: str


class OrderServiceError(Exception):
    """Base class for order rules that a caller can report to a client."""


class InvalidProductIdError(OrderServiceError):
    """Raised when a product ID is missing or blank."""


class InvalidQuantityError(OrderServiceError):
    """Raised when a quantity is not a positive integer."""


class OrderNotFoundError(OrderServiceError):
    """Raised when an order ID is not in the store."""


class OrderService:
    """Create and look up orders in an in-memory store.

    Each instance owns its own dictionary, so tests and separate server
    processes do not share orders.
    """

    def __init__(self) -> None:
        self._orders: dict[str, OrderRecord] = {}

    def create_order(self, product_id: str, quantity: int) -> OrderRecord:
        """Store a new order with status ``PENDING`` and return a copy of it."""
        normalized_product_id = self._require_product_id(product_id)
        normalized_quantity = self._require_positive_quantity(quantity)
        order = OrderRecord(
            order_id=str(uuid4()),
            product_id=normalized_product_id,
            quantity=normalized_quantity,
            status="PENDING",
        )
        self._orders[order["order_id"]] = order
        return dict(order)

    def get_order(self, order_id: str) -> OrderRecord:
        """Return a copy of the order identified by ``order_id``."""
        if not isinstance(order_id, str) or not order_id.strip():
            raise OrderNotFoundError("Order ID is required.")
        try:
            order = self._orders[order_id]
        except KeyError as exc:
            raise OrderNotFoundError(f"Order '{order_id}' does not exist.") from exc
        return dict(order)

    @staticmethod
    def _require_product_id(product_id: str) -> str:
        if not isinstance(product_id, str) or not product_id.strip():
            raise InvalidProductIdError("Product ID must be a non-empty string.")
        return product_id.strip()

    @staticmethod
    def _require_positive_quantity(quantity: int) -> int:
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise InvalidQuantityError("Quantity must be a positive integer.")
        return quantity
