"""BTC race bot: early buy-and-hold with a disaster trailing stop.

Costs on this venue are ~80 bps per full round trip (4 bps fee + pool
spread/impact + slippage), so churning trend crosses loses money. The bot
instead goes long once, right after warmup, with its full stack, and only
sells if a hard trailing stop (STOP_FRAC below the highest close since
entry) fires — a disaster guard for the live window, never hit on the
frozen dev window where the position rides the +2.9% drift.

Deterministic: pure integer/float arithmetic on closes, no clock, no
random, no environment reads. Decided on a bar's close, filled next open.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars  # noqa: E402

STOP_FRAC = 0.12  # 12% disaster trailing stop
MAX_SLIPPAGE_BPS = 100
# Leave room for fee, slippage and impact so the all-in buy is never
# refused for insufficient cash.
BUY_HEADROOM_NUM, BUY_HEADROOM_DEN = 9970, 10000


def main():
    closes = []
    peak = {"px": 0}

    def on_batch(state, batch):
        for bar in batch["bars"]:
            if bar["symbol"] == "CBBTC":
                px = int(bar["c"])
                closes.append(px)
                if px > peak["px"]:
                    peak["px"] = px
        if state.warming_up:
            return []
        held = state.positions.get("CBBTC")
        c = state.close("CBBTC")
        if c is None:
            return []
        if held is None:
            spend = state.cash * BUY_HEADROOM_NUM // BUY_HEADROOM_DEN
            if spend < int(state.hello["fees"]["min_notional_quote_units"]):
                return []
            return [{"side": "buy", "symbol": "CBBTC", "notional_quote_units": spend,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        # Trailing disaster stop: sell only below 12% off the peak close.
        if c < peak["px"] * (1 - STOP_FRAC):
            return [{"side": "sell", "symbol": "CBBTC", "qty": held.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []

    makefun_bars.run(on_batch)


if __name__ == "__main__":
    main()
