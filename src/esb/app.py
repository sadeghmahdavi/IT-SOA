"""FastAPI entrypoint for the ESB."""

from json import JSONDecodeError

from fastapi import FastAPI, HTTPException, Request

from esb.core.message import Message
from esb.core.router import RouteNotFoundError, Router
from esb.core.sequence import Sequence
from esb.mediators.logging_mediator import LoggingMediator
from esb.mediators.transformation_mediator import TransformationMediator
from esb.mediators.validation_mediator import ValidationError, ValidationMediator

ORDER_REQUIRED_FIELDS = ["product_id", "quantity"]


def build_router() -> Router:
    """Register the services exposed by this version of the bus."""
    order_sequence = Sequence(
        [
            LoggingMediator(),
            ValidationMediator(required_fields=ORDER_REQUIRED_FIELDS),
            TransformationMediator(),
        ]
    )
    router = Router()
    router.register("order", order_sequence)
    return router


def create_app() -> FastAPI:
    """Build the HTTP API that fronts the router."""
    application = FastAPI(title="IT-SOA ESB")
    esb_router = build_router()
    application.state.router = esb_router

    @application.post("/api/inventory")
    async def route_inventory(request: Request):
        import httpx

        body = await request.json()

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "http://127.0.0.1:8202/process",
                json=body,
            )

        if response.status_code >= 400:
            raise HTTPException(
                status_code=response.status_code,
                detail=response.text,
            )

        return response.json()


    @application.post("/api/{service_name}")
    async def handle_service(service_name: str, request: Request) -> dict:
        """Accept a JSON body, run the service sequence, and return the message."""
        try:
            body = await request.json()
        except JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Request body must be valid JSON") from exc

        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="Request body must be a JSON object")

        message = Message(
            payload=body,
            metadata={"service": service_name},
        )
        try:
            processed = esb_router.route(service_name, message)
        except RouteNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValidationError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        return processed.to_dict()

    return application


app = create_app()
