"""Known answers first, then behaviour. Run: python test_agent.py"""
import os, tempfile
from types import SimpleNamespace as NS
import agent, outils, dossier_kpuere as D
import math, structure, fenetre, energie
from outils import Projet

_cache = {}
def pret(s, **k):
    c = (s, str(k))
    if c not in _cache: _cache[c] = _pret(s, **k)
    return _cache[c]
def _pret(s, **k): p = Projet(agent.ingenieur_scenario(s, **k)); fin = agent.boucle(p, agent.Demo(p), trace=lambda *_: None); return p, fin
def test_besoins_du_memoire():
    r = Projet().calculer_besoins(); assert (r["population"], r["desservie"]) == (3646, 2917) and abs(r["pointe_m3j"]-65.5) < .1
def test_epanet_retrouve_le_memoire():
    r = Projet().simuler_reseau(); assert r["noeud_critique"] == "BF1" and r["ecart_max_au_memoire_m"] < .1, r
def test_hmt_scenario_A_proche_du_memoire(): assert abs(pret("A")[0].r["dimensionner_pompe"]["HMT_m"]-139) < 2
def test_cout_initial_retrouve(): assert D.COUT_FIXE + 5000*7000 + 15*D.MODULE["prix"] == 139_739_500
def test_audit_trouve_le_noeud_0(): assert any(x.startswith("NŒUD N0") for x in Projet().controler_dossier())
def test_audit_sans_fausse_alerte(): assert sum(x.startswith("NŒUD") for x in Projet().controler_dossier()) == 1
def test_refuse_donnee_contradictoire():
    ok, m = agent.appeler(Projet(), "dimensionner_refoulement", {}); assert not ok and "demander_ingenieur" in m
def test_suspend_si_pas_de_reponse():
    p = Projet(lambda *_: None); assert agent.boucle(p, agent.Demo(p), trace=lambda *_: None)[0] == "suspendre" and not p.decisions
def test_refuse_de_finir_trop_tot(): assert not agent.appeler(Projet(), "terminer", {"resume": "done"})[0]
def test_outil_inconnu(): assert "Unknown tool" in agent.appeler(Projet(), "delete_all", {})[1]
def test_limite_de_tours():
    b = lambda m: NS(content=[NS(type="tool_use", id="x", name="lire_dossier", input={})]); assert agent.boucle(Projet(), b, 5, lambda *_: None)[0] == "limite"
def test_scenarios_complets(): assert all(pret(s)[1][0] == "terminer" for s in "AB")

# --- structure, foundations, generator, drawings ---
def test_section_tube(): assert abs(structure.section(4)["A"]-39.71) < .02
def test_masse_cuve_du_memoire():
    c = D.CHATEAU; assert abs((2*math.pi*1.5*math.hypot(1.5,.6)+2*math.pi*1.5*c["H"])*.005*7850-1644.51) < 2
def test_virole_api_du_memoire(): assert abs(structure.chateau(4,"oui",50.69)["virole_requise_mm"]-1.34) < .01
def test_flambement_euler():   # hand formula: pi2 E I / L2, column held at both ends
    s = structure.section(4); r = structure.chateau(4,"oui",50.69); ncr = math.pi**2*210000*s["I"]*1e4/11000**2/1000
    assert abs(r["elancement_reduit"]-math.sqrt(s["A"]*23.5/ncr)) < .01
def test_semelle_retrouve_robot():   # Robot, PDF p. 98: N = 243.78 kN and M = 76.10 kNm with 1.35 x self-weight, 0.09 MPa
    x = structure.semelle(2.0, {"N":243.78-109.68,"M":76.10-6.62,"H":6.62}, 200); assert x["ok"] and abs(x["sigma"]-89) < 2, x
def test_semelle_soulevement(): assert structure.semelle(2.0, {"N":-300,"M":0,"H":5}, 200)["motif"] == "uplift"
def test_structure_plus_epaisse_travaille_moins(): assert structure.chateau(8,"oui",70)["taux_max"] < structure.chateau(4,"oui",70)["taux_max"]
def test_audit_section_fausse(): assert any("surestimation de 4 fois" in x for x in structure.auditer_note())
def test_alerte_non_conforme_dans_la_note():
    p, _ = pret("A", contreventement="non"); assert not p.r["verifier_chateau"]["conforme"] and any("NON CONFORME" in x for x in p.alertes())
    assert "STRUCTURE NON CONFORME" in open(p.r["note"]["fichier"], encoding="utf-8").read()
