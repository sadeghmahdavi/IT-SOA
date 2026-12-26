
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastmcp import Client
from src.agents.gemini_client import ask_gemini

app = FastAPI(title="Inventory Agent")

MCP_URL = "http://127.0.0.1:8102/mcp"


class InventoryRequest(BaseModel):
    product_id: str
    quantity: int


@app.post("/process")
async def process_inventory(request: InventoryRequest):
    if request.quantity <= 0:
        raise HTTPException(400, "Quantity must be positive")

    async with Client(MCP_URL) as mcp:
        stock_result = await mcp.call_tool(
            "check_stock",
            {"product_id": request.product_id},
        )
        stock = stock_result.structured_content
        available = stock["available_quantity"]

        decision = ask_gemini(
            f"""
            You are an inventory agent.
            Product: {request.product_id}
            Requested quantity: {request.quantity}
            Available quantity: {available}

            Answer only with APPROVE or REJECT.
            APPROVE only if available quantity is sufficient.
            """
        ).strip().upper()

        if "APPROVE" not in decision or "REJECT" in decision:
            return {
                "success": False,
                "message": "Insufficient stock",
                "available_quantity": available,
            }

        reserve_result = await mcp.call_tool(
            "reserve_stock",
            {
                "product_id": request.product_id,
                "quantity": request.quantity,
            },
        )

        return {
            "success": True,
            "message": "Stock reserved successfully",
            "reservation": reserve_result.structured_content,
        }
