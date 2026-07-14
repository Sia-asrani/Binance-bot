"""defining the shape of data, what does the binance site require:
Orders: Symbol, Side, Type, Quantity, Price
Choice: BUY/SELL
Constraints: q>0, and LIMIT set
ensure JSON & Pythonic compatibility -> what to send back"""

from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, model_validator


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_MARKET = "STOP_MARKET"

class OrderRequest(BaseModel):
    symbol: str = Field(..., pattern=r"^[A-Z0-9]{3,20}$")
    side: Side
    type: OrderType
    quantity: float = Field(..., gt=0)
    price: Optional[float] = Field(None, gt=0)
    stop_price: Optional[float] = Field(None, gt=0)
    time_in_force: Optional[str] = None

    @model_validator(mode="after")
    def _check_conditional_fields(self) -> "OrderRequest":
        if self.type == OrderType.LIMIT and self.price is None:
            raise ValueError("LIMIT orders require --price")
        if self.type == OrderType.STOP_MARKET and self.stop_price is None:
            raise ValueError("STOP_MARKET orders require --stop-price")
        if self.type == OrderType.LIMIT and self.time_in_force is None:
            self.time_in_force = "GTC"
        return self
    
class OrderResponse(BaseModel):
    order_id: int = Field(alias="orderId")
    symbol: str
    status: str
    client_order_id: str = Field(alias="clientOrderId")
    price: str = "0"
    avg_price: str = Field("0", alias="avgPrice")
    orig_qty: str = Field(alias="origQty")
    executed_qty: str = Field(alias="executedQty")
    type: str
    side: str
    time_in_force: str = Field("GTC", alias="timeInForce")

    model_config = {"populate_by_name": True}


class APIError(BaseModel):
    code: int
    msg: str
