# MCP Servers

This project exposes two business services as [Model Context Protocol (MCP)](https://modelcontextprotocol.io) servers. MCP is a standard way for a client to discover and call tools on a server. A tool is a named operation with typed arguments and a typed result. The client speaks MCP; it does not need a custom REST contract for each service.

Both servers use FastMCP 2.x and the Streamable HTTP transport. Streamable HTTP carries MCP messages over HTTP, so a client connects to a URL instead of launching the server as a local subprocess.

The servers do not replace the ESB. They are separate processes that a later integration step can call.

## Order server

The order server accepts new orders and looks them up. It stores orders in memory and does not check inventory. Every new order starts with status `PENDING`.

| Tool | Arguments | Result |
| --- | --- | --- |
| `create_order` | `product_id: str`, `quantity: int` | Order ID, product ID, quantity, and status `PENDING` |
| `get_order` | `order_id: str` | The stored order |

`create_order` rejects a blank product ID and a quantity that is not a positive integer. `get_order` returns a clear error when the order ID is unknown. Restarting the process clears the order store.

- Host: `127.0.0.1`
- Port: `8101`
- Connection URL: `http://127.0.0.1:8101/mcp`

## Inventory server

The inventory server checks stock and reserves units. It starts with this catalog:

| Product | Available units |
| --- | --- |
| P100 | 10 |
| P200 | 5 |
| P300 | 0 |

| Tool | Arguments | Result |
| --- | --- | --- |
| `check_stock` | `product_id: str` | Product ID and available quantity |
| `reserve_stock` | `product_id: str`, `quantity: int` | Reservation status `RESERVED`, reserved quantity, and remaining stock |

`check_stock` returns an error for an unknown product. `reserve_stock` rejects a quantity that is not a positive integer, an unknown product, and any request larger than the available stock. A refused reservation does not change the balance, so stock never becomes negative. Restarting the process restores the sample catalog.

- Host: `127.0.0.1`
- Port: `8102`
- Connection URL: `http://127.0.0.1:8102/mcp`

## Why the servers are independent

Each server is its own Python process, listens on its own port, and owns its own data. The order server can accept an order while the inventory server is stopped, and a stock reservation does not create an order. Their business rules are also separate from the MCP tool definitions: `service.py` decides what is valid, and `server.py` only publishes those operations as MCP tools. A later agent or ESB flow can call one URL, the other, or both, without either server importing the other.

## Run the servers

From the project root, with the project virtual environment active:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

Start each server in its own terminal:

```bash
PYTHONPATH=src python -m mcp_servers.order.server
```

```bash
PYTHONPATH=src python -m mcp_servers.inventory.server
```

The same modules can be started by file path:

```bash
python src/mcp_servers/order/server.py
python src/mcp_servers/inventory/server.py
```

Each command blocks and serves MCP at the connection URL above. Stop a server with Ctrl+C.
