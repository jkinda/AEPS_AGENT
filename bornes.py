"""Propose l'emplacement des bornes-fontaines d'après les maisons : 50 ménages au plus par borne, 500 m au plus en marchant."""
import csv, gzip, io, json, math, os, random, urllib.error, urllib.parse, urllib.request
import numpy as np
import altitudes, conformite, nouveau
ICI = os.path.dirname(os.path.abspath(__file__)); DOSSIER = os.path.join(ICI, "maisons"); OVERPASS = "https://overpass-api.de/api/interpreter"
AUTRES = {"school","kindergarten","college","university","hospital","clinic","church","mosque","chapel","temple","public","government","industrial","warehouse","toilets","roof","construction","ruins","shed","barn","stable","sty","farm_auxiliary","greenhouse","service","water_tower","storage_tank","transformer_tower","garage","commercial","retail","office"}

def fichiers(lat, lon, r):
    """Bâtiments des fichiers CSV posés dans le dossier maisons, à moins de r mètres."""
    dla, dlo = r/110600, r/(111320*math.cos(math.radians(lat))); P, noms = [], []
    for n in sorted(os.listdir(DOSSIER)) if os.path.isdir(DOSSIER) else []:
        if not n.lower().endswith((".csv", ".csv.gz")): continue
        ch = os.path.join(DOSSIER, n)
        with (gzip.open(ch, "rt", encoding="utf-8", errors="replace") if n.lower().endswith(".gz") else open(ch, encoding="utf-8", errors="replace")) as f:
            t = f.readline().lstrip("\ufeff"); s = ";" if t.count(";") > t.count(",") else ","; h = [c.strip().strip('"').lower() for c in t.split(s)]
            if "latitude" not in h or "longitude" not in h: raise ValueError(f"{n} : colonnes latitude et longitude introuvables.")
            a, b, c = h.index("latitude"), h.index("longitude"), h.index("confidence") if "confidence" in h else None; m = max(a, b, c or 0)+1; av = len(P)
            for l in f:
                q = l.split(s, m)
                try: la, lo = float(q[a].replace(",", ".") if s == ";" else q[a]), float(q[b].replace(",", ".") if s == ";" else q[b])
                except (ValueError, IndexError): continue
                if abs(la-lat) <= dla and abs(lo-lon) <= dlo and math.hypot((la-lat)/dla, (lo-lon)/dlo) <= 1 and (c is None or float(q[c] or 1) >= .7): P.append((la, lo))
            if len(P) > av: noms.append(n)
    return P, noms

def osm(lat, lon, r):
    """Maisons et voies d'OpenStreetMap, par le service public Overpass."""
    z = f"(around:{r:.0f},{lat:.6f},{lon:.6f})"
    q = f'[out:json][timeout:50];(way["building"]{z};node["building"]{z};relation["building"]{z};);out tags center;way["highway"~"^(trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|track|path|road)$"]{z};out tags geom;'
    try:
        with urllib.request.urlopen(urllib.request.Request(OVERPASS, data=urllib.parse.urlencode({"data": q}).encode(), headers=altitudes.AGENT), timeout=70) as f: d = json.loads(f.read().decode())
    except urllib.error.HTTPError as e: raise OSError("le service Overpass est occupé, réessayez dans quelques minutes" if e.code in (429, 504) else f"le service Overpass répond {e.code}") from None
    P, V = [], []
    for e in d.get("elements", []):
        t = e.get("tags", {})
        if "building" in t:
            c = e.get("center", e)
            if t["building"] not in AUTRES and not {"amenity","shop","office"} & set(t) and "lat" in c: P.append((c["lat"], c["lon"]))
        elif "geometry" in e: V.append([(g["lat"], g["lon"]) for g in e["geometry"] if g])
    return P, V

