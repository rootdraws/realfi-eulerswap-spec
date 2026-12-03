#!/bin/zsh
# Fork of today's mainnet (:8611). Runs the mainnet sequence from the dev wallet's real balances; writes no balances.
set -u
F=http://127.0.0.1:8611; ES=${0:A:h}/es
D=0x501107fe590c8F9b81c00b81867fD19e0d9c0253
USDC=0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48; USDRF=0xD75647217206052F6090678905026AA374431563; SUSDRF=0x8f4507d315acf966Fe21F9f4feE4F7e1A6d4c400
RF_USDC=0x3c089C265A86eCFB9BA6D5a3EFBE27eABa29E6c4; RF_S=0x0e10056d88084D76A7df6CC612330aF1B60B0130; RWA_S=0x0Ee3807A399BFC5F58ed88faEf1a4A40F0EA0601; RWA_USDRF=0x0F4E2AF3042FdECC3A10707252e8d617DB3B35c3
ACCESS=0xE7Ab45F75cfDf8E6B0161957759a5faC87b7ACB0; ADMIN=0x7ee6e885704fdd1e0e6a619a6806b47882e308a0
GAS=0
snd(){ local who=$1; shift; out=$(cast send "$@" -r $F --from $who --unlocked --gas-limit 1500000 --gas-price 100000000 --json 2>&1); st=$(echo $out | jq -r .status 2>/dev/null); g=$(( $(echo $out | jq -r .gasUsed 2>/dev/null || echo 0) )); [ $who = $D ] && GAS=$((GAS+g)); [ "$st" = 0x1 ] && echo OK || echo "FAIL ${out[1,300]}"; }
sub(){ python3 -c "print('0x%040x' % (int('$D',16) ^ $1))"; }
bal(){ cast call $1 'balanceOf(address)(uint256)' $D -r $F | awk '{print $1}'; }
show(){ echo "  wallet: ETH $(cast balance $D --ether -r $F | cut -c1-8), USDC $(( $(bal $USDC)/1e6 )), USDrf $(( $(bal $USDRF)/1e6 )), sUSDrf $(( $(bal $SUSDRF)/1e6 ))"; }
echo "start, block $(cast block-number -r $F)"; show
U=$(bal $USDRF)
echo "1 stake all USDrf: $(snd $D $USDRF 'approve(address,uint256)' $SUSDRF $U) $(snd $D $SUSDRF 'deposit(uint256,address)' $U $D)"; show
L=$(bal $USDC); echo "2 lend all $((L/1e6)) USDC to eUSDC-143: $(snd $D $USDC 'approve(address,uint256)' $RF_USDC $L) $(snd $D $RF_USDC 'deposit(uint256,address)' $L $D)"
SA=170000000
echo "3 collateral: pool A $((SA/1e6)) sUSDrf (the rest seeds the exit desk): $(snd $D $SUSDRF 'approve(address,uint256)' $RF_S $SA) $(snd $D $RF_S 'deposit(uint256,address)' $SA $(sub 7))"; show
G0=$GAS
(cd $ES && STOCK_A=$SA forge script script/Pools.s.sol --rpc-url $F --unlocked --sender $D --broadcast --slow --with-gas-price 100000000 2>&1) > ${0:A:h}/deploy.log
echo "4 deploy pools:"; grep -E "sUSDrf<>" ${0:A:h}/deploy.log || tail -20 ${0:A:h}/deploy.log
DG=$(python3 -c "import json;r=json.load(open('$ES/broadcast/Pools.s.sol/1/run-latest.json'));print(sum(int(x['gasUsed'],16) for x in r['receipts']))")
echo "  gas: setup $G0, deploys $DG"
cast rpc anvil_setBalance $ADMIN 0x8AC7230489E80000 -r $F >/dev/null
snd $ADMIN $ACCESS 'grantRole(bytes32,address)' $(cast keccak ACCESS_MANAGER_ROLE) $ADMIN >/dev/null
for p in $(grep -o 'sUSDrf<>USD[A-Za-z]* 0x[0-9a-fA-F]*' ${0:A:h}/deploy.log | awk '{print $2}'); do echo "5 RealFi lists pool $p (RealFi's step on mainnet): $(snd $ADMIN $ACCESS 'list(address)' $p)"; done
grep -o 'sUSDrf<>USD[A-Za-z]* 0x[0-9a-fA-F]*' ${0:A:h}/deploy.log | awk '{print $2}' | tr '\n' ' ' > ${0:A:h}/pools.txt
show
