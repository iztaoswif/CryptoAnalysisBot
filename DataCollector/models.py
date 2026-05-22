from pydantic import BaseModel


class TradeData(BaseModel):
    symbol: str
    price: float
    timestamp: int
