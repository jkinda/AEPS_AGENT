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

# --- dimensionnement depuis les données fondamentales ---
def dim(**k):
    import nouveau; j = {"nom":"Essai", "lieu":"fictif", **BASE}; j = json.loads(json.dumps(j)); b = k.pop("bornes", None); j["maisons"] = k.pop("maisons", None); j["valeurs"].update(k)
    if b is not None: j["bornes"] = b
    f = os.path.join(tempfile.mkdtemp(), "d.json"); json.dump(j, open(f, "w", encoding="utf-8")); return json.loads(subprocess.run([sys.executable, os.path.join(ICI, "lancer.py"), f, "--dimensionner"], capture_output=True).stdout)
def _base():
    import nouveau; return nouveau.fondamentales()
BASE = _base()
def etape(r, t): return next(e for e in r["etapes"] if e["titre"].startswith(t))
def test_dimensionnement_retrouve_kpuere():
    s = dim()["resume"]; assert abs(s["hmt"]-138) < 1 and abs(s["sous_cuve"]-11) <= .5 and s["pointe"] == 65.5, s
def test_dimensionnement_confirme_par_epanet():   # calcul à la main du réseau ramifié, puis moteur EPANET
    p = dim()["projet"]; p["decisions"] = {"couverture_solaire_pct":{"valeur":90,"preuve":"essai de test"}}; r = lance(p); assert r["etat"] == "fini", r
    assert 10.5 <= r["chiffres"]["pmin"] < 11.1 and r["chiffres"]["taux"] <= .9 and not any(a.startswith(("RÉSERVOIR","RÉSEAU","STRUCTURE","RESSOURCE")) for a in r["alertes"]), (r["chiffres"], r["alertes"])
def test_dimensionnement_dotation_reglementaire():
    r = dim(dotation=25); assert etape(r, "Population")["statut"] == "" and etape(r, "Forage")["statut"] == "INSUFFISANT" and "1 forage de plus" in " ".join(r["avertissements"]) and r["forages_manquants"] == 1
def test_dimensionnement_arret_si_eau_insuffisante(): r = dim(dotation=40); assert r["projet"] is None and "Calcul arrêté" in r["avertissements"][0]
def test_dimensionnement_sans_position(): r = dim(bornes=[], z_borne=278, d_borne=900); assert r["reseau_complet"] is False and r["projet"]["reseau"]["tuyaux"] == [] and r["resume"]["bornes"] == 11
def test_dimensionnement_erreurs(): assert "position des bornes" in dim(bornes=[])["message"] and "manquante" in dim(debit="")["message"] and "zones" in dim(z_chateau=240)["message"]
def test_coordonnees_decalees():   # UTM : seul l'écart au château d'eau compte
    a = dim(); b = dim(x_ce=BASE["valeurs"]["x_ce"]+5e5, y_ce=BASE["valeurs"]["y_ce"]+1e6, bornes=[[x+5e5, y+1e6, z] for x, y, z in BASE["bornes"]]); assert a["resume"] == b["resume"]

# --- plusieurs forages, carte, annexe ---
def test_deux_forages_identiques_a_la_main():
    r = lance(village(forages=[["", 12, 35, 300, 900, "test"]])); u = lance(village()); c, d = r["chiffres"], u["chiffres"]
    assert r["etat"] == "fini" and abs(c["heures"]-d["heures"]/2) < .1 and c["hmt"] == d["hmt"] and c["couverture"] == 2*d["couverture"] or abs(c["couverture"]-2*d["couverture"]) <= 1
def test_puissance_et_groupe_de_deux_forages():
    p = Projet(agent.ingenieur_scenario("A")); q = Projet(agent.ingenieur_scenario("A")); D.FORAGES[:] = [dict(nom="Forage 2", debit=3., niveau=20., cote=210., longueur=800., lieu="", source="test")]
    try:
        for k in ("debit_forage_m3h","cote_forage_m","longueur_refoul_m"): p.demander_ingenieur(k, "")
        for k in ("calculer_besoins","verifier_ressource","dimensionner_refoulement","dimensionner_pompe","dimensionner_groupe"): getattr(p, k)()
        a = p.r["dimensionner_pompe"]; b = a["autres"][0]; j = outils.hydraulique(3., D.PVC_PN16[p.r["dimensionner_refoulement"]["autres"][0]["DE"]][0], 150)[1]; h = 292.44-210+20+j*.8*1.2
        assert p.debit() == 8 and abs(b["HMT_m"]-h) < .1 and abs(b["P_arbre_kW"]-2.725e-3*3*h/.55) < .01 and abs(a["P_totale_kW"]-a["P_arbre_kW"]-b["P_arbre_kW"]) < .011
        g = p.r["dimensionner_groupe"]; s = [math.sqrt(3)*.4*9.6*m/4 for m in g["moteurs_kW"]]; assert abs(g["S_demarrage_direct_kVA"]-(sum(s)+4*max(s))) < .1
    finally: D.FORAGES.clear()
