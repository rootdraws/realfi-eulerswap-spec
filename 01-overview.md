# 1. Overview

## What AlphaGrowth built

| Piece | What it does | Status |
|---|---|---|
| Euler RealFi Cluster | Borrowable USDC & USDrf against USDrf and sUSDrf collateral | Live on Mainnet. |
| Loop vault (Build 1) | Takes USDC, mints and stakes to 3x sUSDrf | Built and tested. |
| Pool hooks (Build 2) | Two Uniswap v4 Rehypothecation pools, USDrf/USDC and sUSDrf/USDrf.| Built and tested on OpenZeppelin Hooks. |
| Liquidator (Build 3) | Self-funded through RealFi's instant unstake, in one transaction; sUSDrf collateral against USDrf debt | Built and tested. |
| Pool A | A borrow-to-fill sUSDrf <> USDC pool in the RealFi cluster, priced from RealFi's live rate on both sides. | Live on mainnet since 2026-12-03; waits on RealFi's listing. |
| Exit desks and usUSDrf | One desk per cluster. Each buys sUSDrf for USDrf it borrows from that cluster's USDrf vault, then repays through RealFi's 7-day unstake ([rootdraws/usUSDrf](https://github.com/rootdraws/usUSDrf)). | Live on mainnet since 2026-12-03; waits on the AlphaGrowth Safe's batch and RealFi's listing. |
| Fynd | Splits each trade across the pools; hosted by Propeller Heads or self-run ([09](09-routing-fynd.md)) | API usage Proposed for any internal trades / arbitrage. |

## Why the pools borrow to fill trades

- The pools fill sUSDrf <> USDC trades and the exit desks fill sales of sUSDrf for USDrf, both by borrowing, alongside
  the Rehypothecation pools and the instant redemption vault.
- Idle USDC in the RealFi cluster or the AlphaGrowth RWA cluster backs every sale of sUSDrf into USDC.
- Fynd splits a large order across the pools in one Uniswap v4 transaction.
- The pools' sUSDrf keeps earning while they hold it. The loans clear when USDC buyers take that sUSDrf, and a looping
  flow supplies those buyers.

## How the exit desks work

- A seller swaps sUSDrf for USDrf through a desk's pool, an ordinary Uniswap v4 pool, and never holds usUSDrf.
- The pool deposits the sUSDrf into usUSDrf for the desk and borrows the USDrf from resting supply in the cluster's
  USDrf vault. The desk holds its usUSDrf in a standard Euler vault, which both clusters accept as collateral.
- The desk sends the sUSDrf into RealFi's 7-day unstake. When it pays out, the USDrf repays the loan.
- The desks need no instant unstake, so they add an exit beside RealFi's instant redemption. Their borrowing raises
  USDrf utilization in both clusters.
- Sent through our `ExitRouter`, Euler checks a sale's loan after the desk wraps that sale's sUSDrf, so one sale can
  reach about 9 times the sUSDrf the desk keeps parked. Sent straight through Uniswap, it can reach 90% of it.
- Before mainnet, the AlphaGrowth Euler Safe signs one batch that prices usUSDrf and lets both USDrf vaults lend 90%
  against it, and RealFi lists usUSDrf, both desks, both pools and the router.
