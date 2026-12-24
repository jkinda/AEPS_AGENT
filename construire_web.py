"""Prépare la version en ligne (espace « Static » de Hugging Face) dans le dossier espace_web.   python construire_web.py"""
import json, os, re, shutil
ICI = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(ICI, "web"); S = os.path.join(ICI, "espace_web")
def construire(sortie=S):
    import nouveau; shutil.rmtree(sortie, ignore_errors=True); os.makedirs(sortie)
    for f in os.listdir(W): shutil.copy(os.path.join(W, f), sortie)
    liste = re.search(r"FICHIERS = \[(.*?)\]", open(os.path.join(W, "moteur.js"), encoding="utf-8").read())[1]
    for m in re.findall(r'"(\w+)"', liste):
        if m != "moteur_web": shutil.copy(os.path.join(ICI, m+".py"), sortie)
    h = open(os.path.join(ICI, "formulaire.html"), encoding="utf-8").read(); assert h.count("<script>\n") == 1
    open(os.path.join(sortie, "index.html"), "w", encoding="utf-8").write(h.replace("<script>\n", '<script src="pont.js"></script>\n<script>\n'))
    json.dump(nouveau.exporter(), open(os.path.join(sortie, "exemple.json"), "w", encoding="utf-8"), ensure_ascii=False); return sortie
if __name__ == "__main__": print("Version en ligne prête dans", construire())
