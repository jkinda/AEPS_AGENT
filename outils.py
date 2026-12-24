"""Engineering tools. Plain Python: exact, repeatable, testable. The LLM never does arithmetic."""
import math, re
import dossier_kpuere as D
import structure, plans, energie, conformite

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
        return [k for k, v in self.e.items() if len(v) > 1 and k not in self.decisions and k not in D.CHOIX]

    # ---------- reading and checking ----------
    def lire_dossier(self):
        return {k: [{"valeur": v, "source": s} for v, s in c] for k, c in self.e.items()}

    def controler_dossier(self):
        F = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
        a = [f"CONTRADICTION {k} : " + " / ".join(f"{v} ({s})" for v, s in self.e[k]) for k in self.e if len(self.e[k]) > 1 and k not in D.CHOIX]
        if not D.KPUERE: import nouveau; a += nouveau.controle_general(self); self.audit = a; return a
        for n, (z, h, p) in D.NOEUDS_DECLARES.items():
            if abs(h - z - p) > .15: a.append(f"NŒUD {n} : charge {F(h,1)} - altitude {F(z)} = {F(h-z)} m, mais le tableau donne {F(p)} m (altitude cohérente avec le tableau : {F(h-p)} m)")
        v, j = hydraulique(5.0, 53.6, 150)
        a.append(f"REFOULEMENT DE 63 à 5 m³/h : le recalcul donne V = {F(v)} m/s et J = {F(j,1)} m/km ; le document donne V = 0,45, J = 3,5 (texte) et 1,074 (tableau)")
        s = sum((b - a_) * k for a_, b, k in D.PROFIL)
        a.append(f"PROFIL DE CONSOMMATION : la somme des coefficients vaut {F(s,1)} h au lieu de 24")
        a.append("TABLEAU DU RÉSERVOIR : il suppose 6,5 m³/h pendant 10 h, plus que le débit du forage et que les 8,5 h de pompage admises ailleurs")
        a.append(f"DEVIS : il garde {D.DECLARE['modules_devis']} modules et une HMT de {D.DECLARE['HMT_devis']} m ; le calcul du document donne {D.DECLARE['modules_calcul']} modules et {D.DECLARE['HMT']} m")
        k = .8*.9*.85*.55
        a.append(f"RENDEMENT DE LA CHAÎNE SOLAIRE : 0,8 x 0,9 x 0,85 x 0,55 = {F(k,3)}, et non {F(self.val('rendement_chaine'))} ; le champ du mémoire est sous-estimé de {F(100*(self.val('rendement_chaine')/k-1),0)} %")
        a.append(f"IRRADIATION : {F(self.val('irradiation'),1)} kWh/m²/j annoncés pour le mois le plus défavorable ; les heures de soleil de Gaoua en août donnent environ {F(energie.angstrom(D.INSOLATION_AOUT_H, D.LATITUDE),1)} (formule d'Ångström, plan horizontal)")
        a += structure.auditer_note()
        a += [f"RELECTURE HUMAINE : {x}" for x in D.REMARQUES]
        self.audit = a
        return a

    def demander_ingenieur(self, cle, pourquoi):
        if cle not in self.e: raise ValueError(f"Unknown input. Conflicts to settle: {self.conflits()}")
        if cle in self.decisions: return self.decisions[cle]
        if cle in D.CHOIX:
            self.besoin("comparer_variantes_energie"); pourquoi = "Variantes calculées : " + " ; ".join(f"{x['nom']} : {x['modules']} modules, {x['batteries']} batteries, {x['gasoil_L_an']} l de gasoil par an, {x['global_actualise']/1e6:.1f} M FCFA sur {D.HYBRIDE['duree_ans']} ans".replace(".", ",") for x in self.r["comparer_variantes_energie"]["variantes"] if x["nom"].startswith("Couverture"))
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
        self.besoin("calculer_besoins"); q, h = self.debit(), self.val("heures_pompage")
        pj = self.r["calculer_besoins"]["pointe_m3j"]
        self.r["verifier_ressource"] = dict(volume_m3j=round(q*h,1), couverture_pct=round(100*q*h/pj), heures_necessaires=round(pj/q,1),
                                            suffisante=q*h >= pj)
        return self.r["verifier_ressource"]

    def forages(self):
        """Tous les forages. Le premier vient des entrées du dossier, les autres de D.FORAGES. Ils pompent en même temps."""
        v = self.val; un = dict(nom="Forage 1" if D.FORAGES else "Forage", debit=v("debit_forage_m3h"), niveau=v("niveau_dynamique_m"), cote=v("cote_forage_m"), longueur=v("longueur_refoul_m"))
        return [un] + [dict(x) for x in D.FORAGES]
    def debit(self): return round(sum(x["debit"] for x in self.forages()), 3)

    def _refoulement(self, x):
        q, L = x["debit"], x["longueur"]; stat = self.val("cote_trop_plein_m") - x["cote"]; opts = []
        for de, (di, ep, prix) in D.PVC_PN16.items():
            v, j = hydraulique(q, di, self.val("hazen_williams"))
            c = 9900 / math.sqrt(48.3 + 33 * di / ep); dp = .866 * c * v / 9.81
            opts.append(dict(DE=de, V_ms=round(v,2), J_m_km=round(j,2), pertes_m=round(j*L/1000*self.val("coef_singulieres"),1),
                             surpression_m=round(dp,1), P_max_bar=round((stat+dp)/10.2,1), cout_FCFA=prix*L))
        ok = [o for o in opts if o["J_m_km"] <= 5 and o["P_max_bar"] <= 16]
        if not ok: raise ValueError(f"{x['nom']} : aucune conduite PVC PN16 de la liste ne convient (perte de 5 m/km ou pression de 16 bars dépassée). Revoir le débit, la cote du château d'eau ou le matériau.")
        return opts, ok[0]

    def dimensionner_refoulement(self):
        F = self.forages(); (opts, choix), *reste = [self._refoulement(x) for x in F]
        self.r["dimensionner_refoulement"] = dict(options=opts, choix=choix, regle="smallest DE with J <= 5 m/km and P <= PN16",
            alerte=None if choix["V_ms"] >= .5 else "V below 0.5 m/s: risk of deposits, engineer to accept or change DE", cout_total_FCFA=choix["cout_FCFA"]+sum(c["cout_FCFA"] for _, c in reste), autres=[dict(nom=x["nom"], **c) for x, (_, c) in zip(F[1:], reste)])
        return self.r["dimensionner_refoulement"]

    def dimensionner_pompe(self):
        self.besoin("dimensionner_refoulement"); R = self.r["dimensionner_refoulement"]; tp = self.val("cote_trop_plein_m"); l = []
        for x, c in zip(self.forages(), [R["choix"]]+R["autres"]):
            geo = tp - x["cote"] + x["niveau"]; hmt = geo + c["pertes_m"]
            if geo <= 0: raise ValueError(f"{x['nom']} : le trop-plein est plus bas que l'eau du forage. Vérifiez les altitudes.")
            l.append(dict(nom=x["nom"], debit_m3h=x["debit"], H_geo_m=round(geo,2), HMT_m=round(hmt,1), P_arbre_kW=round(2.725e-3*x["debit"]*hmt/self.val("rendement_pompe"),2)))
        un, q, hmt = l[0], l[0]["debit_m3h"], l[0]["HMT_m"]; r = {k: un[k] for k in ("H_geo_m","HMT_m","P_arbre_kW")}
        if not D.POMPE: r.update(pompe_verifiee=None, avis="suitable")
        else:
            (q1,h1),(q2,h2) = D.POMPE["courbe"]; hp = h1 + (h2-h1)*(q-q1)/(q2-q1); marge = hp - hmt
            r.update(pompe_verifiee=D.POMPE["nom"], H_pompe_m=round(hp), avis="head too low" if marge < 0 else "suitable" if marge <= .25*hmt else "heavily oversized: pick a smaller model in the catalogue", etages_indicatifs=math.ceil(1.1*hmt/(hp/D.POMPE["etages"])) if hp > 0 else None)
        self.r["dimensionner_pompe"] = dict(r, P_totale_kW=round(sum(x["P_arbre_kW"] for x in l),2), autres=l[1:]); return self.r["dimensionner_pompe"]

    def dimensionner_solaire(self):
        self.besoin("dimensionner_pompe"); po = self.r["dimensionner_pompe"]; h = self.val("heures_solaire")
        pc = 2.725 * h * sum(x["debit_m3h"]*x["HMT_m"] for x in [dict(debit_m3h=self.val("debit_forage_m3h"), HMT_m=po["HMT_m"])]+po["autres"]) / (self.val("rendement_chaine") * self.val("irradiation"))
        m = D.MODULE; lo, hi = math.ceil(m["onduleur_V"][0]/m["V"]), math.floor(m["onduleur_V"][1]/m["V"])
        n = max(math.ceil(pc/m["Wc"]), lo)
        self.r["dimensionner_solaire"] = dict(Pc_Wc=round(pc), modules=n, champ_Wc=n*m["Wc"], tension_V=round(n*m["V"]), serie_unique_ok=lo<=n<=hi,
            contrainte="inverter voltage" if pc/m["Wc"] < lo else "power")
        return self.r["dimensionner_solaire"]

    def dimensionner_reservoir(self):
        self.besoin("calculer_besoins", "verifier_ressource"); pj = self.r["calculer_besoins"]["pointe_m3j"]
        q = self.debit(); T = self.r["verifier_ressource"]["heures_necessaires"]
        if T > 24: raise ValueError("Même 24 h de pompage par jour ne couvrent pas le jour de pointe : il faut un second forage ou une autre ressource.")
        vol = volume_reservoir(pj, q, T, 5); cap = self.val("volume_reservoir_m3")
        self.r["dimensionner_reservoir"] = dict(volume_theorique_m3=round(vol,1), volume_retenu_m3=cap, suffisant=vol <= cap,
            hypothese=f"pumping {T} h/day from 05:00 at {q} m3/h, profile normalised to 24 h")
        return self.r["dimensionner_reservoir"]

    def simuler_reseau(self):
        P, V = epanet(); bas = min(P, key=P.get)
        ecart = max((abs(P[n]-D.NOEUDS_DECLARES[n][2]) for n in P if n in D.NOEUDS_DECLARES), default=None)
        self.r["simuler_reseau"] = dict(noeud_critique=bas, P_min_m=round(P[bas],2), P_max_m=round(max(P.values()),2), V_min=round(min(V.values()),2),
            V_max=round(max(V.values()),2), conforme=P[bas] >= self.val("pression_min_m")-.05, marge_m=round(P[bas]-self.val("pression_min_m"),2), **({} if ecart is None else {"ecart_max_au_memoire_m": round(ecart,2)}))
        return self.r["simuler_reseau"]

    # ---------- hybrid energy: solar + batteries + generator ----------
    def _energie(self):
        self.besoin("calculer_besoins", "verifier_ressource", "dimensionner_pompe", "dimensionner_solaire"); b, q, h = self.r["calculer_besoins"], self.debit(), D.HYBRIDE
        T = b["pointe_m3j"]/q
        if T > 24: raise ValueError("Même 24 h de pompage par jour ne couvrent pas le jour de pointe : il faut un second forage ou une autre ressource.")
        return self.r["dimensionner_pompe"]["P_totale_kW"]/h["rend_moteur"]/h["rend_variateur"], T, b["production_m3j"]/q, self.val("irradiation")

    def comparer_variantes_energie(self):
        """Solar, battery and generator mixes over the whole grid; the engineer decides afterwards."""
        P, T, Tm, H = self._energie(); self._g, self._c = energie.grille(P, T, Tm, H), {}; E = lambda c: energie.meilleur(self._g, c, P, Tm, H, self._c)
        n0 = self.r["dimensionner_solaire"]["modules"]; L = [("Champ du mémoire, sans batterie" if D.KPUERE else "Au fil du soleil, sans batterie", dict(modules=n0, batteries=0, part=energie.sans_batterie(P, n0*D.MODULE["Wc"]/1000, T, H)["part_solaire"], **energie.cout(P, n0, 0, Tm, H)))]
        L += [("Moins chère sans batterie", energie.meilleur([x for x in self._g if not x["batteries"]], 0, P, Tm, H, self._c)), ("Moins chère au total", E(0))] + [(f"Couverture d'au moins {c} %", E(c)) for c, _ in self.e["couverture_solaire_pct"]]
        self.r["comparer_variantes_energie"] = dict(P_electrique_kW=round(P, 2), heures_pointe=round(T, 1), energie_jour_pointe_kWh=round(P*T, 1), variantes=[dict(nom=n, modules=x["modules"], champ_kWc=round(x["modules"]*D.MODULE["Wc"]/1000, 2), batteries=x["batteries"],
            stockage_kWh=round(x["batteries"]*D.HYBRIDE["batterie_kWh"], 1), couverture_pointe_pct=round(100*x["part"]), **{k: x[k] for k in ("gasoil_L_an","heures_groupe_an","investissement","global_actualise")}) for n, x in L if x])
        return self.r["comparer_variantes_energie"]

    def dimensionner_hybride(self):
        self.besoin("comparer_variantes_energie"); cible = self.val("couverture_solaire_pct"); P, T, Tm, H = self._energie(); h = D.HYBRIDE
        x = energie.meilleur(self._g, cible, P, Tm, H, self._c)
        if x is None: raise ValueError("Aucune combinaison calculée n'atteint cette couverture : choisissez une valeur plus basse.")
        n, nb = x["modules"], x["batteries"]; kWc, kWh = n*D.MODULE["Wc"]/1000, nb*h["batterie_kWh"]; pj, q, cap = self.r["calculer_besoins"]["pointe_m3j"], self.debit(), self.val("volume_reservoir_m3")
        deb = energie.fenetre_pompage(T)[0]; vol = volume_reservoir(pj, q, T, deb); g = energie.groupe(P, h, self.val("groupe_declassement")); k, u = energie.onduleur(P, kWc)
        part = lambda H_, n_=n: round(100*(energie.simuler(P, n_*D.MODULE["Wc"]/1000, kWh, T, [H_]) if nb else energie.sans_batterie(P, n_*D.MODULE["Wc"]/1000, T, H_))["part_solaire"])
        couv = energie.simuler(P, kWc, kWh, T, [H*h["jour_couvert"]]) if nb else energie.sans_batterie(P, kWc, T, H*h["jour_couvert"])
        Ha = round(energie.angstrom(D.INSOLATION_AOUT_H, D.LATITUDE) if D.KPUERE else .875*H, 1); s, p_ = energie.chaines(n); cher = lambda **z: energie.cout(P, n, nb, Tm, H, **z)["global_actualise"]
        self.r["dimensionner_hybride"] = dict(couverture_demandee_pct=cible, modules=n, champ_kWc=round(kWc, 2), chaines=p_, modules_par_chaine=s, tension_chaine_V=round(s*D.MODULE["V"]), batteries=nb, stockage_kWh=round(kWh, 1), stockage_utile_kWh=round(kWh*h["profondeur"], 1),
            autonomie_batteries_h=round(kWh*h["profondeur"]*h["rend_onduleur"]*math.sqrt(h["rend_batterie"])/P, 1), onduleurs=k if nb else 0, onduleur_kW=u if nb else 0, P_electrique_kW=round(P, 2), couverture_pointe_pct=round(100*x["part"]), couverture_annuelle_pct=round(100*x["part_solaire_annuelle"]),
            debut_pompage_h=round(deb, 1), fin_pompage_h=round(deb+T, 1), volume_reservoir_requis_m3=round(vol, 1), reservoir_suffisant=vol <= cap, groupe_kVA=g["groupe_kVA"], groupe_charge_pct=g["taux_charge_pct"], groupe_direct_kVA=self.r.get("dimensionner_groupe", {}).get("groupe_kVA"),
            gasoil_L_an=x["gasoil_L_an"], heures_groupe_an=x["heures_groupe_an"], gasoil_L_jour_couvert=round(couv["groupe"]*h["gasoil_l_kWh"], 1), heures_groupe_jour_couvert=round(couv["heures_groupe"], 1), vie_batterie_ans=x["vie_batterie_ans"] if nb else None,
            investissement=x["investissement"], exploitation_an=x["exploitation_an"], global_actualise=x["global_actualise"], irradiation_prudente=Ha, couverture_irradiation_prudente_pct=part(Ha), global_gasoil_sans_subvention=cher(gasoil=D.GASOIL_SANS_SUBVENTION), global_batteries_plus_50=cher(prix_bat=1.5*h["prix_batterie"]))
        return self.r["dimensionner_hybride"]

    def estimer_cout(self):
        self.besoin("calculer_besoins","dimensionner_refoulement","dimensionner_solaire","dimensionner_hybride"); y = self.r["dimensionner_hybride"]
        base = D.COUT_FIXE + self.r["dimensionner_refoulement"]["cout_total_FCFA"]; ht = base + y["investissement"]
        ttc = ht*(1+D.TVA)
        self.r["estimer_cout"] = dict(HT=round(ht), TTC=round(ttc), TTC_sans_batterie=round((base+self.r["dimensionner_solaire"]["modules"]*D.MODULE["prix"])*(1+D.TVA)), energie_HT=y["investissement"], par_personne=round(ttc/self.r["calculer_besoins"]["desservie"]),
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
        """Démarrage direct, une pompe après l'autre : la plus grosse démarre pendant que les autres tournent."""
        self.besoin("verifier_ressource", "dimensionner_pompe"); m, po = D.MOTEUR_REF, self.r["dimensionner_pompe"]; M = []
        for x in [dict(nom="Forage 1", P_arbre_kW=po["P_arbre_kW"])]+po["autres"]:
            P = next((k for k in D.MOTEURS_kW if k >= 1.05*x["P_arbre_kW"]), None)
            if P is None: raise ValueError("Le moteur nécessaire dépasse la liste : revoir la hauteur ou le débit de pompage.")
            M.append(P)
        S1 = lambda P: math.sqrt(3)*.4*m["I"]*P/m["kW"]; marche = sum(map(S1, M)); gros = S1(max(M)); dem = marche-gros+gros*m["demarrage"]
        S = max(marche/.7, dem/self.val("groupe_surcharge"))/self.val("groupe_declassement")
        std = next((g for g in D.GROUPES_kVA if g >= S), None)
        h = max(0, self.r["verifier_ressource"]["heures_necessaires"] - self.val("heures_solaire"))
        gas = marche*m["cosphi"]*h*self.val("gasoil_l_kWh")
        self.r["dimensionner_groupe"] = dict(moteur_kW=M[0], moteurs_kW=M, S_marche_kVA=round(marche,1), S_demarrage_direct_kVA=round(dem,1), S_requise_kVA=round(S,1), groupe_kVA=std,
            heures_par_jour_pointe=round(h,1), gasoil_L_jour_pointe=round(gas,1), autonomie_cuve_1000L_jours=round(1000/gas) if gas else None,
            remarque="direct-on-line start; a soft starter or the pump inverter would allow a smaller set: ask the manufacturer")
        return self.r["dimensionner_groupe"]

    def verifier_conformite(self):
        self.besoin("calculer_besoins", "simuler_reseau"); self.r["verifier_conformite"] = conformite.controler(self); return self.r["verifier_conformite"]

    def produire_plans(self, dossier="plans"):
        self.besoin("verifier_chateau","dimensionner_fondations","dimensionner_groupe","dimensionner_hybride","simuler_reseau","dimensionner_refoulement")
        self.r["produire_plans"] = plans.produire(self, dossier); return self.r["produire_plans"]

    def alertes(self):
        """Compiled by code, so that no summary can hide a failure."""
        r, a = self.r, []; g = lambda n, k: r.get(n, {}).get(k)
        if g("verifier_ressource","suffisante") is False: a.append(f"RESSOURCE : {'les forages couvrent' if D.FORAGES else 'le forage couvre'} {g('verifier_ressource','couverture_pct')} % de la pointe ; il faudrait {g('verifier_ressource','heures_necessaires')} h de pompage par jour.")
        if g("dimensionner_refoulement","alerte"): a.append(f"REFOULEMENT : vitesse {g('dimensionner_refoulement','choix')['V_ms']} m/s, risque de dépôts.")
        a += [f"REFOULEMENT, {x['nom']} : vitesse {x['V_ms']} m/s, risque de dépôts." for x in g("dimensionner_refoulement","autres") or [] if x["V_ms"] < .5]
        if D.FORAGES: a.append(f"FORAGES : {len(D.FORAGES)+1} forages pompent en même temps ; vérifier par essai simultané qu'ils ne se gênent pas.")
        a += [f"FORAGE NON CONFIRMÉ : {x['nom']} ({x['debit']} m³/h) est une hypothèse, à remplacer par un forage réel." for x in D.FORAGES if "HYPOTH" in x.get("source","").upper()]
        if D.ALTITUDES_MNT: a.append(f"ALTITUDES : {D.ALTITUDES_MNT} altitudes lues sur un modèle de terrain par satellite, avec une erreur possible de plusieurs mètres ; levé topographique obligatoire avant exécution.")
        if g("dimensionner_pompe","avis") not in (None,"suitable"): a.append(f"POMPE : {D.POMPE['nom']} inadaptée à une HMT de {g('dimensionner_pompe','HMT_m')} m.")
        if "simuler_reseau" in r and r["simuler_reseau"]["marge_m"] < .5: a.append(f"RÉSEAU : pression de {g('simuler_reseau','P_min_m')} m au nœud {g('simuler_reseau','noeud_critique')}, aucune marge.")
        if g("dimensionner_reservoir","suffisant") is False: a.append(f"RÉSERVOIR : {g('dimensionner_reservoir','volume_retenu_m3')} m³ prévus, {g('dimensionner_reservoir','volume_theorique_m3')} m³ nécessaires en pompant dès 5 h. Agrandir la cuve, ou pomper plus longtemps à débit réduit.")
        if g("verifier_chateau","conforme") is False: a.append(f"STRUCTURE NON CONFORME : taux de travail {g('verifier_chateau','taux_max')} pour les poteaux ; épaisseur minimale trouvée : {g('verifier_chateau','epaisseur_mini_mm') or 'aucune dans la liste'} mm.")
        if g("dimensionner_fondations","B_retenu_m") is None and "dimensionner_fondations" in r: a.append("FONDATIONS : aucune semelle jusqu'à 5 m ne convient.")
        elif "dimensionner_fondations" in r and not g("dimensionner_fondations","semelle_2m_conforme"): D.KPUERE and a.append(f"FONDATIONS : la semelle de 2,00 m du dossier ne convient pas ; {g('dimensionner_fondations','B_retenu_m')} m requis.")
        if "dimensionner_groupe" in r: a.append(f"GROUPE : {g('dimensionner_groupe','groupe_kVA')} kVA en démarrage direct" + (f", {g('dimensionner_hybride','groupe_kVA')} kVA si la pompe démarre toujours par variateur" if "dimensionner_hybride" in r else "") + (f" ; le devis garde {D.GROUPE_DEVIS} kVA." if D.GROUPE_DEVIS else "."))
        if "dimensionner_hybride" in r:
            y = r["dimensionner_hybride"]
            if y["couverture_irradiation_prudente_pct"] < y["couverture_pointe_pct"]-2: a.append(f"SOLEIL : la couverture tombe de {y['couverture_pointe_pct']} à {y['couverture_irradiation_prudente_pct']} % si l'irradiation vaut {y['irradiation_prudente']} et non {self.val('irradiation')} kWh/m²/j.")
            if not y["reservoir_suffisant"]: a.append(f"RÉSERVOIR : l'horaire solaire demande {y['volume_reservoir_requis_m3']} m³.")
            if y["batteries"]: a.append("BATTERIES : prix, durée de vie et rendement sont des hypothèses ; un local ventilé et ombragé est nécessaire.")
        if "verifier_conformite" in r: a += [f"CONFORMITÉ : {x['exigence'].lower()} ; projet : {x['valeur']} ({conformite.TEXTES[x['texte']]['nom'].split('/')[0]})." for x in r["verifier_conformite"]["regles"] if x["statut"] == "NON CONFORME"]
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
              "dimensionner_reservoir","simuler_reseau","dimensionner_groupe","comparer_variantes_energie","dimensionner_hybride","estimer_cout",
              "verifier_chateau","dimensionner_fondations","verifier_conformite","produire_plans"]
    def manquants(self): return [r for r in self.REQUIS if r not in self.r]

    def rediger_note(self, chemin="note_de_calcul.md"):
        if self.manquants(): raise ValueError(f"Results missing: {self.manquants()}")
        t = ["# Note de calcul provisoire : AEPS de "+D.NOM,"","**Projet de note à vérifier et à signer par un ingénieur.** Les chiffres viennent des outils de calcul, pas du modèle de langage.","","## Alertes",""] + [f"- {x}" for x in self.alertes()] + ["","## Décisions de l'ingénieur",""]
        t += [f"- **{k}** = {d['valeur']} ({d['justification']})" for k,d in self.decisions.items()]
        for n in self.REQUIS:
            t += ["",f"## {n.replace('_',' ').capitalize()}","","| Grandeur | Valeur |","|---|---|"]
            for k,v in self.r[n].items():
                if k in ("options","reactions","variantes","regles","autres"): continue
                if isinstance(v, dict): v = ", ".join(f"{a} = {b}" for a,b in v.items())
                t.append(f"| {k} | {v} |")
        t += ["","## Conformité","","| Exigence | Projet | Statut | Texte |","|---|---|---|---|"]+[f"| {x['exigence']} | {x['valeur']} | {x['statut']} | {conformite.TEXTES[x['texte']]['nom']}, {x['article']} |" for x in self.r["verifier_conformite"]["regles"]]
        t += ["","## Points relevés dans le dossier",""]+[f"- {a}" for a in (self.audit or ["Contrôle non exécuté"])]
        t += ["","## Hors périmètre","","Jonction cône-virole, plateforme, boulons et ancrages, contreventement lui-même, armatures supérieures des semelles, poinçonnement, séisme, fatigue, tassements, réseau électrique, qualité de l'eau, profils en long."]
        open(chemin,"w",encoding="utf-8").write("\n".join(t)+"\n"); return {"fichier": chemin}

def volume_reservoir(pj, q, T, debut):
    """Volume utile (m³) par bilan minute par minute, pompage de T heures à partir de debut."""
    s = sum((b-a)*k for a,b,k in D.PROFIL); x, c = [0.], 0.
    for m in range(1440):
        t = m/60; k = next(k for a,b,k in D.PROFIL if a <= t < b)
        c += (q if debut <= t < debut+T else 0)/60 - pj*k/s/60; x.append(c)
    return max(x) - min(x)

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
