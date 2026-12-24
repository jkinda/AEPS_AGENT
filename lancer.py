"""Calcule un projet JSON. Sortie : une ligne JSON (décision à prendre, erreur, ou résultat).   python lancer.py projet.json dossier_sortie [--claude]"""
import json, os, sys
def main(chemin, sortie, claude=False):
    import nouveau, dimensionner, dossier_kpuere as D
    et = None
    try:
        with open(chemin, encoding="utf-8") as f: fo = json.load(f).get("fondamentales") or {}
        if str((fo.get("valeurs") or {}).get("population") or "").strip(): et = dimensionner.etapes(fo)
    except (nouveau.Invalide, KeyError, TypeError, ValueError, IndexError): pass         # l'annexe est facultative
    try: j = nouveau.charger(chemin); D.ETAPES = et
    except nouveau.Invalide as e: return dict(etat="erreur", message=str(e))
    except (KeyError, TypeError, ValueError, IndexError) as e: return dict(etat="erreur", message=f"Fichier de projet incomplet ({type(e).__name__} : {e}).")
    import agent, fenetre; from outils import Projet
    dec, attente = j.get("decisions") or {}, []
    def demander(cle, choix, pourquoi):
        if cle in dec:
            try: return fenetre.valider(cle, dec[cle]["valeur"], dec[cle]["preuve"], choix)
            except (ValueError, KeyError) as e: err = str(e)
        else: err = ""
        attente.append(dict(cle=cle, titre=D.LIBELLES.get(cle, cle), unite=D.UNITES.get(cle, ""), impact=D.IMPACT.get(cle, ""), choix=[list(c) for c in choix], detail=pourquoi if cle in D.CHOIX else "", erreur=err)); return None
    os.makedirs(sortie, exist_ok=True); os.chdir(sortie); p = Projet(demander); erreurs = []
    def trace(t):
        if " ERR " in t.split("\n")[0]: erreurs.append(t.split("\n")[1].strip().split(": ", 1)[-1])
        if len(erreurs) >= (6 if claude else 2): raise RuntimeError(erreurs[-1])
    try: fin = agent.boucle(p, agent.Claude() if claude else agent.Demo(p), trace=trace)
    except RuntimeError as e: return dict(etat="erreur", message=str(e))
    if attente: return dict(etat="decision", **attente[0])
    if fin[0] != "terminer": return dict(etat="erreur", message=str(fin[1]))
    r = p.r; h, c = r["dimensionner_hybride"], r["verifier_conformite"]; import conformite
    return dict(etat="fini", alertes=p.alertes(), anomalies=p.audit, conformite=dict(c, textes=conformite.TEXTES),
        chiffres=dict(desservie=r["calculer_besoins"]["desservie"], pointe=r["calculer_besoins"]["pointe_m3j"], couverture=r["verifier_ressource"]["couverture_pct"], heures=r["verifier_ressource"]["heures_necessaires"], hmt=r["dimensionner_pompe"]["HMT_m"], pmin=r["simuler_reseau"]["P_min_m"], kwc=h["champ_kWc"], kwh=h["stockage_kWh"], kva=h["groupe_kVA"], ttc=r["estimer_cout"]["TTC"], ht=r["estimer_cout"]["HT"], par_personne=r["estimer_cout"]["par_personne"], energie_ht=h["investissement"], global_energie=h["global_actualise"], gasoil=h["gasoil_L_an"], solaire_an=h["couverture_annuelle_pct"], exploitation=h["exploitation_an"], bornes=sum(1 for _, q in D.NOEUDS.values() if q), taux=r["verifier_chateau"]["taux_max"], semelle=r["dimensionner_fondations"]["B_retenu_m"]),
        fichiers=[x for x in ("rapport_avant_projet.docx","rapport_avant_projet.pdf","note_de_calcul.md") + tuple("plans/"+f for f in r["produire_plans"]["fichiers"]) if os.path.exists(x)])
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; vrai = sys.stdout; sys.stdout = sys.stderr
    try:
        if "--dimensionner" in sys.argv:
            import dimensionner, nouveau
            try: res = dimensionner.calculer(json.load(open(a[0], encoding="utf-8")))
            except nouveau.Invalide as e: res = dict(etat="erreur", message=str(e))
        else: res = main(os.path.abspath(a[0]), os.path.abspath(a[1]), "--claude" in sys.argv)
    except Exception as e: import traceback; traceback.print_exc(); res = dict(etat="erreur", message=f"Erreur interne : {type(e).__name__} : {e}")
    vrai.reconfigure(encoding="utf-8"); print(json.dumps(res, ensure_ascii=False), file=vrai)
