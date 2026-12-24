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

if __name__ == "__main__":
    os.chdir(tempfile.mkdtemp()); n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); n += 1; print("ok ", k)
    print(n, "tests passed")
