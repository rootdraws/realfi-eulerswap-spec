#!/usr/bin/env python3
"""Smoke test on a copy of today's Ethereum (anvil :8611): pushes trades through every piece of the RealFi system and
records where each token moved. Output: smoke.json (steps, token transfers by box, box balances after each step).

The dev wallet's seeding uses its real balances. Test traders get written balances, and RealFi's and the loop vault's
admins are impersonated for the listings they would do on mainnet."""
import json, os, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
F = "http://127.0.0.1:8611"
ARCHIVE = os.environ.get("ARCHIVE_RPC", "http://127.0.0.1:8545")

USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
USDRF = "0xD75647217206052F6090678905026AA374431563"
SUSDRF = "0x8f4507d315acf966Fe21F9f4feE4F7e1A6d4c400"
TOKENS = {USDC.lower(): ("USDC", 6), USDRF.lower(): ("USDrf", 6), SUSDRF.lower(): ("sUSDrf", 6)}
OZ_SLOT = "0x52c63247e1f47db19d5ce0460030c497f067ca4cebf71ba98eeadabe20bace00"

PM = "0x000000000004444c5dc75cB358380D2e3dE08A90"
UR = "0x66a9893cC07D91D95644AEDD05D03f95e1dBA8Af"
PERMIT2 = "0x000000000022D473030F116dDEE9F6B43aC78BA3"
ACCESS = "0xE7Ab45F75cfDf8E6B0161957759a5faC87b7ACB0"
REALFI_ADMIN = "0x7ee6e885704fdd1e0e6a619a6806b47882e308a0"

DEV = "0x501107fe590c8F9b81c00b81867fD19e0d9c0253"
SUB7 = "0x501107FE590c8F9B81c00b81867fD19E0D9c0254"
POOL_A = "0x648fEC6Dc80317054Cf5039B61fE0C78F08228a8"

HOOK1, TREAS1 = "0x78D792eA0c1e125839ce12163c4D1FDf0158fAc8", "0xDFFa7b67cAD490a6e5AEab414E8f6513723E0C40"
HOOK2, TREAS2 = "0xFd1A7b704f5283Cc187Cd408fb57Da630B3a3AC8", "0xc4729BbAF23Fc8801e1Fd7f8739d4FB5dC6d7775"
WACORE = "0x531E90a2376902DE8915789Fcc1075e3B0c153E7"

RF_USDC, RF_USDRF, RF_SUSDRF = ("0x3c089C265A86eCFB9BA6D5a3EFBE27eABa29E6c4", "0xEf240d6f1f2373bE393153F3125a3B514b204775",
                                "0x0e10056d88084D76A7df6CC612330aF1B60B0130")
RWA_USDC, RWA_USDRF, RWA_SUSDRF = ("0x2a356443FeE07703266066c6Bb1B11b82d8246AD", "0x0F4E2AF3042FdECC3A10707252e8d617DB3B35c3",
                                   "0x0Ee3807A399BFC5F58ed88faEf1a4A40F0EA0601")

LOOP_VAULT = "0xEa850E35cfd58B187082d710Dc27fA962f0029cA"
LOOP_CTRL = "0x184859Cf66Ad9bAAeD39e43c71CA8fcE03166fD4"
LOOP_SETTINGS = "0xb3b6006eD9E45fce5325264Bd54A1323eF1BFb54"
LOOP_PARTS = ["0x9a5D7C03261a1E2c7DBf74Aec9419b0F92dA9E1E", "0xF1c414044f91D42b2cea8F0c6d8eE2E26d4bD61F",
              "0x1d8b7C8f63cBb7ab28E8b23D54B716D91f025e92", "0x41072699a6dE2D468049c66EAE16602EEa0fC23c"]
