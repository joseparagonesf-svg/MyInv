"""Descarga precios de los ETFs de isins.txt (Yahoo Finance, Xetra) y escribe prices.json."""
import json, sys, time, urllib.parse, urllib.request

H = {"User-Agent": "Mozilla/5.0"}
RANGES = {"1D": ("1d", "5m"), "1S": ("5d", "30m"), "1M": ("1mo", "1d"), "MAX": ("10y", "1d")}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=30) as r:
        return json.load(r)


def symbol(isin):
    q = get("https://query2.finance.yahoo.com/v1/finance/search?quotesCount=10&newsCount=0&q=" + isin)["quotes"]
    syms = [x["symbol"] for x in q if x.get("symbol")]
    # Xetra (.DE) cotiza en EUR, como Trade Republic
    return next((s for s in syms if s.endswith(".DE")), syms[0] if syms else None)


def chart(sym, rng, iv):
    r = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval={iv}")["chart"]["result"][0]
    closes = r["indicators"]["quote"][0]["close"]
    return r["meta"], [[t, round(c, 4)] for t, c in zip(r.get("timestamp", []), closes) if c is not None]


out = {"updated": int(time.time() * 1000), "etfs": {}}
for line in open("isins.txt"):
    parts = line.split("#")[0].split()
    if not parts:
        continue
    isin = parts[0].upper()
    try:
        sym = parts[1] if len(parts) > 1 else symbol(isin)
        e = {"symbol": sym}
        for k, (rng, iv) in RANGES.items():
            meta, e[k] = chart(sym, rng, iv)
            if k == "1D":
                e["price"] = meta["regularMarketPrice"]
                e["prevClose"] = meta.get("chartPreviousClose") or meta.get("previousClose")
                e["currency"] = meta.get("currency")
                e["asOf"] = time.strftime("%Y-%m-%d", time.gmtime(meta["regularMarketTime"]))
        assert e["price"] > 0 and e["MAX"], "sin datos"
        assert e["currency"] == "EUR", f"{sym} cotiza en {e['currency']}, pon el símbolo en EUR en isins.txt"
        out["etfs"][isin] = e
        print(isin, sym, e["currency"], e["price"], {k: len(e[k]) for k in RANGES})
    except Exception as err:  # un ETF que falla no tumba los demás
        print(isin, "ERROR", err, file=sys.stderr)

if not out["etfs"]:
    sys.exit("No se pudo descargar ningún precio")
json.dump(out, open("prices.json", "w"), separators=(",", ":"))
