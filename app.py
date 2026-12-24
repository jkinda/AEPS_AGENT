"""Formulaire « nouveau village » dans le navigateur, sur cet ordinateur seulement.   python app.py"""
import json, os, re, subprocess, sys, tempfile, threading, unicodedata, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse
ICI = os.path.dirname(os.path.abspath(__file__)); PROJETS = os.path.join(ICI, "projets"); PORT = int(os.getenv("AEPS_PORT", "8765"))
TYPES = {".pdf":"application/pdf", ".docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".md":"text/plain; charset=utf-8", ".dxf":"application/dxf", ".json":"application/json; charset=utf-8", ".js":"text/javascript; charset=utf-8", ".css":"text/css; charset=utf-8"}
verrou = threading.Lock()

def slug(nom):
    s = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", str(nom)).encode("ascii", "ignore").decode().lower()).strip("-")[:50]
    return s or "projet"

def appel(ch, *options):
    with verrou:                                                              # un calcul à la fois
        try: r = subprocess.run([sys.executable, os.path.join(ICI, "lancer.py"), ch, *options], capture_output=True, timeout=900, env={**os.environ, "PYTHONIOENCODING":"utf-8"})
        except subprocess.TimeoutExpired: return dict(etat="erreur", message="Le calcul a dépassé 15 minutes.")
    try: return json.loads(r.stdout.decode("utf-8").strip().splitlines()[-1])
    except (IndexError, ValueError): return dict(etat="erreur", message="Le calcul s'est arrêté. " + r.stderr.decode("utf-8", "replace").strip()[-400:])

def dimensionner(j):
    d, ch = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(d, "w", encoding="utf-8") as f: json.dump(j, f, ensure_ascii=False)
        return appel(ch, "--dimensionner")
    finally: os.remove(ch)

def calculer(j, claude=False):
    dos = os.path.join(PROJETS, slug(j.get("nom", ""))); os.makedirs(dos, exist_ok=True); ch = os.path.join(dos, "projet.json")
    with open(ch, "w", encoding="utf-8") as f: json.dump(j, f, ensure_ascii=False, indent=1)
    fr = os.path.join(dos, "resultat.json")
    if os.path.exists(fr): os.remove(fr)
    res = {**appel(ch, os.path.join(dos, "resultats"), *(["--claude"] if claude else [])), "projet": os.path.basename(dos)}
    if res.get("etat") == "fini":
        with open(fr, "w", encoding="utf-8") as f: json.dump(res, f, ensure_ascii=False)
    return res

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def rep(self, code, corps, typ="application/json; charset=utf-8", plus=()):
        b = corps if isinstance(corps, bytes) else json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", typ); self.send_header("Content-Length", str(len(b))); self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Cache-Control", "no-store")
        for k, v in plus: self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def local(self):
        """Refuse les pages d'autres sites et les noms d'hôte détournés."""
        ok = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}; o = self.headers.get("Origin")
        if self.headers.get("Host") in ok and (o is None or urlparse(o).netloc in ok): return True
        self.rep(403, dict(etat="erreur", message="Accès refusé.")); return False
    def do_GET(self):
        if not self.local(): return
        u = unquote(urlparse(self.path).path)
        if u == "/": return self.rep(200, open(os.path.join(ICI, "formulaire.html"), "rb").read(), "text/html; charset=utf-8")
        if u in ("/carte/leaflet.js", "/carte/leaflet.css"): return self.rep(200, open(os.path.join(ICI, "carte", os.path.basename(u)), "rb").read(), TYPES[os.path.splitext(u)[1]])
        if u == "/api/exemple": return self.rep(200, EXEMPLE)
        if u == "/api/projets": return self.rep(200, sorted(d for d in (os.listdir(PROJETS) if os.path.isdir(PROJETS) else []) if os.path.exists(os.path.join(PROJETS, d, "projet.json"))))
        if u.startswith("/projets/"):
            base = os.path.realpath(PROJETS); f = os.path.realpath(os.path.join(base, *u.split("/")[2:]))
            if os.path.commonpath([base, f]) == base and os.path.isfile(f) and os.path.splitext(f)[1] in TYPES:
                e = os.path.splitext(f)[1]; return self.rep(200, open(f, "rb").read(), TYPES[e], [("Content-Disposition", f'{"inline" if e in (".pdf",".md",".json") else "attachment"}; filename="{os.path.basename(f)}"')])
        self.rep(404, dict(etat="erreur", message="Page introuvable."))
    def do_POST(self):
        if not self.local(): return
        if self.path not in ("/api/calculer", "/api/dimensionner", *CARTE) or not self.headers.get("Content-Type", "").startswith("application/json"): return self.rep(404, dict(etat="erreur", message="Adresse inconnue."))
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n < 5_000_000: return self.rep(413, dict(etat="erreur", message="Projet trop volumineux."))
        try: j = json.loads(self.rfile.read(n)); assert isinstance(j, dict)
        except (ValueError, AssertionError): return self.rep(400, dict(etat="erreur", message="Projet illisible."))
        if self.path in CARTE:
            try: return self.rep(200, CARTE[self.path](j))
            except (KeyError, TypeError, ValueError, IndexError) as e: return self.rep(200, dict(etat="erreur", message=str(e) if type(e) in (ValueError, nouveau.Invalide) else "Données illisibles."))
            except OSError as e: return self.rep(200, dict(etat="erreur", message=f"Service en ligne injoignable : {e}."))
        if self.path == "/api/dimensionner": return self.rep(200, dimensionner(j))
        self.rep(200, calculer(j, bool(j.pop("_claude", False))))

import altitudes, bornes, nouveau, releve; CARTE = {"/api/carte/releve": releve.analyser, "/api/carte/bornes": bornes.proposer, "/api/carte/placer": altitudes.placer, "/api/carte/inverse": altitudes.inverse, "/api/carte/lieu": altitudes.lieu}; EXEMPLE = nouveau.exporter()
if __name__ == "__main__":
    try: s = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    except OSError: raise SystemExit(f"Le port {PORT} est occupé. L'application est peut-être déjà ouverte : http://127.0.0.1:{PORT}")
    print(f"Formulaire ouvert sur http://127.0.0.1:{PORT}\nLaissez cette fenêtre ouverte. Ctrl+C pour arrêter.")
    if "--sans-navigateur" not in sys.argv: threading.Timer(.6, webbrowser.open, (f"http://127.0.0.1:{PORT}",)).start()
    try: s.serve_forever()
    except KeyboardInterrupt: print("\nArrêté.")