def test_deux_forages_respectent_le_decret():
    j = json.loads(json.dumps(BASE)); j.update(nom="Essai", forages=[["à trouver",5,25.29,199.75,5000,"HYPOTHÈSE : forage à trouver"]]); j["valeurs"]["dotation"] = 25
    f = os.path.join(tempfile.mkdtemp(), "d.json"); json.dump(j, open(f, "w", encoding="utf-8")); r = json.loads(subprocess.run([sys.executable, os.path.join(ICI, "lancer.py"), f, "--dimensionner"], capture_output=True).stdout); assert r["forages_manquants"] == 0 and r["resume"]["forages"] == 2 and r["resume"]["heures"] == 9.6
    p = r["projet"]; p["decisions"] = {"couverture_solaire_pct":{"valeur":100,"preuve":"essai de test"}}; z = lance(p); assert z["etat"] == "fini" and any("NON CONFIRMÉ" in a for a in z["alertes"]), z
    from docx import Document; d = Document(os.path.join(z["d"], "rapport_avant_projet.docx")); t = " ".join([x.text for x in d.paragraphs]+[c.text for b in d.tables for l in b.rows for c in l.cells])
    assert "Annexe A : étapes du dimensionnement" in t and "Annexe C : plans provisoires" in t and all(x["titre"] in t for x in r["etapes"]) and "Refoulement forage 2" in t
def test_annexe_signale_un_ecart():
    p = dim()["projet"]; p["entrees"]["volume_reservoir_m3"] = [[30,"choix de l'ingénieur"]]; p["chateau"]["H"] = ""; p["decisions"] = {"couverture_solaire_pct":{"valeur":90,"preuve":"essai de test"}}; z = lance(p)
    from docx import Document; d = Document(os.path.join(z["d"], "rapport_avant_projet.docx")); l = next([c.text for c in r.cells] for b in d.tables for r in b.rows if r.cells[0].text == "Réservoir (m³)"); assert l == ["Réservoir (m³)","15","30","+100 %"], l
def test_utm_aller_retour():   # valeur de référence : pyproj, EPSG:32630
    import altitudes; x, y = altitudes.vers_utm(9.473611, -2.793333, 30); a, b = altitudes.depuis_utm(x, y, 30); assert abs(x-522686.0) < 60 and abs(a-9.473611) < 1e-9 and abs(b+2.793333) < 1e-9, (x, y)