LOOP_ADMIN = "0x54f4f0c648857f2b25e737630ca6075a69d3729c"
LOOP_EULER = "0xF1c414044f91D42b2cea8F0c6d8eE2E26d4bD61F"  # the loop's Euler adapter holds its position
STAKE_DESK = "0x0CDf9283D79E7fFd421F8065f207dFeA6C41dA3b"
EVC = "0x0C9a3dd6b8F28529d72d7f9cE918D493519EE383"
EULER_SAFE = "0x4f894Bfc9481110278C356adE1473eBe2127Fd3C"  # governs the RWA group's router and USDrf vault
RWA_ROUTER = "0x3643E21087B7a6D3128AB4Ba35310ba0E7628504"
XDESK = {}  # usUSDrf, its wrapper, and each exit desk and its pool, set once deployed
USUSDRF_REPO = os.path.expanduser(os.environ.get("USUSDRF_REPO", os.path.join(HERE, "usUSDrf")))
KEEPER = "0x502127ef1E84E5CD313Cf7121E0EDaeB0C9862f8"

TRADER = "0x000000000000000000000000000000000000C0DE"
DEPOSITOR = "0x000000000000000000000000000000000000D00D"
LENDER = "0x0000000000000000000000000000000000001E4D"

ZERO = "0x0000000000000000000000000000000000000000"

# Every address a transfer can touch, by the box it belongs to in the diagram.
BOX = {}
def boxes(name, *addrs):
    for a in addrs: BOX[a.lower()] = name
boxes("trader", TRADER)
boxes("depositor", DEPOSITOR)
boxes("lender", LENDER)
boxes("dev", DEV)
boxes("pm", PM)
boxes("uni1", HOOK1, TREAS1)
boxes("uni2", HOOK2, TREAS2)
boxes("wacore", WACORE, "0xcca852bc40e560adc3b1cc58ca5b55638ce826c9")  # waCoreUSDC and where it parks USDC
boxes("mint", "0x1a4c017A948728B156Ef4D3377E7959FB7d9E783")  # RealFi mint controller
boxes("esA", POOL_A, SUB7)
boxes("rfUSDC", RF_USDC); boxes("rfUSDrf", RF_USDRF); boxes("rfSUSDrf", RF_SUSDRF)
boxes("rwaUSDC", RWA_USDC); boxes("rwaUSDrf", RWA_USDRF); boxes("rwaSUSDrf", RWA_SUSDRF)
boxes("loop", LOOP_VAULT, LOOP_CTRL, *LOOP_PARTS)
boxes("stake", SUSDRF)
boxes("router", UR, PERMIT2)


def rpc(method, params, url=F):
    req = urllib.request.Request(url, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                 {"content-type": "application/json"})
    r = json.load(urllib.request.urlopen(req))
    if "error" in r: raise RuntimeError(f"{method}: {r['error']}")
    return r["result"]


def cast(*args):
    return subprocess.run(["cast", *map(str, args)], capture_output=True, text=True, check=True).stdout.strip()


def calldata(sig, *args):
    return cast("calldata", sig, *[str(a) for a in args])


def call(to, sig, *args):
    out = cast("call", to, sig, *[str(a) for a in args], "-r", F)
    return out.split()[0] if out else out


def send_raw(frm, to, data, gas=3_000_000):
    tx = rpc("eth_sendTransaction", [{"from": frm, "to": to, "data": data, "gas": hex(gas), "gasPrice": hex(10**8)}])
    rcpt = None
    for _ in range(50):
        rcpt = rpc("eth_getTransactionReceipt", [tx])
        if rcpt: break
        __import__("time").sleep(0.1)
    if rcpt["status"] != "0x1": raise RuntimeError(f"reverted: {data[:10]} from {frm} to {to}: {tx}")
    return rcpt


def send(frm, to, sig, *args, gas=3_000_000):
    rpc("anvil_setBalance", [frm, hex(10**19)]) if frm.lower() != DEV.lower() else None
    return send_raw(frm, to, calldata(sig, *args), gas)


def give(token, who, amount):
    slot = cast("index", "address", who, "9" if token == USDC else OZ_SLOT)
    rpc("anvil_setStorageAt", [token, slot, "0x" + format(amount, "064x")])


def give_susdrf(who, amount):
    """Real sUSDrf: the account stakes written USDrf, so RealFi holds the USDrf that backs it (a written sUSDrf balance
    has nothing behind it, and unstaking it underflows RealFi's books)"""
    give(USDRF, who, bal(USDRF, who) + amount)
    send(who, USDRF, "approve(address,uint256)", SUSDRF, amount)
    send(who, SUSDRF, "deposit(uint256,address)", amount, who)


