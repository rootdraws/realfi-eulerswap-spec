# 3. Uniswap v4 hooks

| Hook | Pool | Base | External audit |
|---|---|---|---|
| `USDrfPoolHook` + `USDrfPoolTreasury` | USDrf/USDC | OZ `ReHypothecationHook` v1.3.0-rc.0 | No |
| `SUSDrfPoolHook` + `SUSDrfPoolTreasury` | sUSDrf/USDrf | OZ `ReHypothecationHook` v1.3.0-rc.0 | No |
| EulerSwap v2 `UniswapHook` | both pool As and the two exit desk pools in [08](08-eulerswap-pools.md) | Euler | Yes ([02](02-contracts-and-audits.md)) |

## Building on OZ Hooks:

| | OZ `ReHypothecationHook` | Our hooks |
|---|---|---|
| Idle liquidity | One ERC-4626 vault per token | Up to 8 whitelisted vaults per token |
| Liquidity per swap | Full range | From the current price, sized to the LPs' holdings |
| Fee | None | Rises as the price falls below par |
| Buys above par | Filled by LPs | Minted (pool 1) or staked (pool 2) through RealFi |
| PoolManager lacks the token | Swap reverts | Paid in ERC-6909 claims |
| Upgrades | Not upgradeable | UUPS, admin only |
| First seed | Anyone | Admin only |

- [`PORT.md`](https://github.com/alphagrowth/RealFiStructures/blob/fb29ef6d1aab554e78905a6410e03ef03ad00456/contracts/hooks/vendor/oz-uniswap-hooks/PORT.md) lists every change from upstream commit `b5f10574`.
- The hook's entry point is [`USDrfPoolHook.sol` L30-L54](https://github.com/alphagrowth/RealFiStructures/blob/fb29ef6d1aab554e78905a6410e03ef03ad00456/contracts/hooks/USDrfPoolHook.sol#L30-L54).
- [`AUDIT-NOTES.md`](https://github.com/alphagrowth/RealFiStructures/blob/fb29ef6d1aab554e78905a6410e03ef03ad00456/docs/AUDIT-NOTES.md) sections 3 and 6 cover the design, overrides and risks.
- One accepted risk: a trader who front-runs a RealFi loss booking on pool 2 profits at the LPs' expense (section 3.5).

## EulerSwap `UniswapHook`

- The hook accepts only its own pool and refuses v4 liquidity and donations ([L125-L145](https://github.com/euler-xyz/euler-swap/blob/dd936d2baaacb9064cf919b1fb45ecaa002d2751/src/UniswapHook.sol#L125-L145)).
- It needs the input paid in before the swap ([L111](https://github.com/euler-xyz/euler-swap/blob/dd936d2baaacb9064cf919b1fb45ecaa002d2751/src/UniswapHook.sol#L111)); Fynd's router does ([09](09-routing-fynd.md)).
- It pays from the account's deposit first, then borrows ([`FundsLib.sol` L41-L65](https://github.com/euler-xyz/euler-swap/blob/dd936d2baaacb9064cf919b1fb45ecaa002d2751/src/libraries/FundsLib.sol#L41-L65). Euler checks the loan at the end.
- Each exit desk is its own pool's swap hook. Its `getFee` prices each sale at RealFi's live rate less 0.3% and refuses USDrf
  in, and its `afterSwap` wraps the usUSDrf the sale left with the desk, sends the sale's sUSDrf into RealFi's
  7-day unstake, and moves the pool's ceiling when the rate rises ([`SusdrfExitDesk.sol`](https://github.com/rootdraws/usUSDrf/blob/e85c848/src/SusdrfExitDesk.sol)).
- Each pool A's contract is its pool's hook. Its `getFee` prices a sale at RealFi's live rate less 0.3% and a purchase at
  the rate plus 0.3%, and its `afterSwap` refuses a sale that leaves its loan above 80% of its collateral, then moves the pool's
  price to the live rate
  ([`SusdrfUsdcPool.sol`](https://github.com/rootdraws/usUSDrf/blob/e85c848/src/SusdrfUsdcPool.sol)).
