"""Inventory business logic, independent of the MCP transport."""

from collections.abc import Mapping
from typing import TypedDict


DEFAULT_STOCK: dict[str, int] = {
    "P100": 10,
    "P200": 5,
    "P300": 0,
}


class StockLevel(TypedDict):
    """Available quantity for one product."""

    product_id: str
    available_quantity: int


class Reservation(TypedDict):
    """Result of a successful stock reservation."""

    product_id: str
    reserved_quantity: int
    remaining_stock: int
    status: str


class InventoryServiceError(Exception):
    """Base class for inventory rules that a caller can report to a client."""


class InvalidProductIdError(InventoryServiceError):
    """Raised when a product ID is missing or blank."""


class UnknownProductError(InventoryServiceError):
    """Raised when a product ID is not in the inventory."""


class InvalidQuantityError(InventoryServiceError):
    """Raised when a reservation quantity is not a positive integer."""


class InsufficientStockError(InventoryServiceError):
    """Raised when a reservation would reduce stock below zero."""


class InventoryService:
    """Check and reserve stock held in memory.

    The constructor copies the supplied stock map, so callers can reuse the
    sample data without sharing mutations between service instances.
    """

    def __init__(self, stock: Mapping[str, int] | None = None) -> None:
        source = DEFAULT_STOCK if stock is None else stock
        self._stock: dict[str, int] = {}
        for product_id, quantity in source.items():
            if not isinstance(product_id, str) or not product_id.strip():
                raise InvalidProductIdError("Product ID must be a non-empty string.")
            if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
                raise InvalidQuantityError(
                    f"Initial stock for '{product_id}' cannot be negative."
                )
            self._stock[product_id] = quantity

    def check_stock(self, product_id: str) -> StockLevel:
        """Return the product ID and the quantity still available."""
        normalized_product_id = self._require_known_product(product_id)
        return StockLevel(
            product_id=normalized_product_id,
            available_quantity=self._stock[normalized_product_id],
        )

    def reserve_stock(self, product_id: str, quantity: int) -> Reservation:
        """Reserve ``quantity`` units when enough stock is available.

        Available stock is reduced by the reserved amount. The method refuses
        the request instead of letting the balance become negative.
        """
        normalized_quantity = self._require_positive_quantity(quantity)
        normalized_product_id = self._require_known_product(product_id)
        available = self._stock[normalized_product_id]
        if normalized_quantity > available:
            raise InsufficientStockError(
                f"Insufficient stock for '{normalized_product_id}': "
                f"requested {normalized_quantity}, available {available}."
            )

        remaining = available - normalized_quantity
        if remaining < 0:
            raise InsufficientStockError(
                f"Reservation of {normalized_quantity} for '{normalized_product_id}' "
                "would make inventory negative."
            )

        self._stock[normalized_product_id] = remaining
        return Reservation(
            product_id=normalized_product_id,
            reserved_quantity=normalized_quantity,
            remaining_stock=remaining,
            status="RESERVED",
        )

    def _require_known_product(self, product_id: str) -> str:
        if not isinstance(product_id, str) or not product_id.strip():
            raise InvalidProductIdError("Product ID must be a non-empty string.")
        normalized = product_id.strip()
        if normalized not in self._stock:
            raise UnknownProductError(f"Unknown product '{normalized}'.")
        return normalized

    @staticmethod
    def _require_positive_quantity(quantity: int) -> int:
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise InvalidQuantityError("Quantity must be a positive integer.")
        return quantity