def test_moteur_du_memoire(): assert pret("A")[0].r["dimensionner_groupe"]["moteur_kW"] == 4.0
def test_plans_lisibles():
    import ezdxf; r = pret("B")[0].r["produire_plans"]
    for n in r["fichiers"][:-1]: assert not ezdxf.readfile(os.path.join(r["dossier"], n)).audit().errors

# --- engineer's decisions ---
def refuse(*a):
    try: fenetre.valider(*a); return ""
    except ValueError as e: return str(e)
Q = D.ENTREES["debit_forage_m3h"]
def test_valeur_tapee_comme_5(): assert fenetre.valider("debit_forage_m3h","5","pumping test",Q)[0] == 5.0
def test_virgule_et_autre_valeur():
    v, j = fenetre.valider("debit_forage_m3h","4,8","pumping test",Q); assert v == 4.8 and "saisie par" in j
def test_refuse_sans_preuve(): assert "preuve" in refuse("debit_forage_m3h","5","",Q)
def test_refuse_erreur_unite(): assert "plage" in refuse("debit_forage_m3h","5000","pumping test",Q)
def test_refuse_texte(): assert "nombre" in refuse("debit_forage_m3h","five","pumping test",Q)
def test_contreventement_oui_non():
    c = D.ENTREES["contreventement"]; assert fenetre.valider("contreventement","non","site visit",c)[0] == "non" and refuse("contreventement","maybe","site visit",c)
def test_plage_pour_chaque_conflit(): assert all(k in D.LIBELLES and k in D.IMPACT and (k in D.PLAGES or k == "contreventement") for k,v in D.ENTREES.items() if len(v) > 1)

# --- rapport ---
def test_avis_nombre_invente_refuse():
    p = pret("A")[0]; ok, m = agent.appeler(p, "rediger_rapport", {"avis":"La HMT vaut 142,7 m et le forage couvre 65 % du besoin."}); assert not ok and "142,7" in m and "65" not in m
def test_avis_nombre_exact_accepte():
    import rapport; assert rapport.nombres_inconnus(pret("A")[0], "HMT de 137,9 m, coût de 165 883 810 FCFA, taux 0,55, soit 138 m arrondis.") == []
def test_rapport_word_et_pdf():
    from docx import Document; from pypdf import PdfReader
    p = _pret("A", contreventement="non")[0]; w, f = p.r["rapport"]["fichiers"]; d = Document(w)
    word = " ".join([q.text for q in d.paragraphs]+[c.text for t in d.tables for r in t.rows for c in r.cells]); pdf = " ".join(x.extract_text() for x in PdfReader(f).pages)
    for texte in (word, pdf): assert all(x in " ".join(texte.replace("\u00a0"," ").split()) for x in ("STRUCTURE NON CONFORME","165 883 810","2,83","Ne pas construire en l'état"))
def test_rapport_refuse_si_incomplet(): assert not agent.appeler(Projet(), "rediger_rapport", {"avis":"Tout va bien."})[0]

# --- énergie hybride ---
H_ = D.HYBRIDE
def test_soleil_integrale(): assert abs(sum(energie.soleil((i+.5)/60, 5.6)/60 for i in range(1440))-5.6) < .001
def test_bilan_energie_ferme():   # production = pompe + pertes + surplus, à la variation de stock près
    for n, b in ((45,4),(30,6),(60,3)):
        r = energie.simuler(4.19, n*.32, b*5.12, 13.1, [5.6]); util = (r["charge"]-r["groupe"])/H_["rend_onduleur"]
        assert abs(r["pv"]-r["perdu"]-util-r["ecart_stock"]-r["decharge"]*(1/H_["rend_batterie"]-1)) < .05, (n, b, r)
def test_production_a_la_main(): assert abs(energie.simuler(4.19, 14.4, 20.48, 13.1, [5.6])["pv"]-14.4*5.6*.72) < .1
def test_sans_soleil_tout_au_groupe(): r = energie.simuler(4., 10, 10.24, 10, [0.]); assert abs(r["groupe"]-40) < 1e-6 and abs(r["heures_groupe"]-10) < 1e-6
def test_champ_enorme_sans_groupe(): assert energie.simuler(4., 60, 60, 13, [5.6])["groupe"] == 0
def test_plus_de_batteries_ne_reduit_pas_la_couverture():
    p = [energie.simuler(4.19, 14.4, b*5.12, 13.1, [5.6])["part_solaire"] for b in (2,4,8)]; assert p[0] <= p[1]+.01 and p[1] <= p[2]+.01, p