def affecter(D, w, cap):
    """Chaque maison va à la borne la plus proche qui a encore de la place ; d'abord celles qui ont le plus à perdre."""
    k = D.shape[1]; o = np.sort(D, axis=1); perte = (o[:,1]-o[:,0]) if k > 1 else -D[:,0]; libre = np.full(k, float(cap)); a = np.full(len(D), -1)
    for i in np.argsort(-perte):
        for b in np.argsort(D[i]):
            if libre[b] >= w[i]-1e-9: a[i] = b; libre[b] -= w[i]; break
    return a

def repartir(X, w, portee, cible, cap=50.):
    """Plus petit nombre de bornes tel que la part voulue des ménages soit servie à moins de `portee`, 50 ménages par borne."""
    rng = random.Random(1); tot = w.sum(); k0 = max(1, math.ceil(tot/cap-1e-9)); meilleur = None
    for k in range(k0, min(len(X), 2*k0+12)+1):
        for essai in range(6):
            C = [X[rng.randrange(len(X))]]
            while len(C) < k:
                d = np.min(np.linalg.norm(X[:,None]-np.array(C)[None], axis=2), axis=1)**2*w; s = d.sum(); C.append(X[rng.choices(range(len(X)), d/s)[0]] if s > 0 else X[rng.randrange(len(X))])
            C = np.array(C, float)
            for _ in range(15):
                D = np.linalg.norm(X[:,None]-C[None], axis=2); a = affecter(D, w, cap); N = C.copy()
                for b in range(k):
                    m = (a == b) & (D[:,b] <= 1.6*portee)
                    if m.any(): N[b] = np.average(X[m], axis=0, weights=w[m])
                if np.abs(N-C).max() < 1: break
                C = N
            D = np.linalg.norm(X[:,None]-C[None], axis=2); a = affecter(D, w, cap); r = bilan(D, w, a, portee)
            if meilleur is None or (min(r["part"], cible), -k, r["part"], -r["moyenne"]) > (min(meilleur[2]["part"], cible), -len(meilleur[0]), meilleur[2]["part"], -meilleur[2]["moyenne"]): meilleur = (C, a, r)
        if meilleur[2]["part"] >= cible: break
    return meilleur
def bilan(D, w, a, portee):
    d = np.where(a >= 0, D[np.arange(len(D)), np.maximum(a, 0)], np.inf); ok = d <= portee; f = d[np.isfinite(d)]
    return dict(part=float(w[ok].sum()/w.sum()), moyenne=float(np.average(f, weights=w[np.isfinite(d)])) if len(f) else 0., charges=[float(w[a == b].sum()) for b in range(D.shape[1])])

def vers_voie(p, V, lim=60.):
    """Point le plus proche sur une voie, s'il est à moins de `lim` mètres : une borne se place au bord d'un chemin public."""
    m, q = lim, None
    for l in V:
        for (x1, y1), (x2, y2) in zip(l, l[1:]):
            L = (x2-x1)**2+(y2-y1)**2; t = 0 if not L else max(0, min(1, ((p[0]-x1)*(x2-x1)+(p[1]-y1)*(y2-y1))/L)); u = (x1+t*(x2-x1), y1+t*(y2-y1)); d = math.dist(p, u)
            if d < m: m, q = d, u
    return q

def menages(v):
    N = lambda k, n, a, b: nouveau.nombre(v.get(k), n, a, b)
    n = N("horizon","Horizon du projet",2020,2100)-N("annee","Année du recensement",1990,2100); pop = round(N("population","Population recensée",50,50000)*(1+N("taux_pct","Accroissement annuel, en %",0,10)/100)**n)
    return round(pop*N("desserte_pct","Taux de desserte, en %",5,100)/100)/N("taille_menage","Personnes par ménage",1,20)

