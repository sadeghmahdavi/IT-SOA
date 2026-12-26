"""Service name to sequence lookup."""

from esb.core.message import Message
from esb.core.sequence import Sequence


class RouteNotFoundError(LookupError):
    """Raised when no sequence is registered for a service name."""

    def __init__(self, service_name: str) -> None:
        self.service_name = service_name
        super().__init__(f"Unknown service: {service_name}")


class Router:
    """Registry of service routes.

    Each service name maps to one sequence. The router does not process
    the message itself; it selects the sequence and lets that sequence run.
    """

    def __init__(self) -> None:
        self._routes: dict[str, Sequence] = {}

    def register(self, service_name: str, sequence: Sequence) -> None:
        """Bind ``service_name`` to ``sequence``."""
        self._routes[service_name] = sequence

    def get_sequence(self, service_name: str) -> Sequence:
        """Return the sequence registered for ``service_name``."""
        try:
            return self._routes[service_name]
        except KeyError as exc:
            raise RouteNotFoundError(service_name) from exc

    def route(self, service_name: str, message: Message) -> Message:
        """Execute the sequence registered for ``service_name``."""
        return self.get_sequence(service_name).execute(message)
