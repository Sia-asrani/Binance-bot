"""validated models -> API client
this file is an async orders manager"""

from __future__ import annotations

import logging

from .client import BinanceClient
from .models import OrderRequest, OrderResponse, OrderType

log = logging.getLogger("trading_bot")


async def execute_order(client: BinanceClient, req: OrderRequest) -> OrderResponse:
    """Build API params from the validated request, execute, and return typed response."""
    params: dict = {
        "symbol": req.symbol,
        "side": req.side.value,
        "type": req.type.value,
        "quantity": str(req.quantity),
    }
    if req.type == OrderType.LIMIT:
        params["price"] = str(req.price)
        params["timeInForce"] = req.time_in_force or "GTC"
    elif req.type == OrderType.STOP_MARKET:
        params["stopPrice"] = str(req.stop_price)

    raw = await client.place_order(params)
    log.info("Order response: %s", raw)
    return OrderResponse.model_validate(raw)

#testing order execution
# if __name__ == "__main__":
#     import asyncio
#     from .config import Config

#     async def test_order():
#         cfg = Config()
#         async with BinanceClient(cfg.api_key, cfg.api_secret, cfg.base_url) as client:
#             #safe validated order
#             req = OrderRequest(
#                 symbol="BTCUSDT", 
#                 side="BUY", 
#                 type="MARKET", 
#                 quantity=0.001
#             )
#             print(f"Sending request: {req.model_dump()}")
            
#             try:
#                 res = await execute_order(client, req)
#                 print(f"Order executed! Status: {res.status}, ID: {res.order_id}")
#             except Exception as e:
#                 print(f"Execution failed: {e}")

#     asyncio.run(test_order())