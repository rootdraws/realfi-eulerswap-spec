#!/bin/bash
# The copy of Ethereum the test runs on: port 8611, any account can send, 0.1 gwei gas like mainnet today.
#   ARCHIVE_RPC=<ethereum archive rpc> bash anvil.sh
exec anvil --fork-url "${ARCHIVE_RPC:?set ARCHIVE_RPC}" --port 8611 --auto-impersonate --silent --block-base-fee-per-gas 100000000 --gas-price 100000000
