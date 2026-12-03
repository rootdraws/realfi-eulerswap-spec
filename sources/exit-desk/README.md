# Exit desk test

These scripts run the exit desks on a copy of Ethereum and record every token transfer. `smoke.py` resets the copy,
seeds pool A and both exit desks, and runs each step in [10](../../10-testing.md). `router_test.py` compares one desk's
sales straight through Uniswap and through the exit router.

## What you need

- An Ethereum archive RPC, Foundry, Python 3 and zsh.
- A checkout of [rootdraws/usUSDrf](https://github.com/rootdraws/usUSDrf) with `forge build` run in it.

## Setup

1. In `es/`, run `forge install foundry-rs/forge-std --no-git`.
2. Start the copy and leave it running: `ARCHIVE_RPC=<archive rpc> bash anvil.sh`. It listens on port 8611.

## Run

```sh
ARCHIVE_RPC=<archive rpc> USUSDRF_REPO=<path to usUSDrf> python3 smoke.py        # writes smoke.json
python3 build.py                                                                   # writes flows.html from smoke.json
ARCHIVE_RPC=<archive rpc> USUSDRF_REPO=<path to usUSDrf> python3 router_test.py   # resets the copy first
```

Each script resets the copy to the archive's latest block before it starts. `live.sh` is the deployer's part of the
seeding, written as the mainnet sequence: stake the USDrf, lend the USDC, post pool A's sUSDrf and open pool A.
