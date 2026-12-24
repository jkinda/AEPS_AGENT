"""Lecture d'un levé GPS (CSV ou GPX) et rapprochement avec les points déjà placés."""
import csv, math, re, statistics, unicodedata
import xml.etree.ElementTree as ET
import altitudes
APPAREILS = {"topo":"Levé topographique", "gnss":"Levé GNSS différentiel", "poche":"GPS de poche, approximatif"}
approx = lambda s: "MNT" in str(s) or "GPS de poche" in str(s)
ALIAS = dict(nom=("nom","name","id","point","pt","code","label","matricule","n","no","num","numero"), lat=("lat","latitude"), lon=("lon","long","lng","longitude"), x=("x","est","easting","e","utmx","utme"), y=("y","nord","northing","utmy","utmn"), z=("z","alt","altitude","ele","elev","elevation","cote","hauteur","height","h"))
net = lambda s: re.sub(r"[^a-z0-9]", "", re.sub(r"\(.*?\)|\[.*?\]", "", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()))
def nb(s):
    s = str(s).strip().replace("\u00a0", "").replace(" ", "")
    if s.count(",") == 1 and "." not in s: s = s.replace(",", ".")
    try: v = float(s)
    except ValueError: return None
    return v if math.isfinite(v) else None

def genre(nom):
    n = net(nom); m = re.fullmatch(r"(bornefontaine|borne|fontaine|bf|b)0*(\d*)", n)
    if m: return "BF", int(m[2]) if m[2] else None
    if re.match(r"(chateau|chateaudeau|reservoir|cuve|ce)\d*$", n): return "CE", 0
    m = re.fullmatch(r"(forage|puits|pf|f)0*(\d*)", n)
    return ("F", int(m[2]) if m[2] else 1) if m else ("", None)

def lire_gpx(t):
    if "<!DOCTYPE" in t.upper() or "<!ENTITY" in t.upper(): raise ValueError("Fichier GPX refusé : il contient une déclaration inhabituelle.")
    try: r = ET.fromstring(t.lstrip("\ufeff").encode("utf-8") if "encoding=" not in t[:200].lower() else re.sub(r"<\?xml.*?\?>", "", t, count=1).lstrip("\ufeff").strip().encode("utf-8"))
    except ET.ParseError as e: raise ValueError(f"Fichier GPX illisible ({e}).") from None
    out = []; loc = lambda e: e.tag.split("}")[-1]
    for e in r.iter():
        if loc(e) in ("wpt","rtept","trkpt"):
            f = {loc(c): (c.text or "").strip() for c in e}; la, lo = nb(e.get("lat", "")), nb(e.get("lon", ""))
            if la is not None and lo is not None: out.append(dict(nom=f.get("name","") if loc(e) != "trkpt" else "", lat=la, lon=lo, z=nb(f.get("ele",""))))
    return out, 0

