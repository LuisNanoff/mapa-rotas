"""Baixa a base aberta de rotas (airline-route-data) e gera data.json para o mapa.

Uso: python3 scripts/build_data.py [saida.json]
Grava só se as rotas mudaram, para não criar commits à toa.
"""
import collections, json, os, sys, urllib.request

SRC = "https://raw.githubusercontent.com/Jonty/airline-route-data/main/airline_routes.json"
API = "https://api.github.com/repos/Jonty/airline-route-data/commits?path=airline_routes.json&per_page=1"
OUT = sys.argv[1] if len(sys.argv) > 1 else "data.json"
# territórios que a fonte classifica no continente errado
OVERRIDE = {'CW':'NA','BQ':'NA','SX':'NA','AW':'NA','GP':'NA','MQ':'NA','BL':'NA','MF':'NA','PM':'NA','GF':'SA',
            'RE':'AF','YT':'AF','PF':'OC','NC':'OC','WF':'OC','TR':'EU','CY':'EU','EG':'AF','GL':'NA'}

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "mapa-rotas-updater"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

d = get(SRC)
try:
    updated = get(API)[0]["commit"]["committer"]["date"][:10]
except Exception:
    updated = None

keys = sorted(k for k, a in d.items() if a.get("latitude") not in (None, "") and a.get("longitude") not in (None, ""))
idx = {k: i for i, k in enumerate(keys)}
car, carl = {}, []
def ci(c):
    k = (c.get("iata") or "") + "|" + c["name"]
    if k not in car:
        car[k] = len(carl); carl.append([c.get("iata") or "", c["name"]])
    return car[k]

maj = collections.defaultdict(collections.Counter)
for k in keys:
    a = d[k]
    if a.get("continent"): maj[a.get("country_code") or ""][a["continent"]] += 1

ap, rt = [], []
for k in keys:
    a = d[k]; cc = a.get("country_code") or ""
    lat, lon = round(float(a["latitude"]), 3), round(float(a["longitude"]), 3)
    ct = OVERRIDE.get(cc) or (maj[cc].most_common(1)[0][0] if maj[cc] else (a.get("continent") or ""))
    if cc == "RU" and lon > 60: ct = "AS"
    ap.append([k, a["name"], a.get("city_name") or "", a.get("country") or "", cc, lat, lon, a.get("icao") or "", ct])
    rt.append([[idx[r["iata"]], r.get("km") or 0, r.get("min") or 0] + [ci(c) for c in r["carriers"]]
               for r in a["routes"] if r["iata"] in idx])

new = {"a": ap, "c": carl, "r": rt}
try:
    old = json.load(open(OUT))
    same = {k: old.get(k) for k in ("a", "c", "r")} == new
except Exception:
    old, same = {}, False
if same:
    print("Sem mudanças nas rotas."); sys.exit(0)
new = {"u": updated or old.get("u") or "", **new}
json.dump(new, open(OUT, "w"), separators=(",", ":"), ensure_ascii=False)
print(f"data.json atualizado: {len(ap)} aeroportos, {sum(map(len, rt))} rotas, fonte de {updated}.")
