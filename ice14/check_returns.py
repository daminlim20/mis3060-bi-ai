"""ICE 14 Tasks 3-4: check mention_returns(), summary(), holding_curve() and portfolio_curve()."""
import pandas as pd
import market as m

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

trades = m.load_trades()
prices = m.load_snapshot()
total = len(trades)

print("=== Summary by holding period ===")
for label, days in m.HORIZONS.items():
    r = m.mention_returns(trades, prices, days)
    s = m.summary(r)
    skipped = m.skipped_mentions(trades, prices, days)
    print(f"\n{label}  (horizon_days={days})")
    print(f"  included {s['mentions']} of {total}; skipped {total - s['mentions']}:",
          skipped["reason"].value_counts().to_dict())
    print(f"  avg return {s['avg_return']:+.2%} | avg SPY {s['avg_spy_return']:+.2%} | "
          f"avg excess {s['avg_excess']:+.2%} | beat SPY {s['hit_rate']:.1%} | total P&L ${s['pnl']:,.0f}")

# Two mentions to verify by hand in Excel (126 trading days). Change these to your own picks.
CHECKS = [("NVDA", "2025-03-12"), ("META", "2025-03-11")]
r126 = m.mention_returns(trades, prices, 126)
print("\n=== 126-day rows for the hand check ===")
for ticker, day in CHECKS:
    row = r126[(r126["ticker"] == ticker) & (r126["episode_date"] == pd.Timestamp(day))]
    print(row[["ticker", "episode_date", "entry_date", "exit_date", "trading_days",
               "return", "spy_return", "excess"]].to_string(index=False))

print("\n=== Holding-period curve (same mentions at every point) ===")
print(m.holding_curve(trades, prices).to_string(index=False))

pc = m.portfolio_curve(trades, prices)
print("\n=== Follow-the-picks portfolio: first and last rows ===")
print(pd.concat([pc.head(1), pc.tail(1)]).to_string(index=False))
print(f"invested / 1,000 = {pc['invested'].iloc[-1] / m.STAKE:.0f} of {total} mentions")
