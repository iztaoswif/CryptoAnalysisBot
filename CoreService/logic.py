from collections import deque
from models import TradeData


def analyze_price_spike(
    new_data: TradeData,
    window: deque[TradeData]
) -> bool:
    WINDOW_MS = 60_000
    SPIKE_THRESHOLD = 0.01

    window.append(new_data)
    
    while (
        len(window) > 1
        and new_data.timestamp - window[0].timestamp > WINDOW_MS
    ):
        window.popleft()

    new_price = new_data.price
    old_price = window[0].price
    try:
        return abs(new_price - old_price) / old_price > SPIKE_THRESHOLD

    except ZeroDivisionError:
        return True
