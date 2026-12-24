"""Coordonnées UTM et altitudes du terrain. Les altitudes de satellite sont approximatives : levé obligatoire avant exécution."""
import array, json, math, os, sys, time, urllib.parse, urllib.request
ICI = os.path.dirname(os.path.abspath(__file__)); MNT = os.path.join(ICI, "altitudes"); AGENT = {"User-Agent": "AEPS-avant-projet/7 (outil local de prédimensionnement)"}
A, F_, K0 = 6378137.0, 1/298.257223563, .9996
N_ = F_/(2-F_); RA = A/(1+N_)*(1+N_**2/4+N_**4/64)
AL = (N_/2-2*N_**2/3+5*N_**3/16, 13*N_**2/48-3*N_**3/5, 61*N_**3/240); BE = (N_/2-2*N_**2/3+37*N_**3/96, N_**2/48+N_**3/15, 17*N_**3/480); DE = (2*N_-2*N_**2/3-2*N_**3, 7*N_**2/3-8*N_**3/5, 56*N_**3/15)

def zone(lon): return int((lon+180)//6)+1
def vers_utm(lat, lon, z):
    """WGS84 vers UTM Nord (séries de Krüger, précision millimétrique)."""
    p, l = math.radians(lat), math.radians(lon-(6*z-183)); e = 2*math.sqrt(N_)/(1+N_)
    t = math.sinh(math.atanh(math.sin(p))-e*math.atanh(e*math.sin(p))); xi, eta = math.atan2(t, math.cos(l)), math.atanh(math.sin(l)/math.sqrt(1+t*t))
    x = eta+sum(a*math.cos(2*j*xi)*math.sinh(2*j*eta) for j, a in enumerate(AL, 1)); y = xi+sum(a*math.sin(2*j*xi)*math.cosh(2*j*eta) for j, a in enumerate(AL, 1))
    return 500000+K0*RA*x, K0*RA*y
def depuis_utm(x, y, z):
    xi, eta = y/(K0*RA), (x-500000)/(K0*RA)
    a = xi-sum(b*math.sin(2*j*xi)*math.cosh(2*j*eta) for j, b in enumerate(BE, 1)); b_ = eta-sum(b*math.cos(2*j*xi)*math.sinh(2*j*eta) for j, b in enumerate(BE, 1))
    c = math.asin(math.sin(a)/math.cosh(b_)); return math.degrees(c+sum(d*math.sin(2*j*c) for j, d in enumerate(DE, 1))), 6*z-183+math.degrees(math.atan2(math.sinh(b_), math.cos(a)))

_tuiles = {}
def hgt(lat, lon):
    """Altitude lue dans une dalle SRTM .hgt posée dans le dossier altitudes, par interpolation ; None si absente."""
    la, lo = math.floor(lat), math.floor(lon); nom = f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}.hgt"
    if nom not in _tuiles:
        ch = next((os.path.join(MNT, n) for n in (os.listdir(MNT) if os.path.isdir(MNT) else []) if n.lower() == nom.lower()), None); _tuiles[nom] = None
        if ch:
            d = array.array("h"); d.frombytes(open(ch, "rb").read()); sys.byteorder == "little" and d.byteswap(); c = math.isqrt(len(d))
            if c*c == len(d) and c in (1201, 3601): _tuiles[nom] = (c, d)
    if not _tuiles[nom]: return None
    c, d = _tuiles[nom]; u, v = (lat-la)*(c-1), (lon-lo)*(c-1); i, j = min(int(u), c-2), min(int(v), c-2); a, b = u-i, v-j; g = lambda k, m: d[(c-1-k)*c+m]
    q = [g(i,j), g(i,j+1), g(i+1,j), g(i+1,j+1)]
    return None if min(q) < -500 else q[0]*(1-a)*(1-b)+q[1]*(1-a)*b+q[2]*a*(1-b)+q[3]*a*b

_dernier = [0.]
def _json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=20) as r: return json.loads(r.read().decode())
def altitudes(pts):
    """[(lat, lon)] -> [(altitude ou None, origine)]. D'abord les dalles locales, puis le service public Open Topo Data."""
    out = [(hgt(*p), "MNT SRTM, dalle locale") for p in pts]; vide = [i for i, (z, _) in enumerate(out) if z is None]
    for k in range(0, len(vide), 100):
        l = vide[k:k+100]; time.sleep(max(0, 1.1-(time.time()-_dernier[0]))); _dernier[0] = time.time()      # un appel par seconde au plus
        r = _json("https://api.opentopodata.org/v1/srtm30m?interpolation=bilinear&locations="+"|".join(f"{pts[i][0]:.6f},{pts[i][1]:.6f}" for i in l))
        if r.get("status") != "OK" or len(r["results"]) != len(l): raise OSError("réponse inattendue du service d'altitude")
        for i, x in zip(l, r["results"]): out[i] = (x["elevation"], "MNT SRTM 30 m, Open Topo Data")
    return out

def placer(j):
    """Points cliqués sur la carte : ajoute X, Y (UTM) et altitude."""
    P = [(float(p["lat"]), float(p["lon"])) for p in j["points"]][:300]; z = int(j.get("zone") or zone(P[0][1]))
    if not 1 <= z <= 60 or any(not (0 <= a <= 84 and -180 <= b <= 180) for a, b in P): raise ValueError("Point hors de l'hémisphère nord.")
    err = ""; alt = [(None, "")]*len(P); q = [i for i, p in enumerate(j["points"][:300]) if p.get("altitude", True)]
    if q:
        try:
            for i, a in zip(q, altitudes([P[i] for i in q])): alt[i] = a
        except (OSError, ValueError, KeyError) as e: err = f"Altitudes indisponibles ({e}). Vérifiez la connexion, posez une dalle SRTM dans le dossier altitudes, ou saisissez-les."
    return dict(etat="fini", zone=z, erreur=err, points=[dict(x=round(u[0],1), y=round(u[1],1), z=None if a[0] is None else round(a[0],1), origine=a[1]) for u, a in zip([vers_utm(*p, z) for p in P], alt)])
def inverse(j): z = int(j["zone"]); return dict(etat="fini", points=[dict(zip(("lat","lon"), depuis_utm(float(x), float(y), z))) for x, y in j["points"][:300]])
def lieu(j):
    q = str(j.get("nom", "")).strip()[:80]
    if len(q) < 2: raise ValueError("Écrivez un nom de lieu.")
    r = _json("https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=bf&q="+urllib.parse.quote(q))
    return dict(etat="fini", lat=float(r[0]["lat"]), lon=float(r[0]["lon"]), nom=r[0]["display_name"]) if r else dict(etat="erreur", message=f"« {q} » introuvable. Entrez les coordonnées, par exemple 9,4736 ; -2,7933.")