def lire_csv(t):
    L = [l for l in t.lstrip("\ufeff").splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if not L: raise ValueError("Fichier vide.")
    d = max((";", "\t", ","), key=lambda s: (min(l.count(s) for l in L[:20]) > 0, L[0].count(s))); R = [[c.strip() for c in r] for r in csv.reader(L, delimiter=d)]
    h = [net(c) for c in R[0]]; col = {k: next((i for i, c in enumerate(h) if c in a), None) for k, a in ALIAS.items()}; geo = col["lat"] is not None and col["lon"] is not None; utm = col["x"] is not None and col["y"] is not None
    if geo or utm: R = R[1:]
    else:                                                                    # sans titres : [nom,] a, b, altitude
        q = next((r for r in R if sum(nb(c) is not None for c in r) >= 3), None)
        if q is None: raise ValueError("Colonnes non reconnues. Mettez des titres : nom ; latitude ; longitude ; altitude, ou nom ; X ; Y ; altitude.")
        k = 0 if len(q) == 3 else 1; col = dict(nom=0 if k else None, z=k+2); a, b = nb(q[k]), nb(q[k+1]); geo = a is not None and b is not None and abs(a) <= 90 and abs(b) <= 180
        col.update({"lat":k,"lon":k+1} if geo else {"x":k,"y":k+1} if a is not None and a < 9e5 else {"x":k+1,"y":k})
    g = lambda r, k: r[col[k]] if col.get(k) is not None and col[k] < len(r) else ""; out, ko = [], 0
    for r in R:
        a, b = (nb(g(r,"lat")), nb(g(r,"lon"))) if geo else (nb(g(r,"x")), nb(g(r,"y")))
        if a is None or b is None or (geo and not (0 <= a <= 84 and abs(b) <= 180)) or (not geo and not (1e5 < a < 9e5 and 0 < b < 1e7)): ko += 1; continue
        out.append(dict(nom=g(r,"nom"), z=nb(g(r,"z")), **({"lat":a,"lon":b} if geo else {"x":a,"y":b})))
    return out, ko

def analyser(j):
    """Rend les corrections possibles (points déjà placés) et les points du fichier reconnus par leur nom."""
    t, nom, app = str(j["texte"]), str(j.get("nom","fichier"))[:60], j.get("appareil")
    if app not in APPAREILS: raise ValueError("Indiquez l'appareil utilisé.")
    P, ko = lire_gpx(t) if "<gpx" in t[:3000].lower() else lire_csv(t); av = []
    if not P: raise ValueError("Aucun point lisible dans ce fichier.")
    if len(P) > 50000: raise ValueError("Plus de 50 000 points : réduisez le fichier.")
    geo = "lat" in P[0]; z = int(j.get("zone") or 30)
    if geo and not j.get("actuels"): z = altitudes.zone(P[0]["lon"])
    if not geo: av.append(f"Coordonnées lues en UTM, zone {z} Nord, WGS84. Vérifiez que votre levé utilise ce système.")
    for p in P:
        if geo: p["x"], p["y"] = altitudes.vers_utm(p["lat"], p["lon"], z)
        else: p["lat"], p["lon"] = altitudes.depuis_utm(p["x"], p["y"], z)
        p["t"], p["num"] = genre(p["nom"])
    if ko: av.append(f"{ko} ligne{'s' if ko > 1 else ''} illisible{'s' if ko > 1 else ''} ou hors zone, ignorée{'s' if ko > 1 else ''}.")
    sans = sum(p["z"] is None for p in P)
    if sans: av.append(f"{sans} point{'s' if sans > 1 else ''} sans altitude.")
    alt = [p for p in P if p["z"] is not None]; cor, loin = [], []
    for a in j.get("actuels") or []:
        n = 0 if a["t"] == "CE" else a["i"]+1; d = lambda p: math.dist((p["x"], p["y"]), (a["x"], a["y"])); m = next((p for p in alt if p["t"] == a["t"] and p["num"] == n and d(p) <= 100), None); par = "nom"
        if m is None and alt: q = min(alt, key=d); m, par = (q, "position") if d(q) <= 15 else (None, "")
        lib = "Château d'eau" if a["t"] == "CE" else f"{'Borne' if a['t'] == 'BF' else 'Forage'} {n}"
        if m is None: loin.append(lib); continue
        old = a.get("z"); cor.append(dict(t=a["t"], i=a["i"], libelle=lib, nom=m["nom"], par=par, distance=round(d(m),1), ancien=old, z=round(m["z"],2), dz=None if old is None else round(m["z"]-old,2), x=round(m["x"],2), y=round(m["y"],2), lat=m["lat"], lon=m["lon"], approx=approx(a.get("origine",""))))
    rec = [p for p in P if p["t"]][:300]; ref = [c["dz"] for c in cor if c["dz"] is not None and c["approx"]]
    if not ref and rec:                                                       # rien de placé : comparer quelques points au satellite
        e = [p for p in rec if p["z"] is not None][:20]
        try: ref = [p["z"]-s for p, (s, _) in zip(e, altitudes.altitudes([(p["lat"], p["lon"]) for p in e])) if s is not None]
        except (OSError, ValueError, KeyError): av.append("Comparaison avec le satellite impossible : pas de connexion.")
    dec = round(statistics.median(ref), 1) if ref else None
    if dec is not None and abs(dec) > 10: av.insert(0, f"Décalage de {('%+.1f' % dec).replace('.', ',')} m avec le satellite, sur {len(ref)} points. Vos altitudes sont sans doute rapportées à l'ellipsoïde, ou à un autre zéro. N'utilisez que ce levé pour TOUS les points, forage et château d'eau compris, sinon la hauteur de pompage sera fausse.")
    if app == "poche": av.append("Un GPS de poche donne des altitudes à plusieurs mètres près, comme le satellite : l'alerte sur les altitudes reste active.")
    if cor and loin: av.append("Points non corrigés, aucun point du levé à moins de 15 m : " + ", ".join(loin) + ".")
    return dict(etat="fini", zone=z, total=len(P), source=f"{APPAREILS[app]} ({nom})", avertissements=av, decalage=dec, corrections=cor, points=[dict(nom=p["nom"], t=p["t"], num=p["num"], x=round(p["x"],2), y=round(p["y"],2), z=p["z"], lat=p["lat"], lon=p["lon"]) for p in rec])
