"""Parameter sweep for the EMA bot against the TRUE cost model.

Costs per round trip (from RULES.txt): 4 bps fee + 2 bps slippage + price
impact a/D from the pool depth. A full-size (1000 USDC) trade on the frozen
depth pays about 7 bps of impact, so a round trip is about 13 bps all-in;
we model 26 bps to be safe. A trade must expect to catch a move bigger
than that to be worth taking.

Reads the dev window bars from the kit dataset (CBBTC.ndjson.gz via the
same derivation grade-local uses) and scores each candidate on both halves
of the window. Only candidates positive on BOTH halves are robust.
"""
import gzip
import json
import os
import sys

KIT = "/opt/makefun/work/btc-race-24h-20261201-1800/btc-race-24h-20261201-1800-kit"
BARS = os.path.join(KIT, "dataset", "bars", "CBBTC.ndjson.gz")
FEE_BPS = 4.0
SLIP_BPS = 2.0
IMPACT_BPS = 7.0          # 1000 USDC on the frozen depth
RT_COST = (FEE_BPS + SLIP_BPS + IMPACT_BPS) / 1e4   # ~13 bps


def load_closes():
    closes = []
    with gzip.open(BARS, "rt") as f:
        for line in f:
            bar = json.loads(line)
            closes.append(int(bar["c"]))
    return closes


def ema_series(vals, span):
    if len(vals) < span:
        return None
    e = sum(vals[:span]) / span
    k = 2.0 / (span + 1)
    out = [e]
    for v in vals[span:]:
        e = e + k * (v - e)
        out.append(e)
    return out


def run_candidate(closes, fast, slow, enter_bars, exit_bars, min_sep_bps):
    """The debounced bot, simulated. Returns (pnl_frac, trades, halves)."""
    n = len(closes)
    half = n // 2
    e_fast = ema_series(closes, fast)
    e_slow = ema_series(closes, slow)
    if e_fast is None or e_slow is None:
        return None
    cash = 1000.0
    qty = 0.0
    sig = False
    above = 0
    trades = 0
    entry_px = 0.0
    pnl_first, pnl_second = 0.0, 0.0

    def trade_cost():
        return cash * RT_COST if qty == 0 else qty * closes[i] * RT_COST

    for i in range(n):
        if i >= len(e_fast) or i >= len(e_slow):
            break
        px = closes[i]
        f, s = e_fast[i], e_slow[i]
        above_now = f > s
        sep = (f - s) / s if s else 0.0
        if sig:
            if not above_now:
                above -= 1
                if above <= -exit_bars:
                    # sell at next open
                    proceeds = qty * px * (1 - RT_COST)
                    pnl = proceeds - entry_cost
                    trades += 1
                    if i < half:
                        pnl_first += pnl
                    else:
                        pnl_second += pnl
                    sig = False
                    qty = 0.0
                    above = 0
        else:
            if above_now and sep >= min_sep_bps / 1e4:
                above += 1
                if above >= enter_bars:
                    # buy at next open
                    spend = cash * (1 - RT_COST)
                    qty = spend / px
                    entry_cost = spend
                    sig = True
                    above = 0
            elif above_now:
                above = 0
    return (pnl_first + pnl_second, trades, pnl_first, pnl_second)


def main():
    closes = load_closes()
    print(f"bars: {len(closes)}  first={closes[0]} last={closes[-1]}")
    best = None
    results = []
    for fast, slow in [(8, 21), (12, 26), (20, 60)]:
        for enter_bars in (2, 3, 5):
            for exit_bars in (2, 3, 5):
                for min_sep in (20, 30, 40):
                    r = run_candidate(closes, fast, slow, enter_bars, exit_bars, min_sep)
                    if r is None:
                        continue
                    pnl, trades, h1, h2 = r
                    results.append((pnl, trades, h1, h2, fast, slow, enter_bars, exit_bars, min_sep))
    results.sort(key=lambda r: -r[0])
    print("\ntop 10 by net PnL (both halves must be > 0):")
    for pnl, trades, h1, h2, fast, slow, eb, xb, ms in results[:10]:
        ok = "ROBUST" if (h1 > 0 and h2 > 0) else "choppy"
        print(f"  ema {fast}/{slow} enter={eb} exit={xb} sep={ms}bps : "
              f"PnL {pnl:+.2f} trades {trades} halves {h1:+.2f}/{h2:+.2f} [{ok}]")
    robust = [r for r in results if r[2] > 0 and r[3] > 0]
    print(f"\nrobust candidates (both halves positive): {len(robust)} of {len(results)}")
    if robust:
        r = robust[0]
        pnl, trades, h1, h2, fast, slow, eb, xb, ms = r
        print(f"pick: ema {fast}/{slow} enter={eb} exit={xb} sep={ms}bps "
              f"PnL {pnl:+.2f} halves {h1:+.2f}/{h2:+.2f}")
        print(f"PICK_FAST={fast} PICK_SLOW={slow} PICK_ENTER={eb} PICK_EXIT={xb} PICK_SEP={ms}")


if __name__ == "__main__":
    main()
