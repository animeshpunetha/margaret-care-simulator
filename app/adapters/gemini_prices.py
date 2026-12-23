"""Gemini prices, used to estimate what a session costs.

US dollars per million tokens, paid tier, checked on 23 December 2026:
https://ai.google.dev/gemini-api/docs/pricing
"""

_PRICES = {  # model: (input, output)
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "gemini-3.5-flash": (1.50, 9.00),
}


def cost_usd(model: str, tokens_in: int, tokens_out: int) -> float | None:
    """The cost, or None if this model's price is not listed above."""
    if model not in _PRICES:
        return None
    price_in, price_out = _PRICES[model]
    return (tokens_in * price_in + tokens_out * price_out) / 1_000_000
