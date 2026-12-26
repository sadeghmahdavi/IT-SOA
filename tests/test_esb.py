"""Tests for the ESB core and the order HTTP route."""

from fastapi.testclient import TestClient

from esb.app import app, build_router
from esb.core.mediator import Mediator
from esb.core.message import Message
from esb.core.sequence import Sequence
from esb.mediators.logging_mediator import LoggingMediator
from esb.mediators.transformation_mediator import TransformationMediator
from esb.mediators.validation_mediator import ValidationMediator

client = TestClient(app)


def test_successful_order_request() -> None:
    response = client.post(
        "/api/order",
        json={"product_id": "SKU-1", "quantity": 2},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["payload"]["product_id"] == "SKU-1"
    assert body["payload"]["quantity"] == 2
    assert body["metadata"]["service"] == "order"


def test_missing_required_field() -> None:
    response = client.post("/api/order", json={"product_id": "SKU-1"})

    assert response.status_code == 400
    assert "quantity" in response.json()["detail"]


def test_unknown_service() -> None:
    response = client.post(
        "/api/shipping",
        json={"product_id": "SKU-1", "quantity": 1},
    )

    assert response.status_code == 404
    assert "shipping" in response.json()["detail"]


def test_quantity_conversion_to_integer() -> None:
    response = client.post(
        "/api/order",
        json={"product_id": " SKU-9 ", "quantity": " 4 "},
    )

    assert response.status_code == 200
    payload = response.json()["payload"]
    assert payload["product_id"] == "SKU-9"
    assert payload["quantity"] == 4
    assert isinstance(payload["quantity"], int)


def test_sequential_mediator_execution() -> None:
    call_order: list[str] = []

    class RecordingMediator(Mediator):
        def __init__(self, name: str) -> None:
            self.name = name

        def mediate(self, message: Message) -> Message:
            call_order.append(self.name)
            seen = list(message.payload.get("seen", []))
            seen.append(self.name)
            message.update_payload({"seen": seen, "last": self.name})
            return message

    sequence = Sequence(
        [
            RecordingMediator("logging"),
            RecordingMediator("validation"),
            RecordingMediator("transformation"),
        ]
    )
    result = sequence.execute(Message(payload={"product_id": "SKU-1"}))

    assert call_order == ["logging", "validation", "transformation"]
    assert result.payload["seen"] == ["logging", "validation", "transformation"]
    assert result.payload["last"] == "transformation"

    order_sequence = build_router().get_sequence("order")
    assert [type(mediator).__name__ for mediator in order_sequence.mediators] == [
        "LoggingMediator",
        "ValidationMediator",
        "TransformationMediator",
    ]
    assert isinstance(order_sequence.mediators[0], LoggingMediator)
    assert isinstance(order_sequence.mediators[1], ValidationMediator)
    assert isinstance(order_sequence.mediators[2], TransformationMediator)
