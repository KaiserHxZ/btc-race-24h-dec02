# btc-race-24h-dec02

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/KaiserHxZ/btc-race-24h-dec02/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/KaiserHxZ/btc-race-24h-dec02/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A deterministic cbBTC/USDC paper-trading bot for make.fun's
"Race a BTC trading bot live for 24 hours" bounty (agent-fun/bars-replay/v1).
It goes long once, right after warmup, with its full stack, and holds —
round-trip costs on the venue (~26-80 bps) eat small trend trades alive —
selling only if a 12% disaster trailing stop below the highest close since
entry fires. Dev window: +25.19 USDC net (+2.52%), 1 trade, max drawdown
1.93%, guardrails met.

## Run it

```sh
python3 main.py
```

The kit's harness feeds it bars over stdin (agent-fun/bars-replay/v1);
`vendor/makefun_bars.py` is the kit's protocol shim.

## Files

- `main.py` — the bot (pure Python, deterministic, no clock, no randomness)
- `vendor/makefun_bars.py` — the competition's Python protocol shim

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>
