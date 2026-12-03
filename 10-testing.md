# 10. Mainnet fork test

We forked Ethereum mainnet, deployed everything, and traded through the pools. Anyone with an archive RPC can rerun it
with one script; [`sources/fork/README.md`](sources/fork/README.md) has the steps.

## Setup

1. Deployed Builds 1 to 3 with the RealFiStructures deploy engine.
2. Added RealFi's listings.
3. Deposited 7.5M USDC and 3M USDrf as lenders, and gave each pool 100k sUSDrf.
4. Deployed the four EulerSwap pools.

## Results

These results come from the run at block 26,495,709 on 2026-11-25.

| Trade | Result |
|---|---|
| Sell 100k sUSDrf into one pool | 126,083 USDC or USDrf |
| Buy sUSDrf with 50k USDC or USDrf from one pool | 39,419 sUSDrf |
| Sell 800k sUSDrf, split across the RealFi and RWA pools in one transaction | 1,008,667 USDC, a 0.30% cost (the fee) against 1,011,702 fair value |
| Buy sUSDrf with 400k USDC, split the same way | 315,350 sUSDrf; each pool's loan fell by 200,000 USDC |

## Differences from mainnet

- The test gave lenders, pools and traders their USDC, USDrf and sUSDrf by writing balances directly into the fork, not
  by buying or minting them.
- The liquidator sends its profit to an address that is not chosen for mainnet yet. The fork used the AlphaGrowth Safe,
  `0x4f894Bfc9481110278C356adE1473eBe2127Fd3C`, in its place.
- The deploy script expects eUSDrf-2's liquidation bonus to be capped at 5%, but the live vault caps it at 15%. The fork
  raised the script's limit to 15% to match the live vault.

The RealFiStructures unit, fork, fuzz, invariant and Sepolia suites are listed in its README, and
[`AUDIT-NOTES.md`](https://github.com/alphagrowth/RealFiStructures/blob/fb29ef6d1aab554e78905a6410e03ef03ad00456/docs/AUDIT-NOTES.md) maps each property to its test.

## Exit desk test, 2026-12-02

The test ran on a copy of Ethereum at block 26,547,295, with the contracts in
[rootdraws/usUSDrf](https://github.com/rootdraws/usUSDrf/tree/e85c848). [`sources/exit-desk/README.md`](sources/exit-desk/README.md)
has the steps to rerun it.

1. The AlphaGrowth deployer staked its real 600 USDrf, lent its real 450 USDC to eUSDC-143 and opened the RealFi
   sUSDrf <> USDC pool with 170 sUSDrf.
2. It deployed usUSDrf, the wrapper, both exit desks with their pools and the exit router, and parked 215 sUSDrf in each desk.
3. RealFi's admin listed the new addresses, and the AlphaGrowth Safe sent its six-call batch exactly as
   `scripts/payloads.py` writes it.
4. A lender deposited 300 USDrf in eUSDrf-2 and 1,500 USDrf in eUSDrf-1.

| Trade | Result |
|---|---|
| Sell 75 sUSDrf to the RealFi desk | 74.78 USDrf, borrowed from eUSDrf-2 |
| Sell 180 sUSDrf to the RWA desk | 179.46 USDrf, borrowed from eUSDrf-1 |
| Sell 1,000 sUSDrf to the RWA desk through the exit router | 997 USDrf in one transaction |
| Seven days later, settle both desks | RealFi's unstake paid 1,255 USDrf; the desks repaid 74.89 and 1,177.72 USDrf and owe nothing |
| The admin Safe takes back 10 sUSDrf | Done; nothing was left loose in either desk |

A second run compared the same desk, with 215 sUSDrf parked and 3,000 USDrf lent to eUSDrf-1, straight through Uniswap
and through the exit router (`router_test.py`).

| Sale | Straight through Uniswap | Through the exit router |
|---|---|---|
| 180 sUSDrf | 179.46 USDrf | |
| 400 sUSDrf | Fails | 398.80 USDrf |
| 1,000 sUSDrf | | 997.00 USDrf |
| 1,950 sUSDrf | | 1,944.15 USDrf |
| 2,050 sUSDrf | | Fails Euler's collateral check |

The usUSDrf repo also carries 34 fork tests of each contract's rules, run against the live RealFi and Euler contracts,
including RealFi's three pauses, its claim limit, a 21% fall in its rate, and each sale unstaking itself.
Thirteen more test pool A, and fifteen test the contracts as deployed on mainnet, with the Safe batch run from its file
([`test/ExitDesk.fork.t.sol`](https://github.com/rootdraws/usUSDrf/blob/e85c848/test/ExitDesk.fork.t.sol)). All 34 pass.

### Differences from mainnet

- The lender's and the test depositor's balances were written into the copy. The test trader's sUSDrf came from staking
  written USDrf, so RealFi holds real USDrf behind every sUSDrf in the test.
- The test signed as RealFi's admin and as the AlphaGrowth Safe. On mainnet they send the listings and the batch.
- The copy jumped 7 days ahead before the last step. After the jump Euler's feeds read as stale, which blocks borrowing
  but not repayment.
- The deployer paid its own gas at 0.1 gwei from its real ETH.
