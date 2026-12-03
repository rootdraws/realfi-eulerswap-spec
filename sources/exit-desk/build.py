#!/usr/bin/env python3
"""Builds flows.html from smoke.json; lists only those of Fabio's contracts that have code on the copy right now."""
import json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = [("Loop vault", "0xEa850E35cfd58B187082d710Dc27fA962f0029cA"), ("Loop controller", "0x184859Cf66Ad9bAAeD39e43c71CA8fcE03166fD4"),
         ("Loop withdrawal handler", "0x41072699a6dE2D468049c66EAE16602EEa0fC23c"), ("Loop RealFi adapter", "0x9a5D7C03261a1E2c7DBf74Aec9419b0F92dA9E1E"),
         ("Loop Euler adapter", "0xF1c414044f91D42b2cea8F0c6d8eE2E26d4bD61F"), ("Uniswap pool USDC/USDrf hook", "0x78D792eA0c1e125839ce12163c4D1FDf0158fAc8"),
         ("Uniswap pool USDC/USDrf treasury", "0xDFFa7b67cAD490a6e5AEab414E8f6513723E0C40"), ("Uniswap pool sUSDrf/USDrf hook", "0xFd1A7b704f5283Cc187Cd408fb57Da630B3a3AC8"),
         ("Uniswap pool sUSDrf/USDrf treasury", "0xc4729BbAF23Fc8801e1Fd7f8739d4FB5dC6d7775"), ("EulerSwap pool A (ours)", "0x648fEC6Dc80317054Cf5039B61fE0C78F08228a8"),
         ]
data = json.load(open(os.path.join(HERE, "smoke.json")))
d = data["desk"]
PARTS += [("usUSDrf vault (ours)", d["ush"]), ("usUSDrf wrapper (ours)", d["wrapper"]), ("RealFi exit desk (ours)", d["realfiDesk"]), ("RealFi exit desk pool (ours)", d["realfiPool"]), ("RWA exit desk (ours)", d["rwaDesk"]), ("RWA exit desk pool (ours)", d["rwaPool"]), ("Exit router (ours)", d["router"])]
live = [(n, a) for n, a in PARTS if len(subprocess.run(["cast", "code", a, "-r", "http://127.0.0.1:8611"], capture_output=True, text=True).stdout.strip()) > 2]
missing = [n for n, a in PARTS if (n, a) not in live]
if missing: print("no code on the copy:", missing)
html = open(os.path.join(HERE, "flows.template.html")).read().replace("__DATA__", json.dumps(data)).replace("__PARTS__", json.dumps(live))
open(os.path.join(HERE, "flows.html"), "w").write(html)
print(f"wrote flows.html with {len(live)} of {len(PARTS)} contracts")