def realfi_list(addr):
    if call(ACCESS, "isListed(address)(bool)", addr) == "true": return
    send(REALFI_ADMIN, ACCESS, "grantRole(bytes32,address)", cast("keccak", "ACCESS_MANAGER_ROLE"), REALFI_ADMIN)
    send(REALFI_ADMIN, ACCESS, "list(address)", addr)


def swap(pool_key, zero_for_one, token_in, token_out, amount, frm=TRADER):
    """One Uniswap v4 exact-in swap through the UniversalRouter: settle the input, swap, take all of the output."""
    send(frm, token_in, "approve(address,uint256)", PERMIT2, 2**256 - 1)
    send(frm, PERMIT2, "approve(address,address,uint160,uint48)", token_in, UR, amount, 4102444800)
    c0, c1, fee, ts, hook = pool_key
    leg = cast("abi-encode", "f(((address,address,uint24,int24,address),bool,uint128,uint128,bytes))",
               f"(({c0},{c1},{fee},{ts},{hook}),{str(zero_for_one).lower()},{amount},0,0x)")
    params = [cast("abi-encode", "f(address,uint256,bool)", token_in, amount, "true"), leg,
              cast("abi-encode", "f(address,uint256)", token_out, 0)]
    inp = cast("abi-encode", "f(bytes,bytes[])", "0x0b060f", "[" + ",".join(params) + "]")
    send(frm, UR, "execute(bytes,bytes[],uint256)", "0x10", f"[{inp}]", 4102444800)


def bal(token, who): return int(call(token, "balanceOf(address)(uint256)", who))
def usd(x): return round(x / 1e6, 2)


def state():
    """Each box's holdings after a step, in token units."""
    def vault(v):
        return {"cash": usd(int(call(v, "cash()(uint256)"))), "borrowed": usd(int(call(v, "totalBorrows()(uint256)")))}
    def treasury(t, token):
        import re
        out = cast("call", t, "vaults(address)((address,address,uint8,bool,bool,uint256,uint256,uint256)[])", token, "-r", F)
        return sum(int(m) for m in re.findall(r"\((?:0x\w+), (?:0x\w+), \d+, \w+, \w+, \d+(?: \[[^\]]*\])?, (\d+)", out))
    def claims(who, token): return usd(int(call(PM, "balanceOf(address,uint256)(uint256)", who, int(token, 16))))
    def coll(v, acct): return usd(int(call(v, "convertToAssets(uint256)(uint256)", bal(v, acct))))
    def debt(v, acct): return usd(int(call(v, "debtOf(address)(uint256)", acct)))
    def desk_state(k, vault):
        if not XDESK: return {"usUSDrf collateral": 0, "USDrf owed": 0}
        d = XDESK[k]
        return {"usUSDrf collateral": usd(int(call(XDESK["wrapper"], "convertToAssets(uint256)(uint256)", bal(XDESK["wrapper"], d)))), "USDrf owed": debt(vault, d)}
    return {
        "trader": {t: usd(bal(a, TRADER)) for t, a in (("USDC", USDC), ("USDrf", USDRF), ("sUSDrf", SUSDRF))},
        "dev": {t: usd(bal(a, DEV)) for t, a in (("USDC", USDC), ("USDrf", USDRF), ("sUSDrf", SUSDRF))},
        "uni1": {"USDC": usd(treasury(TREAS1, USDC)) + claims(HOOK1, USDC),
                 "USDrf": usd(treasury(TREAS1, USDRF)) + claims(HOOK1, USDRF)},
        "uni2": {"USDrf": usd(treasury(TREAS2, USDRF)) + claims(HOOK2, USDRF),
                 "sUSDrf": usd(treasury(TREAS2, SUSDRF)) + claims(HOOK2, SUSDRF)},
        "esA": {"sUSDrf collateral": coll(RF_SUSDRF, SUB7), "USDC owed": debt(RF_USDC, SUB7)},
        "xdesk1": desk_state("realfiDesk", RF_USDRF), "xdesk2": desk_state("rwaDesk", RWA_USDRF),
        "ush": ({"sUSDrf held": usd(bal(SUSDRF, XDESK["ush"])), "USDrf in the unstake": usd(int(call(XDESK["ush"], "pendingUsdrf()(uint256)"))),
                 "USDrf held": usd(bal(USDRF, XDESK["ush"]))} if XDESK else {"sUSDrf held": 0, "USDrf in the unstake": 0, "USDrf held": 0}),
        "wrap": {"usUSDrf held": usd(bal(XDESK["ush"], XDESK["wrapper"])) if XDESK else 0},
        # in tokens, not dollars: after the 7-day jump the copy's price feeds read as stale
        "loop": {"USDC idle": usd(bal(USDC, LOOP_CTRL)), "sUSDrf posted": coll(RF_SUSDRF, LOOP_EULER),
                 "USDrf owed": debt(RF_USDRF, LOOP_EULER)},
        "rfUSDC": vault(RF_USDC), "rfUSDrf": vault(RF_USDRF), "rfSUSDrf": {"held": usd(int(call(RF_SUSDRF, "cash()(uint256)")))},
        "rwaUSDC": vault(RWA_USDC), "rwaUSDrf": vault(RWA_USDRF), "rwaSUSDrf": {"held": usd(int(call(RWA_SUSDRF, "cash()(uint256)")))},
        "desk": {"instant unstake list": len(json.loads(cast("call", STAKE_DESK, "liquidators()(address[])", "-r", F, "--json"))[0])},
        "stake": {"sUSDrf supply": usd(int(call(SUSDRF, "totalSupply()(uint256)"))),
                  "USDrf held": usd(bal(USDRF, SUSDRF))},
    }


TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
UNKNOWN = {}


def flows(b0, b1):
    """Token transfers mined in blocks b0+1..b1, summed by (from box, to box, token). Mints and burns show RealFi."""
    out = {}
    for n in range(b0 + 1, b1 + 1):
        for log in rpc("eth_getLogs", [{"fromBlock": hex(n), "toBlock": hex(n), "topics": [TRANSFER]}]):
            tok = TOKENS.get(log["address"].lower()) or ((("usUSDrf", 6)) if XDESK and log["address"].lower() == XDESK["ush"].lower() else None)
            if not tok or len(log["topics"]) != 3: continue
            a, b = ("0x" + log["topics"][1][-40:]), ("0x" + log["topics"][2][-40:])
            def box(x):
                if x == ZERO: return {"sUSDrf": "stake", "usUSDrf": "ush"}.get(tok[0], "mint")
                if x not in BOX: UNKNOWN[x] = UNKNOWN.get(x, 0) + 1; return "other"
                return BOX[x]
            fa, fb = box(a.lower()), box(b.lower())
            if fa == fb: continue
            k = (fa, fb, tok[0])
            out[k] = out.get(k, 0) + int(log["data"], 16)
    return [{"from": a, "to": b, "token": t, "amount": usd(v)} for (a, b, t), v in out.items() if v >= 10_000]


STEPS = []


def step(title, says, fn):
    b0 = int(rpc("eth_blockNumber", []), 16)
    fn()
    b1 = int(rpc("eth_blockNumber", []), 16)
    fl = flows(b0, b1)
    STEPS.append({"title": title, "says": says, "blocks": [b0 + 1, b1], "flows": fl, "state": state()})
    print(f"{len(STEPS)}. {title}: {len(fl)} flows, blocks {b0 + 1}-{b1}", flush=True)
    for f in fl: print(f"     {f['from']} -> {f['to']}: {f['amount']:,} {f['token']}")