def test_pas_de_faux_100_pourcent(): r = energie.simuler(4.19, 13.44, 40.96, 13.1, [5.6]); assert r["part_solaire"] < .97   # 54,2 kWh produits pour 57,8 demandés
def test_angstrom(): assert 4.5 < energie.angstrom(D.INSOLATION_AOUT_H, D.LATITUDE) < 5.3
def test_couverture_respectee(): assert all(pret(s)[0].r["dimensionner_hybride"]["couverture_pointe_pct"] >= 90 for s in "AB")
def test_choix_demande_apres_comparaison():
    p = Projet(lambda c, x, q: vu.append((c, q)) or (x[0][0], "essai")); vu = []; assert "couverture_solaire_pct" not in p.conflits() and not agent.appeler(p, "demander_ingenieur", {"cle":"couverture_solaire_pct","pourquoi":"x"})[0]
    agent.boucle(p, agent.Demo(p), trace=lambda *_: None); assert vu[-1][0] == "couverture_solaire_pct" and "gasoil" in vu[-1][1]
def test_audit_rendement_faux(): assert any("0,337" in x for x in Projet().controler_dossier())

# --- conformité et nouveau village ---
import json, subprocess, sys, copy, conformite
ICI = os.path.dirname(os.path.abspath(__file__))
def village(**k):
    """Village FICTIF, pour les tests seulement."""
    s = lambda v: [[v, "test"]]
    j = dict(nom="Village-Test", lieu="Village fictif", rapport={}, entrees={"population_ref":s(1500),"annee_ref":s(2019),"horizon":s(2035),"taux":s(.025),"taux_desserte":s(1),"conso_l_hab_j":s(25),"coef_pertes":s(1.1),"coef_pj":s(1.2),"coef_ph":s(2.5),"heures_pompage":s(8),"heures_solaire":s(6),"debit_forage_m3h":s(12),"niveau_dynamique_m":s(35),"cote_forage_m":s(300),"longueur_refoul_m":s(900),"cote_trop_plein_m":s(324),"coef_singulieres":s(1.2),"hazen_williams":s(150),"volume_reservoir_m3":s(30),"irradiation":s(4.9),"rendement_chaine":s(.337),"rendement_pompe":s(.55),"pression_min_m":s(10),"poteau_ep_mm":s(8),"contreventement":s("oui"),"vent_q_daN_m2":s(70),"sol_ELU_MPa":s(.2),"groupe_surcharge":s(2),"groupe_declassement":s(.95),"gasoil_l_kWh":s(.35)},
        reseau=dict(cote_eau_min=321, noeuds=[["CE",0,0,"",""],["N1",200,0,303,""]]+[[f"BF{i}", 200+150*(i%4), 130*(i//4)-90, 302-i*.3, ".3"] for i in range(8)], tuyaux=[["CE","N1","",110]]+[["N1",f"BF{i}","",75] for i in range(8)]),
        chateau=dict(D=3.4, sous_cuve=12, d_poteau=320, e_tole=5, H=""), pompe={}, energie=dict(module_Wc=550, module_V=42, module_prix=250000, prix_batterie=1e6, prix_onduleur_kW=2e5, prix_gasoil=750, source_prix="test"), postes=[["Forfait",50e6]],
        conformite=dict(milieu="rural", taille_menage=5.6, geologie="socle", distance_max_m=450, perimetre_cloture="oui", analyses={"arsenic_mg_l":".02"}), decisions={"couverture_solaire_pct":{"valeur":90,"preuve":"choix de test"}})
    j.update(k); return j
def lance(j):
    d = tempfile.mkdtemp(); f = os.path.join(d, "p.json"); json.dump(j, open(f, "w", encoding="utf-8")); r = subprocess.run([sys.executable, os.path.join(ICI, "lancer.py"), f, os.path.join(d, "o")], capture_output=True); return {**json.loads(r.stdout), "d": os.path.join(d, "o")}
def test_dotation_du_memoire_non_conforme():
    r = {x["id"]: x for x in pret("A")[0].r["verifier_conformite"]["regles"]}; assert r["C1"]["statut"] == "NON CONFORME" and "96,3" in r["C1"]["suite"] and r["C2"]["statut"] == "NON CONFORME" and r["C5"]["statut"] == "LIMITE"
def test_chaque_regle_cite_un_article(): assert all(x["article"] and conformite.TEXTES[x["texte"]]["url"].startswith("https://") and conformite.TEXTES[x["texte"]]["etat"] for x in pret("A")[0].r["verifier_conformite"]["regles"])
def test_texte_non_lu_jamais_conforme(): assert all(x["statut"] == "À VÉRIFIER" for x in pret("B")[0].r["verifier_conformite"]["regles"] if conformite.TEXTES[x["texte"]]["etat"].startswith(conformite.NON_LU))
def test_kpuere_en_json_donne_les_memes_resultats():
    import nouveau; j = nouveau.exporter(); j["decisions"] = {k: {"valeur": v, "preuve": "essai de test"} for k, v in agent.SCENARIOS["A"].items()}; c = lance(j)["chiffres"]; r = pret("A")[0].r
    assert (c["ttc"], c["hmt"], c["pmin"], c["kwc"]) == (r["estimer_cout"]["TTC"], r["dimensionner_pompe"]["HMT_m"], r["simuler_reseau"]["P_min_m"], r["dimensionner_hybride"]["champ_kWc"])
def test_village_fictif_complet():
    r = lance(village()); assert r["etat"] == "fini", r; s = {(x["id"], x["exigence"].split()[0]): x["statut"] for x in r["conformite"]["regles"]}
    assert s["C1","Au"] == "CONFORME" and s["C7","Arsenic"] == "NON CONFORME" and s["C3","Borne"] == "CONFORME" and r["chiffres"]["desservie"] == round(1500*1.025**16)
    from docx import Document; d = Document(os.path.join(r["d"], "rapport_avant_projet.docx")); t = " ".join([p.text for p in d.paragraphs]+[c.text for b in d.tables for l in b.rows for c in l.cells]); assert "Village-Test" in t and not any(x in t for x in ("Kpuéré","Noumbiel","mémoire","BOUSSOUKOULA","Grundfos")), [x for x in ("Kpuéré","Noumbiel","mémoire","BOUSSOUKOULA","Grundfos") if x in t]
def test_contradiction_dans_le_formulaire():
    j = village(); j["entrees"]["debit_forage_m3h"] = [[12,"rapport A"],[9,"rapport B"]]; r = lance(j); assert r["etat"] == "decision" and r["cle"] == "debit_forage_m3h" and len(r["choix"]) == 2
def test_formulaire_erreurs_claires():
    def m(f): j = village(); f(j); r = lance(j); assert r["etat"] == "erreur", r; return r["message"]
    assert "n'existe pas" in m(lambda j: j["reseau"]["tuyaux"].append(["N1","ZZ","",63])) and "non reliés" in m(lambda j: j["reseau"]["noeuds"].append(["SEUL",9,9,300,""])) and "n'est pas un nombre" in m(lambda j: j["entrees"].update(niveau_dynamique_m=[["abc",""]]))
    assert "24 h" in m(lambda j: j["entrees"].update(debit_forage_m3h=[[1,"x"]])) and "unité" in m(lambda j: j["entrees"].update(taux=[[2.5,"x"]]))
def test_serveur_refuse_les_autres_sites():
    import app, threading, http.client; s = app.ThreadingHTTPServer(("127.0.0.1", 0), app.H); threading.Thread(target=s.serve_forever, daemon=True).start(); p = s.server_port
    def g(ch, **h): c = http.client.HTTPConnection("127.0.0.1", p); c.request("GET", ch, headers=h); r = c.getresponse(); r.read(); return r.status
    assert g("/") == 200 and g("/api/exemple") == 200 and g("/", Host="mechant.example") == 403 and g("/api/exemple", Origin="https://mechant.example") == 403 and g("/projets/../agent.py") == 404 and g("/projets/%2e%2e/agent.py") == 404 and g("/projets/..%5Cagent.py") == 404; s.shutdown()

if __name__ == "__main__":
    os.chdir(tempfile.mkdtemp()); n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); n += 1; print("ok ", k)
    print(n, "tests passed")
