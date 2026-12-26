"""Message envelope passed between mediators."""

from typing import Any


class Message:
    """Holds the data a mediator reads and updates.

    payload is the business content of the request.
    headers carries transport information such as content type.
    metadata stores bus-internal details that are not part of the payload.
    """

    def __init__(
        self,
        payload: dict[str, Any] | None = None,
        headers: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.payload: dict[str, Any] = dict(payload or {})
        self.headers: dict[str, Any] = dict(headers or {})
        self.metadata: dict[str, Any] = dict(metadata or {})

    def set_payload(self, payload: dict[str, Any]) -> "Message":
        """Replace the payload with a new dictionary."""
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dictionary")
        self.payload = dict(payload)
        return self

    def update_payload(self, updates: dict[str, Any]) -> "Message":
        """Merge fields into the current payload."""
        if not isinstance(updates, dict):
            raise TypeError("updates must be a dictionary")
        self.payload.update(updates)
        return self

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable view of the message."""
        return {
            "payload": self.payload,
            "headers": self.headers,
            "metadata": self.metadata,
        }
