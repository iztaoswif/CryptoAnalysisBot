from abc import ABC, abstractmethod
from models import TradeData
from collections import deque
from logic import analyze_price_spike


class TradeAnalyzer(ABC):
    @abstractmethod
    def analyze(
        self,
        trade_data: TradeData
    ) -> bool:
        ...


class SpikeAnalyzer(TradeAnalyzer):
    def __init__(self) -> None:
        self.windows: dict[str, deque[TradeData]] = {}

    def analyze(
        self,
        trade_data: TradeData
    ) -> bool:
        symbol = trade_data.symbol
        if symbol not in self.windows:
            self.windows[symbol] = deque()

        return analyze_price_spike(
            trade_data,
            self.windows[symbol]
        )


ANALYZERS: dict[int, TradeAnalyzer] = {
    1: SpikeAnalyzer()
}