def seed(tip):
    subprocess.run(["zsh", os.path.join(HERE, "live.sh")], check=True)
    out = subprocess.run(["forge", "script", "script/Deploy.s.sol", "--rpc-url", F, "--unlocked", "--sender", DEV, "--broadcast",
                          "--slow", "--with-gas-price", "100000000"], cwd=USUSDRF_REPO, capture_output=True, text=True)
    names = {"usUSDrf": "ush", "wrapper": "wrapper", "realfiDesk": "realfiDesk", "realfiPool": "realfiPool", "rwaDesk": "rwaDesk", "rwaPool": "rwaPool", "exitRouter": "router"}
    for k, v in names.items():
        m = __import__("re").search(rf"^\s*{k} (0x[0-9a-fA-F]{{40}})", out.stdout, __import__("re").M)
        if not m: raise RuntimeError(out.stdout[-2000:] + out.stderr[-2000:])
        XDESK[v] = m.group(1)
    boxes("xdesk1", XDESK["realfiDesk"], XDESK["realfiPool"]); boxes("xdesk2", XDESK["rwaDesk"], XDESK["rwaPool"])
    boxes("ush", XDESK["ush"]); boxes("wrap", XDESK["wrapper"]); boxes("xrouter", XDESK["router"])
    print("     usUSDrf and the exit desks:", XDESK, flush=True)
    for a in (XDESK["ush"], XDESK["realfiDesk"], XDESK["rwaDesk"], XDESK["realfiPool"], XDESK["rwaPool"], XDESK["router"]): realfi_list(a)
    # The AlphaGrowth Euler Safe's batch, generated by the repo's script and sent call by call as the Safe
    dep = os.path.join(USUSDRF_REPO, "deployments", "fork.json"); pay = os.path.join(USUSDRF_REPO, "deployments", "fork-payload.json")
    json.dump({"chainId": 1, "fork": True, "block": tip, "usUSDrf": XDESK["ush"], **{k: v for k, v in XDESK.items() if k != "ush"}}, open(dep, "w"), indent=1)
    subprocess.run(["python3", os.path.join(USUSDRF_REPO, "scripts", "payloads.py"), dep, pay], check=True, capture_output=True)
    rpc("anvil_setBalance", [EULER_SAFE, hex(10**19)])  # gas only: on mainnet a signer pays it
    for t in json.load(open(pay))["transactions"]:
        send_raw(EULER_SAFE, t["to"], t["data"], 1_000_000)
    rest = bal(SUSDRF, DEV)
    for d in (XDESK["realfiDesk"], XDESK["rwaDesk"]):
        send(DEV, SUSDRF, "transfer(address,uint256)", d, rest // 2)
        send(DEV, d, "park(uint256)", rest // 2)


def reset():
    tip = int(rpc("eth_blockNumber", [], ARCHIVE), 16)
    rpc("anvil_reset", [{"forking": {"jsonRpcUrl": ARCHIVE, "blockNumber": tip}}])
    rpc("anvil_autoImpersonateAccount", [True])
    return tip


def main():
    tip = int(rpc("eth_blockNumber", [], ARCHIVE), 16)
    rpc("anvil_reset", [{"forking": {"jsonRpcUrl": ARCHIVE, "blockNumber": tip}}])
    rpc("anvil_autoImpersonateAccount", [True])
    print(f"copy reset to block {tip}", flush=True)
    STEPS.append({"title": "Start", "says": "This is Ethereum as it stood at the start of the test.", "blocks": [tip, tip],
                  "flows": [], "state": state()})

    step("Seed pool A and the exit desks",
         "The dev wallet stakes its USDrf, lends its USDC to RealFi's USDC vault, posts sUSDrf behind pool A, and parks the rest in the two exit desks.", lambda: seed(tip))

    realfi_list(TRADER)
    give(USDC, TRADER, 2_000 * 10**6); give(USDRF, TRADER, 500 * 10**6); give_susdrf(TRADER, 800 * 10**6)

    def lend():
        realfi_list(LENDER)
        give(USDRF, LENDER, 300 * 10**6)
        send(LENDER, USDRF, "approve(address,uint256)", RF_USDRF, 300 * 10**6)
        send(LENDER, RF_USDRF, "deposit(uint256,address)", 300 * 10**6, LENDER)
        give(USDRF, LENDER, 1500 * 10**6)
        send(LENDER, USDRF, "approve(address,uint256)", RWA_USDRF, 1500 * 10**6)
        send(LENDER, RWA_USDRF, "deposit(uint256,address)", 1500 * 10**6, LENDER)
    step("A lender supplies USDrf",
         "A lender deposits 300 USDrf in RealFi's USDrf vault, which the loop borrows from, and 1,500 USDrf in the RWA USDrf vault.", lend)

    def loop():
        send(LOOP_ADMIN, LOOP_SETTINGS, "setDepositAllowed(address[],bool)", f"[{DEPOSITOR}]", "true")
        give(USDC, DEPOSITOR, 100 * 10**6)
        send(DEPOSITOR, USDC, "approve(address,uint256)", LOOP_VAULT, 100 * 10**6)
        send(DEPOSITOR, LOOP_VAULT, "deposit(uint256,address)", 100 * 10**6, DEPOSITOR)
        rf, eu = cast("format-bytes32-string", "realfi"), cast("format-bytes32-string", "euler")
        idle = bal(USDC, LOOP_CTRL)
        send(KEEPER, LOOP_CTRL, "mintUSDrf(bytes32,uint256,uint256)", rf, idle, idle)
        send(KEEPER, LOOP_CTRL, "stakeUSDrf(bytes32,uint256,uint256)", rf, bal(USDRF, LOOP_CTRL), 0)
        send(KEEPER, LOOP_CTRL, "supplyMarket(bytes32,address,uint256)", eu, SUSDRF, bal(SUSDRF, LOOP_CTRL))
        # Borrow rounds as the keeper runs them (borrow, stake, supply) until debt is twice the equity: 3x.
        for _ in range(12):
            coll = int(call(LOOP_CTRL, "getMarketCollateralValue(bytes32)(uint256)", eu)) / 1e18
            debt = int(call(LOOP_CTRL, "getMarketDebtValue(bytes32)(uint256)", eu)) / 1e18
            want = 2 * (coll - debt) - debt
            b = int(min(want, 0.69 * coll - debt, int(call(RF_USDRF, "cash()(uint256)")) / 1e6) * 1e6)
            if b < 1_000_000: break
            send(KEEPER, LOOP_CTRL, "borrowMarket(bytes32,address,uint256)", eu, USDRF, b)
            send(KEEPER, LOOP_CTRL, "stakeUSDrf(bytes32,uint256,uint256)", rf, bal(USDRF, LOOP_CTRL), 0)
            send(KEEPER, LOOP_CTRL, "supplyMarket(bytes32,address,uint256)", eu, SUSDRF, bal(SUSDRF, LOOP_CTRL))
        coll = int(call(LOOP_CTRL, "getMarketCollateralValue(bytes32)(uint256)", eu)) / 1e18
        debt = int(call(LOOP_CTRL, "getMarketDebtValue(bytes32)(uint256)", eu)) / 1e18
        print(f"     loop: ${coll:.2f} posted, ${debt:.2f} owed, {coll / (coll - debt):.2f}x")
    step("Loop vault deposit and loop to 3x",
         "A depositor puts 100 USDC in the loop vault, and the keeper mints, stakes and borrows USDrf in rounds until it reaches 3x.", loop)

    k1 = (USDC, USDRF, 8388608, 10, HOOK1)
    step("Uniswap pool USDC to USDrf",
         "A trader buys 100 USDrf with USDC through the Uniswap pool, which mints most of it through RealFi.",
         lambda: swap(k1, True, USDC, USDRF, 100 * 10**6))

    k2 = (SUSDRF, USDRF, 8388608, 1, HOOK2)
    step("Uniswap pool USDrf to sUSDrf",
         "A trader buys sUSDrf with 100 USDrf through the Uniswap pool, which stakes the USDrf through RealFi to pay.",
         lambda: swap(k2, False, USDRF, SUSDRF, 100 * 10**6))

    ka = (SUSDRF, USDC, 0, 1, POOL_A)
    step("EulerSwap pool A sells sUSDrf for USDC",
         "A trader sells 300 sUSDrf to pool A, which borrows the USDC from RealFi's USDC vault to pay.",
         lambda: swap(ka, True, SUSDRF, USDC, 300 * 10**6))

    k1x = (SUSDRF, USDRF, 0, 1, XDESK["realfiPool"])
    step("RealFi exit desk buys sUSDrf",
         "A trader sells 75 sUSDrf to the RealFi group's exit desk, which borrows USDrf from RealFi's USDrf vault, the vault the loop also borrows from.",
         lambda: swap(k1x, True, SUSDRF, USDRF, 75 * 10**6))

    k2x = (SUSDRF, USDRF, 0, 1, XDESK["rwaPool"])
    step("RWA exit desk buys sUSDrf",
         "A trader sells 180 sUSDrf to the RWA group's exit desk, which borrows the USDrf from the RWA USDrf vault and parks the sUSDrf in usUSDrf.",
         lambda: swap(k2x, True, SUSDRF, USDRF, 180 * 10**6))

    give_susdrf(TRADER, 1000 * 10**6)  # setup: real sUSDrf for the router sale
    def router_sale():
        send(TRADER, SUSDRF, "approve(address,uint256)", XDESK["router"], 1000 * 10**6)
        send(TRADER, XDESK["router"], "sell((address,address,uint24,int24,address),uint256,uint256,address)",
             f"({SUSDRF},{USDRF},0,1,{XDESK['rwaPool']})", 1000 * 10**6, 0, TRADER)
    step("Exit router sells 1,000 sUSDrf to the RWA desk",
         "A trader sells 1,000 sUSDrf through the exit router, which runs the swap in one Euler batch so the sale's own sUSDrf backs its loan.", router_sale)

    step("EulerSwap pool A buys back",
         "A trader buys sUSDrf from pool A with 300 USDC, and the USDC repays pool A's loan.",
         lambda: swap(ka, False, USDC, SUSDRF, 300 * 10**6))

    def desk_unstake():
        send(DEV, XDESK["realfiDesk"], "startUnstake(uint256)", 75 * 10**6)
        send(DEV, XDESK["rwaDesk"], "startUnstake(uint256)", 1180 * 10**6)
    step("Exit desks start RealFi's 7-day unstake",
         "Each exit desk sends the sUSDrf it just bought into RealFi's 7-day unstake; their base sUSDrf stays parked.", desk_unstake)

    def loop_unwind():
        rf, eu = cast("format-bytes32-string", "realfi"), cast("format-bytes32-string", "euler")
        debt = int(call(LOOP_CTRL, "getMarketDebtValue(bytes32)(uint256)", eu)) / 1e18
        send(KEEPER, LOOP_CTRL, "deleverage(bytes32,bytes32,uint256,uint256)", eu, rf, int(debt * 0.25 * 1e6), 0)
    step("Loop vault unwinds through instant unstake",
         "The keeper unwinds a quarter of the loop vault's loan, unstaking sUSDrf at once through RealFi's instant unstake list.", loop_unwind)

    def desk_settle():
        rpc("evm_increaseTime", [7 * 86400 + 60]); rpc("evm_mine", [])
        send(DEV, XDESK["realfiDesk"], "settle()")
        send(DEV, XDESK["rwaDesk"], "settle()")
    step("Seven days later the desks repay",
         "Seven days pass, the unstake pays out USDrf, and each exit desk redeems its usUSDrf for that USDrf and repays its own loan.", desk_settle)

    # The admin Safe's way out, once a desk owes nothing: 10 sUSDrf back from the RealFi desk, and its leftover USDrf
    left = bal(USDRF, XDESK["realfiDesk"])
    send(EULER_SAFE, XDESK["realfiDesk"], "unpark(uint256,address)", 10 * 10**6, DEV)
    if left: send(EULER_SAFE, XDESK["realfiDesk"], "withdrawIdle(address,address,uint256)", USDRF, DEV, left)
    print(f"the admin Safe took back {usd(bal(SUSDRF, DEV))} sUSDrf and {usd(left)} leftover USDrf from the RealFi desk", flush=True)

    json.dump({"block": tip, "desk": XDESK, "steps": STEPS, "unknown": UNKNOWN}, open(os.path.join(HERE, "smoke.json"), "w"), indent=1)
    if UNKNOWN: print("addresses not in any box:", UNKNOWN)
    print("wrote smoke.json")


if __name__ == "__main__":
    main()
