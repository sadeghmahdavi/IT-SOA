"""Mediator that normalizes payload values."""

from typing import Any

from esb.core.mediator import Mediator
from esb.core.message import Message


class TransformationMediator(Mediator):
    """Normalize payload data before it is returned to the caller.

    String values are trimmed. ``quantity`` is converted to an integer so
    later services can rely on a single numeric type.
    """

    def mediate(self, message: Message) -> Message:
        normalized: dict[str, Any] = {}
        for key, value in message.payload.items():
            if isinstance(value, str):
                value = value.strip()
            normalized[key] = value

        if "quantity" in normalized:
            normalized["quantity"] = self._to_int(normalized["quantity"])

        return message.set_payload(normalized)

    @staticmethod
    def _to_int(value: Any) -> int:
        if isinstance(value, bool) or not isinstance(value, (int, float, str)):
            raise ValueError("quantity must be an integer")
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            if not value.is_integer():
                raise ValueError("quantity must be an integer")
            return int(value)
        try:
            return int(value)
        except ValueError as exc:
            raise ValueError("quantity must be an integer") from exc
