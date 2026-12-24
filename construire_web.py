"""Prépare la version en ligne (espace « Static » de Hugging Face) dans le dossier espace_web.   python construire_web.py"""
import datetime, json, os, re, shutil, sys
ICI = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(ICI, "web"); S = os.path.join(ICI, "espace_web")
def construire(sortie=S, public=False):
    """public : le code de calcul et l'exemple vont dans moteur.json, à publier depuis l'application ; la page n'en contient rien."""
    import nouveau; shutil.rmtree(sortie, ignore_errors=True); os.makedirs(sortie)
    for f in os.listdir(W): shutil.copy(os.path.join(W, f), sortie)
    liste = re.search(r"FICHIERS = \[(.*?)\]", open(os.path.join(W, "moteur.js"), encoding="utf-8").read())[1]
    for m in re.findall(r'"(\w+)"', liste):
        if m != "moteur_web": shutil.copy(os.path.join(ICI, m+".py"), sortie)
    h = open(os.path.join(ICI, "formulaire.html"), encoding="utf-8").read(); assert h.count("<script>\n") == 1
    page, code = h.split("<script>\n"); code, fin = code.split("</script>"); ecr = lambda n, t: open(os.path.join(sortie, n), "w", encoding="utf-8").write(t)
    ecr("application.js", code); ecr("index.html", page+"".join(f'<script src="{n}"></script>\n' for n in ("acces.js", "pont.js", "comptes.js", "application.js"))+fin)
    json.dump(nouveau.exporter(), open(os.path.join(sortie, "exemple.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if not public: ecr("comptes.js", "// Espace privé : pas de comptes, l'application démarre tout de suite.\nWEB.demarrer(null);\n")
    if public:
        P = {}
        for f in sorted(os.listdir(sortie)):
            if f.endswith(".py") or f == "exemple.json": P[f] = open(os.path.join(sortie, f), encoding="utf-8").read(); os.remove(os.path.join(sortie, f))
        P["version"] = datetime.date.today().isoformat(); json.dump(P, open(os.path.join(ICI, "moteur.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return sortie
if __name__ == "__main__":
    p = "--public" in sys.argv; print("Version en ligne prête dans", construire(S+("_public" if p else ""), p), "; moteur.json à publier depuis l'application" if p else "")
