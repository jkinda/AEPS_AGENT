"""Engineering tools. Plain Python: exact, repeatable, testable. The LLM never does arithmetic."""
import math, re
import dossier_kpuere as D
import structure, plans

class Projet:
    """The environment: project data, decisions and results."""
    def __init__(self, demander=None):
        self.e = {k: list(v) for k, v in D.ENTREES.items()}
        self.decisions, self.r, self.audit, self.demander = {}, {}, None, demander

    def val(self, cle):
        if cle in self.decisions: return self.decisions[cle]["valeur"]
        c = self.e[cle]
        if len(c) > 1:
            raise ValueError(f"'{cle}' has conflicting values {[v for v,_ in c]}. Call demander_ingenieur with cle='{cle}'.")
        return c[0][0]

    def besoin(self, *noms):
        for n in noms:
            if n not in self.r: raise ValueError(f"Missing result '{n}'. Call {n} first.")

    def conflits(self):
        return [k for k, v in self.e.items() if len(v) > 1 and k not in self.decisions]

    # ---------- reading and checking ----------
    def lire_dossier(self):
        return {k: [{"valeur": v, "source": s} for v, s in c] for k, c in self.e.items()}

    def controler_dossier(self):
        F = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
        a = [f"CONTRADICTION {k} : " + " / ".join(f"{v} ({s})" for v, s in self.e[k]) for k in self.e if len(self.e[k]) > 1]
        for n, (z, h, p) in D.NOEUDS_DECLARES.items():
            if abs(h - z - p) > .15: a.append(f"NŒUD {n} : charge {F(h,1)} - altitude {F(z)} = {F(h-z)} m, mais le tableau donne {F(p)} m (altitude cohérente avec le tableau : {F(h-p)} m)")
        v, j = hydraulique(5.0, 53.6, 150)
        a.append(f"REFOULEMENT DE 63 à 5 m³/h : le recalcul donne V = {F(v)} m/s et J = {F(j,1)} m/km ; le document donne V = 0,45, J = 3,5 (texte) et 1,074 (tableau)")
        s = sum((b - a_) * k for a_, b, k in D.PROFIL)
        a.append(f"PROFIL DE CONSOMMATION : la somme des coefficients vaut {F(s,1)} h au lieu de 24")
        a.append("TABLEAU DU RÉSERVOIR : il suppose 6,5 m³/h pendant 10 h, plus que le débit du forage et que les 8,5 h de pompage admises ailleurs")
        a.append(f"DEVIS : il garde {D.DECLARE['modules_devis']} modules et une HMT de {D.DECLARE['HMT_devis']} m ; le calcul du document donne {D.DECLARE['modules_calcul']} modules et {D.DECLARE['HMT']} m")
        a += structure.auditer_note()
        a += [f"RELECTURE HUMAINE : {x}" for x in D.REMARQUES]
        self.audit = a
        return a

    def demander_ingenieur(self, cle, pourquoi):
        if cle not in self.e: raise ValueError(f"Unknown input. Conflicts to settle: {self.conflits()}")
        if cle in self.decisions: return self.decisions[cle]
        rep = self.demander(cle, self.e[cle], pourquoi) if self.demander else None
        if rep is None: return {"statut": "NO ANSWER", "consigne": "Do not choose for the engineer. Stop with suspendre."}
        self.decisions[cle] = {"valeur": rep[0], "justification": rep[1]}
        return self.decisions[cle]

    # ---------- design ----------
    def calculer_besoins(self):
        v = self.val
        pop = round(v("population_ref") * (1 + v("taux")) ** (v("horizon") - v("annee_ref")))
        des = round(pop * v("taux_desserte")); dem = des * v("conso_l_hab_j") / 1000
        prod = dem * v("coef_pertes"); pj = prod * v("coef_pj"); qh = pj / 24 * v("coef_ph")
        self.r["calculer_besoins"] = dict(population=pop, desservie=des, demande_m3j=round(dem,1), production_m3j=round(prod,1),
                                         pointe_m3j=round(pj,2), pointe_horaire_ls=round(qh/3.6,2))
        return self.r["calculer_besoins"]

    def verifier_ressource(self):
        self.besoin("calculer_besoins"); q, h = self.val("debit_forage_m3h"), self.val("heures_pompage")
        pj = self.r["calculer_besoins"]["pointe_m3j"]
        self.r["verifier_ressource"] = dict(volume_m3j=round(q*h,1), couverture_pct=round(100*q*h/pj), heures_necessaires=round(pj/q,1),
                                            suffisante=q*h >= pj)
        return self.r["verifier_ressource"]

    def dimensionner_refoulement(self):
        q, L = self.val("debit_forage_m3h"), self.val("longueur_refoul_m")
        stat = self.val("cote_trop_plein_m") - self.val("cote_forage_m"); opts = []
        for de, (di, ep, prix) in D.PVC_PN16.items():
            v, j = hydraulique(q, di, self.val("hazen_williams"))
            c = 9900 / math.sqrt(48.3 + 33 * di / ep); dp = .866 * c * v / 9.81
            opts.append(dict(DE=de, V_ms=round(v,2), J_m_km=round(j,2), pertes_m=round(j*L/1000*self.val("coef_singulieres"),1),
                             surpression_m=round(dp,1), P_max_bar=round((stat+dp)/10.2,1), cout_FCFA=prix*L))
        ok = [o for o in opts if o["J_m_km"] <= 5 and o["P_max_bar"] <= 16]
        self.r["dimensionner_refoulement"] = dict(options=opts, choix=ok[0], regle="smallest DE with J <= 5 m/km and P <= PN16",
            alerte=None if ok[0]["V_ms"] >= .5 else "V below 0.5 m/s: risk of deposits, engineer to accept or change DE")
        return self.r["dimensionner_refoulement"]

    def dimensionner_pompe(self):
        self.besoin("dimensionner_refoulement"); q = self.val("debit_forage_m3h")
        geo = self.val("cote_trop_plein_m") - self.val("cote_forage_m") + self.val("niveau_dynamique_m")
        hmt = geo + self.r["dimensionner_refoulement"]["choix"]["pertes_m"]
        (q1,h1),(q2,h2) = D.POMPE["courbe"]; hp = h1 + (h2-h1)*(q-q1)/(q2-q1); marge = hp - hmt
        avis = "head too low" if marge < 0 else "suitable" if marge <= .25*hmt else "heavily oversized: pick a smaller model in the catalogue"
        self.r["dimensionner_pompe"] = dict(H_geo_m=round(geo,2), HMT_m=round(hmt,1), P_arbre_kW=round(2.725e-3*q*hmt/self.val("rendement_pompe"),2),
            pompe_verifiee=D.POMPE["nom"], H_pompe_m=round(hp), avis=avis, etages_indicatifs=math.ceil(1.1*hmt/(hp/D.POMPE["etages"])))
        return self.r["dimensionner_pompe"]

    def dimensionner_solaire(self):
        self.besoin("dimensionner_pompe"); V = self.val("debit_forage_m3h") * self.val("heures_solaire")
        pc = 2.725 * V * self.r["dimensionner_pompe"]["HMT_m"] / (self.val("rendement_chaine") * self.val("irradiation"))
        m = D.MODULE; lo, hi = math.ceil(m["onduleur_V"][0]/m["V"]), math.floor(m["onduleur_V"][1]/m["V"])
        n = max(math.ceil(pc/m["Wc"]), lo)
        self.r["dimensionner_solaire"] = dict(Pc_Wc=round(pc), modules=n, champ_Wc=n*m["Wc"], tension_V=round(n*m["V"]), serie_unique_ok=lo<=n<=hi,
            contrainte="inverter voltage" if pc/m["Wc"] < lo else "power")
        return self.r["dimensionner_solaire"]

    def dimensionner_reservoir(self):
        self.besoin("calculer_besoins", "verifier_ressource"); pj = self.r["calculer_besoins"]["pointe_m3j"]
        q = self.val("debit_forage_m3h"); s = sum((b-a)*k for a,b,k in D.PROFIL); T = self.r["verifier_ressource"]["heures_necessaires"]
        if T > 24: raise ValueError("Even 24 h of pumping does not cover the peak day: a second source is needed.")
        x, c = [], 0.
        for m in range(1440):
            t = m/60; k = next(k for a,b,k in D.PROFIL if a <= t < b)
            c += (q if 5 <= t < 5+T else 0)/60 - pj*k/s/60; x.append(c)
        vol = max(x+[0]) - min(x+[0]); cap = self.val("volume_reservoir_m3")
        self.r["dimensionner_reservoir"] = dict(volume_theorique_m3=round(vol,1), volume_retenu_m3=cap, suffisant=vol <= cap,
            hypothese=f"pumping {T} h/day from 05:00 at {q} m3/h, profile normalised to 24 h")
        return self.r["dimensionner_reservoir"]

    def simuler_reseau(self):
        P, V = epanet(); bas = min(P, key=P.get)
        ecart = max(abs(P[n]-D.NOEUDS_DECLARES[n][2]) for n in P)
        self.r["simuler_reseau"] = dict(noeud_critique=bas, P_min_m=round(P[bas],2), P_max_m=round(max(P.values()),2), V_min=round(min(V.values()),2),
            V_max=round(max(V.values()),2), conforme=P[bas] >= self.val("pression_min_m")-.05, marge_m=round(P[bas]-self.val("pression_min_m"),2), ecart_max_au_memoire_m=round(ecart,2))
        return self.r["simuler_reseau"]

    def estimer_cout(self):
        self.besoin("calculer_besoins","dimensionner_refoulement","dimensionner_solaire")
        ht = D.COUT_FIXE + self.r["dimensionner_refoulement"]["choix"]["cout_FCFA"] + self.r["dimensionner_solaire"]["modules"]*D.MODULE["prix"]
        ttc = ht*(1+D.TVA)
        self.r["estimer_cout"] = dict(HT=round(ht), TTC=round(ttc), par_personne=round(ttc/self.r["calculer_besoins"]["desservie"]),
            reserve="unit prices of the initial study, not updated; pump, cable and generator lines also unchanged")
        return self.r["estimer_cout"]

    # ---------- structure, foundations, generator, drawings ----------
    def verifier_chateau(self):
        v = self.val; ep, cv, q = v("poteau_ep_mm"), v("contreventement"), v("vent_q_daN_m2")
        r = structure.chateau(ep, cv, q)
        r["epaisseur_mini_mm"] = next((e for e in D.EPAISSEURS if structure.chateau(e, cv, q)["conforme"]), None)
        self.r["verifier_chateau"] = r; return {k: x for k, x in r.items() if k != "reactions"}

    def dimensionner_fondations(self):
        self.besoin("verifier_chateau")
        self.r["dimensionner_fondations"] = structure.fondations(self.r["verifier_chateau"]["reactions"], 1000*self.val("sol_ELU_MPa"))
        return self.r["dimensionner_fondations"]

    def dimensionner_groupe(self):
        self.besoin("verifier_ressource", "dimensionner_pompe"); m = D.MOTEUR_REF
        arbre = self.r["dimensionner_pompe"]["P_arbre_kW"]
        P = next((x for x in D.MOTEURS_kW if x >= 1.05*arbre), None)
        if P is None: raise ValueError("Motor larger than the catalogue: extend MOTEURS_kW")
        I = m["I"]*P/m["kW"]; marche = math.sqrt(3)*.4*I; dem = marche*m["demarrage"]
        S = max(marche/.7, dem/self.val("groupe_surcharge"))/self.val("groupe_declassement")
        std = next((g for g in D.GROUPES_kVA if g >= S), None)
        h = max(0, self.r["verifier_ressource"]["heures_necessaires"] - self.val("heures_solaire"))
        gas = marche*m["cosphi"]*h*self.val("gasoil_l_kWh")
        self.r["dimensionner_groupe"] = dict(moteur_kW=P, S_marche_kVA=round(marche,1), S_demarrage_direct_kVA=round(dem,1), S_requise_kVA=round(S,1), groupe_kVA=std,
            heures_par_jour_pointe=round(h,1), gasoil_L_jour_pointe=round(gas,1), autonomie_cuve_1000L_jours=round(1000/gas) if gas else None,
            remarque="direct-on-line start; a soft starter or the pump inverter would allow a smaller set: ask the manufacturer")
        return self.r["dimensionner_groupe"]

    def produire_plans(self, dossier="plans"):
        self.besoin("verifier_chateau","dimensionner_fondations","dimensionner_groupe","dimensionner_solaire","simuler_reseau","dimensionner_refoulement")
        self.r["produire_plans"] = plans.produire(self, dossier); return self.r["produire_plans"]

    def alertes(self):
        """Compiled by code, so that no summary can hide a failure."""
        r, a = self.r, []; g = lambda n, k: r.get(n, {}).get(k)
        if g("verifier_ressource","suffisante") is False: a.append(f"RESSOURCE : le forage couvre {g('verifier_ressource','couverture_pct')} % de la pointe ; il faudrait {g('verifier_ressource','heures_necessaires')} h de pompage par jour.")
        if g("dimensionner_refoulement","alerte"): a.append(f"REFOULEMENT : vitesse {g('dimensionner_refoulement','choix')['V_ms']} m/s, risque de dépôts.")
        if g("dimensionner_pompe","avis") not in (None,"suitable"): a.append(f"POMPE : {D.POMPE['nom']} inadaptée à une HMT de {g('dimensionner_pompe','HMT_m')} m.")
        if "simuler_reseau" in r and r["simuler_reseau"]["marge_m"] < .5: a.append(f"RÉSEAU : pression de {g('simuler_reseau','P_min_m')} m au nœud {g('simuler_reseau','noeud_critique')}, aucune marge.")
        if g("dimensionner_reservoir","suffisant") is False: a.append("RÉSERVOIR : volume insuffisant.")
        if g("verifier_chateau","conforme") is False: a.append(f"STRUCTURE NON CONFORME : taux de travail {g('verifier_chateau','taux_max')} pour les poteaux ; épaisseur minimale trouvée : {g('verifier_chateau','epaisseur_mini_mm') or 'aucune dans la liste'} mm.")
        if g("dimensionner_fondations","B_retenu_m") is None and "dimensionner_fondations" in r: a.append("FONDATIONS : aucune semelle jusqu'à 5 m ne convient.")
        elif "dimensionner_fondations" in r and not g("dimensionner_fondations","semelle_2m_conforme"): a.append(f"FONDATIONS : la semelle de 2,00 m du dossier ne convient pas ; {g('dimensionner_fondations','B_retenu_m')} m requis.")
        if "dimensionner_groupe" in r and g("dimensionner_groupe","groupe_kVA") != 15: a.append(f"GROUPE : {g('dimensionner_groupe','groupe_kVA')} kVA calculés, contre 15 kVA au devis (devis non modifié).")
        a = [re.sub(r"(?<=\d)\.(?=\d)", ",", x) for x in a]
        return a + ["SOL : contrainte admissible supposée, aucune étude géotechnique."]

    def rediger_rapport(self, avis):
        """Professional report, Word and PDF. Any number in `avis` that no tool produced is refused."""
        import rapport
        if self.manquants(): raise ValueError(f"Results missing: {self.manquants()}")
        faux = rapport.nombres_inconnus(self, avis)
        if faux: raise ValueError(f"These numbers come from no tool: {faux}. Remove them or copy them exactly from the results.")
        if self.audit is None: self.controler_dossier()
        return rapport.produire(self, avis)

    REQUIS = ["calculer_besoins","verifier_ressource","dimensionner_refoulement","dimensionner_pompe","dimensionner_solaire",
              "dimensionner_reservoir","simuler_reseau","estimer_cout",
              "verifier_chateau","dimensionner_fondations","dimensionner_groupe","produire_plans"]
    def manquants(self): return [r for r in self.REQUIS if r not in self.r]

    def rediger_note(self, chemin="note_de_calcul.md"):
        if self.manquants(): raise ValueError(f"Results missing: {self.manquants()}")
        t = ["# Note de calcul provisoire : AEPS de Kpuéré","","**Projet de note à vérifier et à signer par un ingénieur.** Les chiffres viennent des outils de calcul, pas du modèle de langage.","","## Alertes",""] + [f"- {x}" for x in self.alertes()] + ["","## Décisions de l'ingénieur",""]
        t += [f"- **{k}** = {d['valeur']} ({d['justification']})" for k,d in self.decisions.items()]
        for n in self.REQUIS:
            t += ["",f"## {n.replace('_',' ').capitalize()}","","| Grandeur | Valeur |","|---|---|"]
            for k,v in self.r[n].items():
                if k in ("options","reactions"): continue
                if isinstance(v, dict): v = ", ".join(f"{a} = {b}" for a,b in v.items())
                t.append(f"| {k} | {v} |")
        t += ["","## Points relevés dans le dossier",""]+[f"- {a}" for a in (self.audit or ["Contrôle non exécuté"])]
        t += ["","## Hors périmètre","","Jonction cône-virole, plateforme, boulons et ancrages, contreventement lui-même, armatures supérieures des semelles, poinçonnement, séisme, fatigue, tassements, réseau électrique, qualité de l'eau, profils en long."]
        open(chemin,"w",encoding="utf-8").write("\n".join(t)+"\n"); return {"fichier": chemin}

def hydraulique(q_m3h, di_mm, C):
    q, d = q_m3h/3600, di_mm/1000
    return 4*q/(math.pi*d*d), 1000*10.675*q**1.852/(C**1.852*d**4.871)

def epanet():
    """Steady state at peak with the EPANET engine (through the wntr library)."""
    import wntr, tempfile, os
    wn = wntr.network.WaterNetworkModel(); wn.options.hydraulic.headloss = "H-W"; wn.options.time.duration = 0
    wn.add_reservoir(D.RESERVOIR[0], base_head=D.RESERVOIR[1])
    for n,(z,q) in D.NOEUDS.items(): wn.add_junction(n, base_demand=q/1000, elevation=z)
    for t,a,b,L,d in D.TUYAUX: wn.add_pipe(t, a, b, length=L, diameter=d/1000, roughness=150)
    with tempfile.TemporaryDirectory() as td:
        s = wntr.sim.EpanetSimulator(wn).run_sim(file_prefix=os.path.join(td,"r"))
    return {n: float(s.node["pressure"][n].iloc[0]) for n in D.NOEUDS}, {t[0]: float(s.link["velocity"][t[0]].iloc[0]) for t in D.TUYAUX}
