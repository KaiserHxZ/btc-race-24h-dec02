"""Sweep with the TRUE cost model (fee 4 + slippage 2 + impact ~7 bps = 13 bps
per side; a full round trip pays ~13 bps of costs on entry and exit each)."""
import gzip
import json

BARS = "/opt/makefun/work/btc-race-24h-20261201-1800/btc-race-24h-20261201-1800-kit/dataset/bars/CBBTC.ndjson.gz"

closes = []
with gzip.open(BARS, "rt") as f:
    for line in f:
        closes.append(int(json.loads(line)["c"]))

n = len(closes)
half = n // 2
print("bars", n, "first", closes[0], "last", closes[-1],
      "bh_pct", round((closes[-1] / closes[0] - 1) * 100, 2))

RT = (4.0 + 2.0 + 7.0) / 1e4  # 13 bps per side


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


def sim(fast, slow, enter, exit_, sep_bps):
    ef = ema_series(closes, fast)
    es = ema_series(closes, slow)
    cash, qty, sig, cnt, trades = 1000.0, 0.0, False, 0, 0
    entry_cost = 0.0
    h1 = h2 = 0.0
    for i in range(min(len(ef), len(es), n)):
        px = closes[i]
        f, s = ef[i], es[i]
        above = f > s
        sepf = (f - s) / s if s else 0.0
        if sig:
            if not above:
                cnt -= 1
                if cnt <= -exit_:
                    proceeds = qty * px * (1 - RT)
                    pnl = proceeds - entry_cost
                    if i < half:
                        h1 += pnl
                    else:
                        h2 += pnl
                    trades += 1
                    sig = False
                    qty = 0.0
                    cnt = 0
        else:
            if above and sepf >= sep_bps / 1e4:
                cnt += 1
                if cnt >= enter:
                    spend = cash * (1 - RT)
                    qty = spend / px
                    entry_cost = spend
                    sig = True
                    cnt = 0
                    trades += 1
            elif above:
                cnt = 0
    return h1 + h2, trades, h1, h2


print("buy&hold dev USDC:", round((closes[-1] / closes[0] - 1) * 1000, 2))
res = []
for fast, slow in [(8, 21), (12, 26), (10, 40), (20, 60), (20, 100)]:
    for enter in (3, 5, 8, 12):
        for exit_ in (3, 5, 8):
            for sep in (30, 50, 80):
                pnl, tr, h1, h2 = sim(fast, slow, enter, exit_, sep)
                res.append((pnl, tr, h1, h2, fast, slow, enter, exit_, sep))
res.sort(key=lambda r: -r[0])
for r in res[:12]:
    pnl, tr, h1, h2, f_, s_, e_, x_, sp = r
    tag = "ROBUST" if h1 > 0 and h2 > 0 else ""
    print(f"ema {f_}/{s_} enter={e_} exit={x_} sep={sp} : {pnl:+8.2f} tr={tr:3d} "
          f"halves {h1:+8.2f}/{h2:+8.2f} {tag}")
