"""Version navigateur (Pyodide) : remplace le serveur local app.py. EPANET, réseau et altitudes passent par JavaScript."""
import io, json, math, os, shutil, sys, traceback, urllib.error, urllib.request
import js
CODE = "/app"; PROJETS = "/projets"
MODULES = ("agent","altitudes","bornes","conformite","dimensionner","dossier_kpuere","energie","fenetre","lancer","nouveau","outils","plans","rapport","releve","structure")
sys.path.insert(0, CODE); os.makedirs(PROJETS, exist_ok=True)

def ouvrir(req, data=None, timeout=30):
    """urlopen du navigateur : requête synchrone, permise dans un fil de travail."""
    u = req if isinstance(req, str) else req.full_url; d = data if isinstance(req, str) else req.data
    x = js.XMLHttpRequest.new(); x.open("POST" if d else "GET", u, False); x.responseType = "arraybuffer"
    if d: x.setRequestHeader("Content-Type", "application/x-www-form-urlencoded")
    try: x.send(d.decode() if d else None)
    except Exception: raise OSError("connexion refusée ou absente") from None
    if x.status != 200: raise urllib.error.HTTPError(u, x.status, "réponse "+str(x.status), {}, None)
    return io.BytesIO(x.response.to_bytes())
urllib.request.urlopen = ouvrir

def polices():
    """Le navigateur n'a pas de polices : les plans utilisent celles de Matplotlib (DejaVu)."""
    import matplotlib; from ezdxf.fonts import fonts
    fonts.font_manager.build([os.path.join(matplotlib.get_data_path(), "fonts", "ttf")], support_dirs=False)
polices()
_dalles = {}
def dalle(z, x, y):
    if (z, x, y) not in _dalles:
        import numpy as np; from PIL import Image
        a = np.asarray(Image.open(ouvrir(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png")).convert("RGB"), dtype=float)
        _dalles[z, x, y] = a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
    return _dalles[z, x, y]
def altitude(lat, lon, z=13):
    """Interpolation entre les quatre pixels voisins, valeurs prises au centre des pixels."""
    n = 256*2**z; r = math.radians(lat); X = (lon+180)/360*n-.5; Y = (1-math.asinh(math.tan(r))/math.pi)/2*n-.5; i, j = math.floor(X), math.floor(Y); a, b = X-i, Y-j
    g = lambda u, v: float(dalle(z, u//256, v//256)[v%256, u%256])
    return g(i,j)*(1-a)*(1-b)+g(i+1,j)*a*(1-b)+g(i,j+1)*(1-a)*b+g(i+1,j+1)*a*b
def altitudes_web(pts): return [(altitude(*p), "MNT Terrain Tiles, base SRTM") for p in pts]

def epanet_web():
    import dossier_kpuere as D
    L = ["[TITLE]", "AEPS", "[JUNCTIONS]"]+[f" {n} {z} {q}" for n, (z, q) in D.NOEUDS.items()]+["[RESERVOIRS]", f" {D.RESERVOIR[0]} {D.RESERVOIR[1]}", "[PIPES]"]+[f" {t} {a} {b} {l} {d} 150 0 Open" for t, a, b, l, d in D.TUYAUX]+["[TIMES]", " Duration 0", "[OPTIONS]", " Units LPS", " Headloss H-W", " Accuracy 0.000001", " Trials 200", "[END]"]
    r = json.loads(js.epanet("\n".join(L), json.dumps([list(D.NOEUDS), [t[0] for t in D.TUYAUX]])))
    if "erreur" in r: raise RuntimeError("EPANET : "+r["erreur"])
    return r["pression"], r["vitesse"]

def neuf():
    """Chaque calcul repart de modules neufs, comme un nouveau programme."""
    for m in MODULES: sys.modules.pop(m, None)
    os.chdir("/"); import altitudes, outils; altitudes.altitudes = altitudes_web; outils.epanet = epanet_web; altitudes.MNT = "/aucun"

def demande(adresse, corps):
    try:
        if not adresse.startswith("/api/carte/") or "altitudes" not in sys.modules: neuf()
        import altitudes, bornes, nouveau, releve; j = json.loads(corps) if corps else {}
        if adresse == "/api/exemple": return json.dumps(nouveau.exporter(), ensure_ascii=False)
        carte = {"/api/carte/releve":releve.analyser, "/api/carte/bornes":bornes.proposer, "/api/carte/placer":altitudes.placer, "/api/carte/inverse":altitudes.inverse, "/api/carte/lieu":altitudes.lieu}
        if adresse in carte:
            try: r = carte[adresse](j)
            except (KeyError, TypeError, ValueError, IndexError) as e: r = dict(etat="erreur", message=str(e) if type(e) in (ValueError, nouveau.Invalide) else "Données illisibles.")
            except OSError as e: r = dict(etat="erreur", message=f"Service en ligne injoignable : {e}.")
        elif adresse == "/api/dimensionner":
            import dimensionner
            try: r = dimensionner.calculer(j)
            except nouveau.Invalide as e: r = dict(etat="erreur", message=str(e))
        elif adresse == "/api/calculer":
            s = j.pop("_slug"); d = os.path.join(PROJETS, s); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); ch = os.path.join(d, "projet.json"); json.dump(j, open(ch, "w", encoding="utf-8"), ensure_ascii=False)
            import lancer; r = {**lancer.main(ch, os.path.join(d, "resultats")), "projet": s}
        else: r = dict(etat="erreur", message="Adresse inconnue.")
    except Exception as e: traceback.print_exc(); r = dict(etat="erreur", message=f"Erreur interne : {type(e).__name__} : {e}")
    finally: os.chdir("/")
    return json.dumps(r, ensure_ascii=False)
