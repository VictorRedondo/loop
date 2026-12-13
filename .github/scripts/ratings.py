# Nota global de Loop en la App Store: suma las valoraciones de todas las tiendas
# (lookup publico de Apple) y guarda ratings.json. Lo lee el worker loop-resenas.
# Apple bloquea el lookup desde Cloudflare Workers (403), por eso va aqui.
import json, os, urllib.request
from concurrent.futures import ThreadPoolExecutor

APP_ID = "6827310005"
COUNTRIES = "af al dz ao ai ag ar am au at az bs bh bb by be bz bj bm bt bo ba bw br vg bn bg bf kh cm ca cv ky td cl cn co cd cg cr ci hr cy cz dk dm do ec eg sv ee sz fj fi fr ga gm ge de gh gr gd gt gw gy hn hk hu is in id iq ie il it jm jp jo kz ke kr xk kw kg la lv lb lr ly lt lu mo mg mw my mv ml mt mr mu mx fm md mn me ms ma mz mm na nr np nl nz ni ne ng mk no om pk pw pa pg py pe ph pl pt qa ro ru rw kn lc vc st sa sn rs sc sl sg sk si sb za es lk sr se ch tw tj tz th to tt tn tr tm tc ug ua ae gb us uy uz vu ve vn ye zm zw".split()
PATH = "ratings.json"

def lookup(cc):
    url = f"https://itunes.apple.com/lookup?id={APP_ID}&country={cc}"
    for _ in range(3):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                res = json.load(r).get("results") or []
                if not res:
                    return cc, None
                a = res[0]
                n = int(a.get("userRatingCount") or 0)
                return cc, ([n, round(float(a.get("averageUserRating") or 0), 4)] if n else None)
        except Exception:
            pass
    return cc, "error"

old = {}
if os.path.exists(PATH):
    old = json.load(open(PATH)).get("countries", {})

with ThreadPoolExecutor(8) as ex:
    results = list(ex.map(lookup, COUNTRIES))

errors = [cc for cc, v in results if v == "error"]
if len(errors) > len(COUNTRIES) // 2:
    raise SystemExit(f"Demasiados errores: {len(errors)}")

countries = {}
for cc, v in results:
    if v == "error":
        if cc in old:
            countries[cc] = old[cc]   # si falla un pais, se conserva el dato anterior
    elif v:
        countries[cc] = v

count = sum(v[0] for v in countries.values())
avg = round(sum(v[0] * v[1] for v in countries.values()) / count, 2) if count else None
out = {"avg": avg, "count": count, "countries": dict(sorted(countries.items()))}
json.dump(out, open(PATH, "w"), ensure_ascii=False, indent=1)
open(PATH, "a").write("\n")
print(json.dumps(out), "errores:", errors)
