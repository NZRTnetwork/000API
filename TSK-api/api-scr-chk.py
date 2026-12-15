r"""
api-scr-chk.py — X40-TSK-002. Check the live X40 API APP on api.nzrtnetwork.com. Read-only, pays nothing.

Checks: the page answers 200; /app/health is ok on Base mainnet at the X40 price; a paid endpoint answers
402 with the payment the X40 SMY sets (network, amount, payTo). Prints one line per check and one
RESULT: line. Exit 0 all ok / 5 a check failed / 6 API not reachable.

Usage:
    python api-scr-chk.py
    python api-scr-chk.py --url https://api.nzrtnetwork.com
"""
import argparse
import base64
import json
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# From x40.md (VLT BUS X40): Base mainnet, $0.005 a request, payTo
NETWORK = "eip155:8453"
PRICE = "$0.005"
AMOUNT = "5000"  # $0.005 in USDC (6 decimals)
PAY_TO = "0x9a0257a60822F700331ef74a908f9D710Ba69013"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "nzt-api-scr-chk", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def main():
    ap = argparse.ArgumentParser(description="Check the live X40 API APP (X40-TSK-002). Read-only.")
    ap.add_argument("--url", default="https://api.nzrtnetwork.com", help="API base URL")
    args = ap.parse_args()
    base = args.url.rstrip("/")
    fails = []

    def check(name, ok, got):
        print(f"{'OK  ' if ok else 'FAIL'} {name}: {got}")
        if not ok:
            fails.append(name)

    try:
        code, _, _ = get(base + "/")
    except OSError as e:
        print(f"ERROR: {base} not reachable: {e}")
        sys.exit(6)
    check("page", code == 200, f"HTTP {code}")

    code, _, body = get(base + "/app/health")
    try:
        h = json.loads(body)
    except ValueError:
        h = {}
    check("health", code == 200 and h.get("status") == "ok", f"HTTP {code} status={h.get('status')}")
    check("health network", h.get("network") == NETWORK, h.get("network"))
    check("health price", h.get("price") == PRICE, h.get("price"))

    code, hdr, _ = get(base + "/app/wiki/search?q=sai")
    check("paid endpoint asks for payment", code == 402, f"HTTP {code}")
    raw = next((v for k, v in hdr.items() if k.lower() in ("payment-required", "x-payment-required")), "")
    try:
        acc = json.loads(base64.b64decode(raw))["accepts"][0]
    except (ValueError, KeyError, IndexError):
        acc = {}
    check("402 network", acc.get("network") == NETWORK, acc.get("network"))
    check("402 amount", str(acc.get("amount", "")) == AMOUNT, acc.get("amount", acc.get("price")))
    check("402 payTo", (acc.get("payTo") or "").lower() == PAY_TO.lower(), acc.get("payTo"))

    if fails:
        print(f"RESULT: X40 API APP check FAILED — {', '.join(fails)}")
        sys.exit(5)
    print(f"RESULT: X40 API APP ok — {base} live, {NETWORK}, {PRICE} a request, payTo {PAY_TO[:10]}…")


if __name__ == "__main__":
    main()
