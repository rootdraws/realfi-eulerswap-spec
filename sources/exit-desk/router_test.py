#!/usr/bin/env python3
"""On the copy as the smoke test left it: the same sUSDrf sale to the RWA exit desk, sent straight through Uniswap's
router and through ExitRouter (the swap inside one EVC batch). A test lender first deposits USDrf, so the desk's
collateral is the limit, not the vault's cash. It starts from a fresh copy seeded as in the smoke test."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smoke as s

REPO = s.USUSDRF_REPO
d = s.XDESK  # filled by seed()
WHO = "0x000000000000000000000000000000000000B0B0"  # a fresh seller


def desk():
    return (s.usd(int(s.call(d["wrapper"], "convertToAssets(uint256)(uint256)", s.bal(d["wrapper"], d["rwaDesk"])))),
            s.usd(int(s.call(s.RWA_USDRF, "debtOf(address)(uint256)", d["rwaDesk"]))))


def attempt(label, fn, amount):
    snap = s.rpc("evm_snapshot", [])
    s.give_susdrf(WHO, amount * 10**6)
    before = s.bal(s.USDRF, WHO)
    try:
        fn(amount)
        coll, owed = desk()
        print(f"  {label}, {amount} sUSDrf: filled, seller got {s.usd(s.bal(s.USDRF, WHO) - before)} USDrf; desk holds {coll} usUSDrf and owes {owed}")
    except Exception as e:
        print(f"  {label}, {amount} sUSDrf: failed ({str(e)[:60]})")
    s.rpc("evm_revert", [snap])


def main():
    tip = s.reset()
    s.seed(tip)
    print(f"fresh copy at block {tip}, seeded as in the smoke test's step 1")
    KEY = (s.SUSDRF, s.USDRF, 0, 1, d["rwaPool"])
    s.rpc("anvil_setBalance", [WHO, hex(10**19)])
    out = subprocess.run(["forge", "create", "src/ExitRouter.sol:ExitRouter", "--rpc-url", s.F, "--unlocked", "--from", WHO, "--broadcast",
                          "--constructor-args", s.PM, s.EVC], cwd=REPO, capture_output=True, text=True)
    router = next((l.split()[-1] for l in out.stdout.splitlines() if "Deployed to" in l), None)
    if not router: raise SystemExit(out.stdout[-1500:] + out.stderr[-1500:])
    print("ExitRouter", router)
    s.realfi_list(WHO); s.realfi_list(router)  # RealFi lists the router: sUSDrf passes through it
    s.realfi_list(s.LENDER)
    s.give(s.USDRF, s.LENDER, 3000 * 10**6)
    s.send(s.LENDER, s.USDRF, "approve(address,uint256)", s.RWA_USDRF, 3000 * 10**6)
    s.send(s.LENDER, s.RWA_USDRF, "deposit(uint256,address)", 3000 * 10**6, s.LENDER)
    coll, owed = desk()
    print(f"RWA desk before: {coll} usUSDrf wrapped, owes {owed}; the RWA USDrf vault holds {s.usd(int(s.call(s.RWA_USDRF, 'cash()(uint256)')))} USDrf idle")

    def direct(a): s.swap(KEY, True, s.SUSDRF, s.USDRF, a * 10**6, frm=WHO)
    def batched(a):
        s.send(WHO, s.SUSDRF, "approve(address,uint256)", router, a * 10**6)
        key = f"({','.join(map(str, KEY))})"
        s.send(WHO, router, "sell((address,address,uint24,int24,address),uint256,uint256,address)", key, a * 10**6, 0, WHO)
    for a in (180, 400):
        attempt("Straight through Uniswap", direct, a)
    for a in (400, 1000, 1950, 2050):
        attempt("Through ExitRouter", batched, a)
    print("the copy now holds this test's state; rerun smoke.py to rebuild the smoke test's")


if __name__ == "__main__":
    main()