def dalle(d):
    import array; n = 1201; g = array.array("h", [300+(n-1-i)//100+j//100 for i in range(n) for j in range(n)]); sys.byteorder == "little" and g.byteswap(); open(os.path.join(d, "N09W003.hgt"), "wb").write(g.tobytes())
def test_altitude_dalle_locale():
    import altitudes; d = tempfile.mkdtemp(); dalle(d); av = altitudes.MNT; altitudes.MNT = d; altitudes._tuiles.clear()
    try: z = altitudes.hgt(9.5, -2.5); assert abs(z-312) < .01, z; assert altitudes.hgt(12.5, -1.5) is None
    finally: altitudes.MNT = av; altitudes._tuiles.clear()
def test_altitude_satellite_signalee():
    j = json.loads(json.dumps(BASE)); j["bornes"][0].append("MNT SRTM"); r = dim(bornes=j["bornes"]); assert "satellite" in " ".join(r["avertissements"])

# --- levé GPS et proposition de bornes ---
import altitudes, bornes, releve
LA, LO = 9.4736, -2.7933; X0, Y0 = altitudes.vers_utm(LA, LO, 30)
def lev(texte, app="gnss", actuels=(), nom="leve.csv"): return releve.analyser(dict(texte=texte, nom=nom, appareil=app, zone=30, actuels=list(actuels)))
def pose(t, i, dx, dy, z=280.): return dict(t=t, i=i, x=X0+dx, y=Y0+dy, z=z, origine="MNT SRTM")
def hors_ligne(f):
    a, b = altitudes.altitudes, bornes.osm; altitudes.altitudes = lambda P: [(280., "MNT SRTM")]*len(P)
    try: return f()
    finally: altitudes.altitudes, bornes.osm = a, b
def test_leve_formats():
    v = f"Nom;Latitude;Longitude;Altitude (m)\nCE;{LA};{LO};281,25\nBF 2;9,4740;-2,7940;279,5\n".replace(".", ","); a = hors_ligne(lambda: lev(v))["points"]; assert [(p["t"], p["num"], p["z"]) for p in a] == [("CE",0,281.25),("BF",2,279.5)], a
    b = hors_ligne(lambda: lev(f"CE,{X0:.2f},{Y0:.2f},281.25\nBF1,{X0+100:.2f},{Y0:.2f},279"))["points"]; assert abs(b[0]["x"]-X0) < .02 and b[1]["t"] == "BF"
    c = hors_ligne(lambda: lev(f"BF1\t{Y0:.2f}\t{X0:.2f}\t279"))["points"][0]; assert abs(c["x"]-X0) < .02 and abs(c["y"]-Y0) < .02      # X et Y inversés
    g = hors_ligne(lambda: lev(f'<?xml version="1.0" encoding="UTF-8"?><gpx xmlns="http://www.topografix.com/GPX/1/1"><wpt lat="{LA}" lon="{LO}"><ele>281.2</ele><name>Forage 1</name></wpt><trk><trkseg><trkpt lat="{LA}" lon="{LO}"/></trkseg></trk></gpx>', nom="a.gpx")); assert g["total"] == 2 and g["points"][0]["t"] == "F" and g["points"][0]["z"] == 281.2
def test_leve_refus():
    for t in ('<!DOCTYPE x [<!ENTITY a "b">]><gpx></gpx>', "bonjour\nmonde", "", "<gpx><wpt"):
        try: lev(t); assert 0, t
        except ValueError: pass
def test_leve_corrige_nom_puis_position():
    r = lev(f"nom;x;y;z\nBF1;{X0+160};{Y0};284\nP7;{X0+505};{Y0};283\nCE;{X0+3};{Y0};282\n", actuels=[pose("CE",0,0,0), pose("BF",0,100,0), pose("BF",1,500,0), pose("BF",2,900,0)]); c = r["corrections"]
    assert [(x["libelle"], x["par"], x["dz"]) for x in c] == [("Château d'eau","nom",2),("Borne 1","nom",4),("Borne 2","position",3)] and "Borne 3" in " ".join(r["avertissements"]) and r["decalage"] == 3
def test_leve_ellipsoide_signale():
    r = lev(f"nom;x;y;z\nCE;{X0};{Y0};306\nBF1;{X0+100};{Y0};305\n", actuels=[pose("CE",0,0,0), pose("BF",0,100,0)]); assert r["decalage"] == 25.5 and "ellipsoïde" in r["avertissements"][0]
def test_gps_de_poche_reste_signale_et_melange():
    j = json.loads(json.dumps(BASE)); s = lev(f"CE;{X0};{Y0};280", "poche", [pose("CE",0,0,0)])["source"]; j["bornes"][0].append(s); assert "GPS de poche" in " ".join(dim(bornes=j["bornes"])["avertissements"])
    j["bornes"][1].append("Levé topographique (a.csv)"); assert "mélangées" in " ".join(dim(bornes=j["bornes"])["avertissements"])
def hameaux(n=50):     # deux carrés de maisons séparés de 2 km : la solution est évidente, une borne au milieu de chacun
    return [altitudes.depuis_utm(X0+cx+(i%10)*20, Y0+(i//10)*20, 30) for cx in (0, 2000) for i in range(n)]
VAL = dict(population=280, annee=2025, horizon=2025, taux_pct=0, desserte_pct=100, taille_menage=5.6, detour=1.1)
def prop(P, V=(), **k):
    def f(): bornes.osm = lambda *a: (P, list(V)); return bornes.proposer(dict(lat=LA, lon=LO, rayon=3000, zone=30, valeurs={**VAL, **k}))
    return hors_ligne(f)
def test_bornes_deux_hameaux():
    r = prop(hameaux()); assert r["menages"] == 50 and len(r["bornes"]) == 2 and r["part"] == 100      # 50 ménages : une borne suffirait en nombre, pas en distance
    for cx, b in zip((90, 2090), sorted(r["bornes"], key=lambda b: b["x"])): assert abs(b["x"]-X0-cx) < 1 and abs(b["y"]-Y0-40) < 1 and b["menages"] == 25, b
def test_bornes_capacite():
    r = prop(hameaux(), population=1120); assert r["menages"] == 200 and len(r["bornes"]) >= 4 and max(b["menages"] for b in r["bornes"]) <= 50 and r["part"] >= 95
def test_bornes_au_bord_de_la_voie():
    v = [altitudes.depuis_utm(X0-100, Y0+70, 30), altitudes.depuis_utm(X0+2400, Y0+70, 30)]; r = prop(hameaux(), [v]); assert all(abs(b["y"]-Y0-70) < 1 for b in r["bornes"]), r["bornes"]
def test_bornes_carte_vide_ou_incomplete():
    for P, m in (([], "Aucune maison"), (hameaux()[:3], "trop incomplète")):
        try: prop(P, population=2000); assert 0
        except ValueError as e: assert m in str(e), e
def test_bornes_fichier_batiments():
    d = tempfile.mkdtemp(); av = bornes.DOSSIER; bornes.DOSSIER = d; import gzip
    with gzip.open(os.path.join(d, "ob.csv.gz"), "wt") as f: f.write("latitude,longitude,area_in_meters,confidence,geometry,full_plus_code\n"+"".join(f'{a:.7f},{b:.7f},30,{c},"POLYGON((1 2, 3 4))",X\n' for a, b, c in [(*p, .9) for p in hameaux()]+[(LA, LO, .66), (12.3, -1.5, .9)]))
    try: P, n = bornes.fichiers(LA, LO, 3000); assert len(P) == 100 and n == ["ob.csv.gz"]
    finally: bornes.DOSSIER = av
def test_reponse_overpass():     # réponse simulée, au format documenté : maison, école écartée, voie
    import io, urllib.request; d = {"elements":[{"type":"way","center":{"lat":LA,"lon":LO},"tags":{"building":"yes"}}, {"type":"node","lat":LA,"lon":LO,"tags":{"building":"hut"}}, {"type":"way","center":{"lat":LA,"lon":LO},"tags":{"building":"school"}}, {"type":"way","geometry":[{"lat":LA,"lon":LO},{"lat":LA+.01,"lon":LO}],"tags":{"highway":"track"}}]}
    av = urllib.request.urlopen; urllib.request.urlopen = lambda *a, **k: io.BytesIO(json.dumps(d).encode())
    try: P, V = bornes.osm(LA, LO, 1000); assert len(P) == 2 and len(V) == 1 and len(V[0]) == 2
    finally: urllib.request.urlopen = av
def test_distance_reperee_reste_a_verifier():
    B = [[X0, Y0, 279, "Levé"], [X0+300, Y0, 279, "Levé"]]; k = dict(x_ce=X0, y_ce=Y0-200)
    r = dim(bornes=B, maisons=dict(source="OpenStreetMap", points=[[X0, Y0+400, LA, LO]]), **k); c = r["projet"]["conformite"]; assert c["distance_max_m"] == 440 and "1 maisons repérées" in c["distance_source"]
    j = village(); j["conformite"].update(c); a = lance(j); x = next(q for q in a["conformite"]["regles"] if q["id"] == "C3"); assert x["statut"] == "À VÉRIFIER", x
    j["conformite"]["distance_max_m"] = 700; x = next(q for q in lance(j)["conformite"]["regles"] if q["id"] == "C3"); assert x["statut"] == "NON CONFORME", x
def test_version_en_ligne_complete():     # tous les modules importés doivent être livrés
    import construire_web, re; d = construire_web.construire(os.path.join(tempfile.mkdtemp(), "s")); F = set(os.listdir(d)); assert {"index.html","pont.js","moteur.js","moteur_web.py","exemple.json","README.md","comptes.js","acces.js","application.js"} <= F and "app.py" not in F
    locaux = {f[:-3] for f in os.listdir(ICI) if f.endswith(".py")}
    for f in F:
        if f.endswith(".py"):
            for l in re.findall(r"^\s*(?:.*[:;] )?import ([\w, ]+)|from (\w+) import", open(os.path.join(d, f), encoding="utf-8").read(), re.M):
                for m in (l[0]+","+l[1]).split(","): m = m.split(" as ")[0].strip(); assert m not in locaux or m+".py" in F, (f, m)
def test_page_publique_sans_code():     # rien de confidentiel dans l'espace public, moteur complet dans moteur.json
    import construire_web; av = construire_web.ICI; d = construire_web.construire(os.path.join(tempfile.mkdtemp(), "s"), True); F = os.listdir(d); f = os.path.join(av, "moteur.json"); P = json.load(open(f, encoding="utf-8")); os.remove(f)
    assert not [x for x in F if x.endswith(".py") or x == "exemple.json"] and {"moteur_web.py","lancer.py","dossier_kpuere.py","exemple.json"} <= set(P) and "2092" not in " ".join(open(os.path.join(d, x), encoding="utf-8").read() for x in F)
def test_resultat_garde_pour_comparer():
    c = lance(village())["chiffres"]; assert c["bornes"] == 8 and c["ttc"] == round(c["ht"]*1.18) and c["global_energie"] >= c["energie_ht"] and {"par_personne","gasoil","solaire_an"} <= set(c)

if __name__ == "__main__":
    os.chdir(tempfile.mkdtemp()); n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); n += 1; print("ok ", k)
    print(n, "tests passed")
