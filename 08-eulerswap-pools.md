# 8. EulerSwap pools

Each pool runs EulerSwap v2 ([euler-xyz/euler-swap](https://github.com/euler-xyz/euler-swap/tree/dd936d2baaacb9064cf919b1fb45ecaa002d2751)
at `dd936d2`) from Euler's factory
[`0xD05213331221fAB8a3C387F2affBb605Bb04DF5F`](https://etherscan.io/address/0xD05213331221fAB8a3C387F2affBb605Bb04DF5F),
owned by a contract that holds the pool's Euler account and is the pool's hook.

| Pool | Pair | Borrows from |
|---|---|---|
| Pool A, RealFi cluster | sUSDrf <> USDC | eUSDC-143 |
| Pool A, RWA cluster | sUSDrf <> USDC | eUSDC-69 |

A sale of sUSDrf to a pool is paid with a loan. A purchase of sUSDrf from a pool repays it.

## Loop vaults balance the pools

- Loops winding up buy sUSDrf from the pools, which repays the pools' loans.
- Loops winding down or liquidated sell sUSDrf to the pools, which borrow to pay them.
- When the pools hold no sUSDrf, loops buy USDrf and stake it instead.

The pools' sUSDrf earns RealFi's yield above the borrow rate while it waits for buyers. Wave, as the USDC lender, earns
the borrow rate, and earns the fee and the carry too if it runs a pool.

## Splitting large orders across both clusters

On the 2026-11-25 fork, Fynd split an 800k sUSDrf sale between a RealFi pool and an RWA pool in one transaction, drawing
on both USDC vaults: it paid 1,008,667 USDC, a 0.30% cost that is the pool fee alone ([10](10-testing.md)). On mainnet
each cluster has its pool A, so a router can split a sale the same way.

## Limits and required capital

- The sUSDrf vault takes at most 2M.
- A pool borrows only the cash left in its borrow vault, unless a USDC EVK vault is designated as its primary swap venue.
- A pool sells only the sUSDrf it holds.

An Eulerswap pool pays 99.7% of value but borrows at most 90%.

This means that the Owner of the Pool must hold sUSDrf as collateral to maintain the health of the Eulerswap Pool. 

For a pool that buys 1M
sUSDrf:[^health]

| Pool | 90% LTV | 80% LTV |
|---|---|---|
| sUSDrf <> USDC | 98k sUSDrf ($126k) | 236k sUSDrf ($301k) |

At 90%, the borrow limit, a 2.2% fall in Euler's sUSDrf price reaches liquidation.

## Repaying pool A's loan without buyers

Buyers of sUSDrf repay a pool A's USDC loan. Without them, anyone can repay it straight into that cluster's USDC vault,
and the AlphaGrowth Safe then takes the freed sUSDrf out of that pool A. Pool A cannot unstake its sUSDrf itself.

## The exit desks

Each cluster has an exit desk for sUSDrf holders who want USDrf now, not after RealFi's 7-day unstake. The code is
[rootdraws/usUSDrf](https://github.com/rootdraws/usUSDrf/tree/e85c848).

| Desk | Borrows USDrf from |
|---|---|
| RealFi | eUSDrf-2, which the loop vault also borrows from |
| RWA | eUSDrf-1, where the Uniswap sUSDrf/USDrf pool parks its USDrf |

1. A seller swaps sUSDrf for USDrf through the desk's pool, at 0.3% under RealFi's live rate, read on every sale. The
   pool refuses USDrf in.
2. The pool deposits the sUSDrf into usUSDrf for the desk and borrows the USDrf from the desk's vault.
3. In the same transaction, the desk wraps its usUSDrf in the usUSDrf wrapper, which both clusters lend 90% against,
   and sends the sale's sUSDrf into RealFi's 7-day unstake.
4. When the unstake pays, the executor settles: the desk redeems its usUSDrf for that USDrf and repays the loan.

While RealFi pauses unstake requests, the desks refuse sales.

The desks use no instant unstake. Their loans raise USDrf utilization in both clusters, and each desk can borrow only
the idle USDrf in its vault. RealFi's access list is not restricted today. If RealFi restricts it, ten of our addresses must be listed: usUSDrf,
both desks, both desk pools, the exit router, and each pool A's contract and pool. A copy of Ethereum with the list
restricted proved those ten, and no others; the request to RealFi is [`realfi-listing.md`](https://github.com/rootdraws/usUSDrf/blob/main/requests/realfi-listing.md).

## What an exit desk earns

A seller gets 99.7% of the sUSDrf's value, while the whole sale unstakes and comes back at 100%. The loan to repay is the
99.7% plus 7 days of interest, so the desk keeps 0.3% less the interest. On a fork, a 1,000 sUSDrf sale paid 997 USDrf,
the loan grew to 997.32 USDrf, and 2.68 USDrf stayed with the desk.

- Settle redeems exactly the loan, so the margin stays in usUSDrf as USDrf, split between the desks by their shares.
- It counts as collateral from the moment the sale fills, so each sale slightly raises the next sale's limit.
- Interest is 0.13% for the week at the USDrf vaults' kink and 0.48% at full use, which would take the whole margin.
- The AlphaGrowth Safe takes the margin out once a desk owes nothing.

## How large an exit desk sale can be

- Sent straight through Uniswap, a sale is checked by Euler before the desk wraps its sUSDrf. So it can borrow 90% of
  the usUSDrf the desk already holds, less 10% of what the desk owes: about 193 USDrf with 215 sUSDrf parked.
- Sent through the exit router, the swap runs inside one EVC batch, and Euler checks the loan after the wrap. A sale
  then reaches about 9 times the parked sUSDrf: with 215 parked, 1,950 sUSDrf filled and 2,050 failed ([10](10-testing.md)).
- Either way, a desk can owe about 9 times its parked sUSDrf in total.
- The limits are 90% borrow and 92% liquidation, as for sUSDrf. Because each sale unstakes inside itself, RealFi owes
  a fixed amount of USDrf for everything a desk bought. On a fork a desk at 98% of its limit lost its lenders nothing
  through a 21% fall in RealFi's rate ([`ltv-study.md`](https://github.com/rootdraws/usUSDrf/blob/e85c848/docs/ltv-study.md)).
- RealFi pays at most 64 matured unstake requests per claim, so usUSDrf claims up to 8 times in one call. Fabio's notes
  (OPEN-ITEMS E4) record 64 as a cap on open requests; the live sUSDrf took 100 open requests from one address.

## How pool A tracks RealFi's rate

Each pool A's contract owns its Euler account and is its pool's hook ([`SusdrfUsdcPool.sol`](https://github.com/rootdraws/usUSDrf/blob/e85c848/src/SusdrfUsdcPool.sol)).
It reads RealFi's live rate on every trade, counting one USDrf as one USDC.

- A seller of sUSDrf gets the live rate less 0.3%, and a buyer pays the live rate plus 0.3%. Pool A never trades below
  value in either direction, whichever way the rate moved.
- The hook can only add a fee to the pool's fixed price. When the rate moves past that price, the stale side is refused
  until any trade, or anyone calling `reanchor()`, moves the price to the live rate.
- Pool A keeps the sUSDrf it buys, for its buyers, so its loan moves with RealFi's rate. It refuses any sale that leaves
  its loan above 80% of its collateral. On a fork at that cap, a 21% fall left the RealFi cluster's USDC lender (AlphaGrowth, 395 USDC)
  $1.90 short on a $199.40 loan.
- With the 50 sUSDrf AlphaGrowth parks in each, a pool A takes about 200 sUSDrf of sales. Lending out all
  395 USDC in the RealFi cluster needs about 100 parked. The RWA cluster's pool A borrows eUSDC-69's idle USDC, which other lenders supply.

[^health]: Own sUSDrf = sUSDrf bought × (0.997 × pool price × debt price / (loan level × Euler's sUSDrf price) − 1), with pool price 1.264628 USDrf per sUSDrf and Euler prices of $1.2755 (sUSDrf) and $1.0104 (USDrf). Checked on the fork: the RealFi USDC pool held 342,325 sUSDrf, worth $392,966 to Euler at 90%, against 304,334 USDC of debt.