def proposer(j):
    lat, lon, r = float(j["lat"]), float(j["lon"]), max(200., min(6000., float(j.get("rayon") or 2000))); z = int(j.get("zone") or altitudes.zone(lon)); v = j.get("valeurs") or {}; M = menages(v); det = nouveau.nombre(v.get("detour"), "Coefficient de détour des conduites", 1, 2); av, V = [], []
    P, noms = fichiers(lat, lon, r); src = "fichier "+", ".join(noms)
    if not P: P, V = osm(lat, lon, r); src = "OpenStreetMap"
    vide = f"Aucune maison trouvée à moins de {r:.0f} m" + (" sur OpenStreetMap" if not noms else "") + ". Placez les bornes à la main, ou posez un fichier Google Open Buildings dans le dossier maisons (voir LISEZMOI.txt)."
    if not P: raise ValueError(vide)
    U = np.array([altitudes.vers_utm(a, b, z) for a, b in P]); par = M/len(P)
    if par > 25: raise ValueError(f"{len(P)} maisons repérées seulement pour {M:.0f} ménages : la carte est trop incomplète pour proposer des bornes.")
    if par > 3: av.append(f"{len(P)} maisons repérées pour {M:.0f} ménages à l'horizon : la carte est sans doute incomplète. Complétez-la avant de fixer les emplacements.")
    if len(P) > 1200:                                                          # regroupe les maisons voisines pour garder un calcul rapide
        c = 20.
        while True:
            g = {}; [g.setdefault((int(x//c), int(y//c)), []).append((x, y)) for x, y in U]
            if len(g) <= 1200: break
            c *= 1.4
        X = np.array([np.mean(q, axis=0) for q in g.values()]); w = np.array([len(q)*par for q in g.values()])
        if w.max() > 50: raise ValueError("Habitat trop dense pour cette méthode : réduisez le rayon.")
    else: X, w = U, np.full(len(U), par)
    portee = 500/det; cible = max(.5, min(1., float(j.get("cible") or .95))); C, a, res = repartir(X, w, portee, cible)
    if V:
        Vu = [[altitudes.vers_utm(a_, b_, z) for a_, b_ in l] for l in V]; S = np.array([vers_voie(p, Vu) or p for p in C]); D = np.linalg.norm(X[:,None]-S[None], axis=2); a2 = affecter(D, w, 50.); r2 = bilan(D, w, a2, portee)
        if r2["part"] >= min(cible, res["part"])-1e-9: C, a, res = S, a2, r2
    if res["part"] < cible: av.append(f"Même avec {len(C)} bornes, {100*res['part']:.0f} % des ménages seulement sont à moins de 500 m : habitat dispersé. Prévoyez des points d'eau séparés pour les maisons isolées.")
    LL = [altitudes.depuis_utm(x, y, z) for x, y in C]; Z = [(None, "")]*len(C)
    try: Z = altitudes.altitudes(LL)
    except (OSError, ValueError, KeyError): av.append("Altitudes non lues : à saisir ou à importer.")
    Dm = np.linalg.norm(U[:,None]-C[None], axis=2).min(axis=1)*det
    return dict(etat="fini", zone=z, source=src, menages=round(M), par_maison=round(par, 2), part=math.floor(100*res["part"]+1e-9), plus_proche=round(float(np.bincount(np.linalg.norm(X[:,None]-C[None], axis=2).argmin(axis=1), weights=w, minlength=len(C)).max())), distance_max=round(float(Dm.max())), distance_moyenne=round(float(Dm.mean())), avertissements=av,
        bornes=[dict(x=round(float(x),1), y=round(float(y),1), z=None if h is None else round(h,1), origine=o, menages=round(c)) for (x, y), (h, o), c in zip(C, Z, res["charges"])], maisons=[[round(float(x)), round(float(y)), round(la,6), round(lo,6)] for (x, y), (la, lo) in list(zip(U, P))[:6000]])

def distances(maisons, bornes, detour):
    """Pour le contrôle : distance à pied de chaque maison à sa borne la plus proche, et ménages (en part) par borne."""
    U = np.array([[m[0], m[1]] for m in maisons], float); D = np.linalg.norm(U[:,None]-np.array(bornes, float)[None], axis=2); return D.min(axis=1)*detour, np.bincount(D.argmin(axis=1), minlength=len(bornes))/len(U)
