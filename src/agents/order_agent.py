
import json
import httpx
from fastapi import FastAPI, HTTPException
from fastmcp import Client

from src.agents.gemini_client import ask_gemini

app = FastAPI(title="Order Agent")

ORDER_MCP_URL = "http://127.0.0.1:8101/mcp"
ESB_URL = "http://127.0.0.1:8000"


@app.post("/order")
async def create_order(request: dict):
    user_message = request.get("message", "")

    if not user_message:
        raise HTTPException(400, "message is required")

    # Gemini extracts structured order information.
    prompt = f"""
    Extract the product_id and quantity from this order request.
    Return ONLY valid JSON in this format:
    {{"product_id": "P100", "quantity": 2}}

    If information is missing, use null.
    User request: {user_message}
    """

    try:
        data = json.loads(ask_gemini(prompt))
        product_id = data["product_id"]
        quantity = int(data["quantity"])

        if not product_id or quantity <= 0:
            raise ValueError("Invalid order information")

    except Exception as exc:
        raise HTTPException(
            400,
            f"Could not understand order: {exc}",
        ) from exc

    # Send inventory request through the ESB.
    async with httpx.AsyncClient(timeout=90) as client:
        inventory_response = await client.post(
            f"{ESB_URL}/api/inventory",
            json={
                "product_id": product_id,
                "quantity": quantity,
            },
        )

    if inventory_response.status_code >= 400:
        raise HTTPException(502, inventory_response.text)

    inventory = inventory_response.json()

    if not inventory.get("success"):
        return {
            "status": "REJECTED",
            "product_id": product_id,
            "inventory": inventory,
        }

    # Create order through Order MCP Server.
    async with Client(ORDER_MCP_URL) as mcp:
        result = await mcp.call_tool(
            "create_order",
            {
                "product_id": product_id,
                "quantity": quantity,
            },
        )

    return {
        "status": "CREATED",
        "order": result.structured_content,
        "inventory": inventory,
    }
