"""Rapport d'avant-projet en Word et en PDF.
Un seul contenu (liste de blocs), deux mises en page : les deux fichiers disent donc la même chose.
Tous les chiffres viennent des résultats des outils ; seul l'avis est rédigé, et ses nombres sont contrôlés."""
import datetime, os, re
import dossier_kpuere as D

BLEU, CLAIR, ROUGE, ROSE, GRIS, ENCRE = "0B4F6C", "E6F0F4", "A62B1F", "FBEAE7", "5B6770", "1E252B"
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
NB = "\u00a0"

def f(x, n=None):
    """Nombre au format français : 1 234,5"""
    if isinstance(x, bool): return "oui" if x else "non"
    if not isinstance(x, (int, float)): return str(x).replace("unstable", "instable")
    s = f"{x:,.{n}f}" if n is not None else (f"{x:,}" if isinstance(x, int) or x != int(x) else f"{int(x):,}")
    return s.replace(",", NB).replace(".", ",")

def nombres_inconnus(p, texte):
    """Nombres de l'avis qu'aucun outil, aucune donnée et aucune décision ne contient."""
    connus = set()
    def ajoute(o):
        if isinstance(o, bool): return
        if isinstance(o, (int, float)): connus.add(float(o))
        elif isinstance(o, str): connus.update(float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", o))
        elif isinstance(o, dict): [ajoute(v) for v in o.values()]
        elif isinstance(o, (list, tuple)): [ajoute(v) for v in o]
    ajoute({k: v for k, v in p.r.items() if k != "rapport"}); ajoute(p.decisions); ajoute(p.e); faux = []
    for t in re.findall(r"\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?", texte):
        n = re.sub(r"[ \u00a0\u202f]", "", t).replace(",", "."); dec = len(n.split(".")[1]) if "." in n else 0
        if not any(abs(round(k, dec) - float(n)) < 1e-9 for k in connus): faux.append(t)
    return faux

# ---------------------------------------------------------------- figures
def figures(p, dos):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from outils import epanet
    plt.rcParams.update({"font.family": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#5B6770"})
    import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    pj, q, T = p.r["calculer_besoins"]["pointe_m3j"], p.debit(), p.r["verifier_ressource"]["heures_necessaires"]
    s = sum((b-a)*k for a, b, k in D.PROFIL)
    fig, ax = plt.subplots(figsize=(6.7, 2.9))
    for i, (a, b, k) in enumerate(D.PROFIL): ax.bar(a, pj*k/s, b-a, align="edge", color="#8DB9CA", edgecolor="white", label=None if i else "Consommation du jour de pointe")
    fin = 5+T; ax.plot([0,5,5,min(fin,24),min(fin,24),24], [0,0,q,q,0,0], color="#A62B1F", lw=2, label=f"Pompage nécessaire : {f(q)} m³/h pendant {f(T)} h")
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1), ncol=2, frameon=False)
    ax.set(xlim=(0,24), ylim=(0, max(pj*3/s, q)*1.15), xlabel="Heure de la journée", ylabel="Débit (m³/h)"); ax.yaxis.set_major_formatter(lambda v_, _: f(round(v_, 1))); ax.set_xticks(range(0,25,3))
    fig.tight_layout(); a1 = os.path.join(dos, "fig_demande.png"); fig.savefig(a1, dpi=200); plt.close(fig)
    P, V = epanet(); bf = sorted((n for n in P if D.NOEUDS[n][1] > 0), key=P.get, reverse=True)
    fig, ax = plt.subplots(figsize=(6.7, max(2.6, .36*len(bf)+.6))); mini = p.val("pression_min_m")
    ax.barh(bf, [P[n] for n in bf], color=["#A62B1F" if P[n] < mini+.5 else "#0B4F6C" for n in bf], height=.62)
    for i, n in enumerate(bf): ax.text(P[n]+.2, i, f"{f(P[n],1)} m", va="center")
    ax.axvline(mini, color="#1E252B", lw=1, ls="--"); ax.text(mini+.15, len(bf)-.42, f"minimum {f(mini)} m", va="bottom", fontsize=9)
    ax.set(xlim=(0, max(P.values())*1.12), xlabel="Pression en heure de pointe (m d'eau)"); ax.set_xticks(range(0, int(max(P.values()))+3, 5)); fig.tight_layout(); a2 = os.path.join(dos, "fig_pressions.png"); fig.savefig(a2, dpi=200); plt.close(fig)
    return a1, a2, P, V

def figure_energie(p, dos):
    """Jour de pointe en régime établi : qui alimente la pompe, et état des batteries."""
    import matplotlib.pyplot as plt, energie
    y = p.r["dimensionner_hybride"]; Pe, T, _, H = p._energie(); c = energie.simuler(Pe, y["champ_kWc"], y["stockage_kWh"], T, [H], trace=True)["courbe"]
    t = [x[0] for x in c]; dem = [x[1] for x in c]; pv = [x[2] for x in c]; gr = [x[3] for x in c]; sol = [min(a, b) if not g else 0 for a, b, g in zip(dem, pv, gr)]; bat = [max(0, d-s-g) for d, s, g in zip(dem, sol, gr)]
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(6.7, 4.1), sharex=True, gridspec_kw={"height_ratios": [2.3, 1]})
    ax.stackplot(t, sol, bat, gr, step="post", colors=["#E3A72F","#0B4F6C","#A62B1F"], labels=["Soleil","Batteries","Groupe"]); ax.plot(t, pv, color="#5B6770", lw=1.5, ls="--", label="Production solaire disponible")
    ax.set(ylabel="Puissance (kW)", ylim=(0, max(pv+dem)*1.08)); ax.legend(loc="lower center", bbox_to_anchor=(.5, 1), ncol=4, frameon=False, fontsize=9)
    bx.plot(t, [x[4] for x in c], color="#0B4F6C", lw=2); bx.axhline(100*(1-D.HYBRIDE["profondeur"]), color="#A62B1F", lw=1, ls="--"); bx.text(.2, 100*(1-D.HYBRIDE["profondeur"])+4, "seuil de protection", fontsize=8.5, color="#A62B1F"); bx.set(ylim=(0,105), xlim=(0,24), ylabel="Charge (%)", xlabel="Heure solaire"); bx.set_xticks(range(0,25,3))
    fig.tight_layout(); a = os.path.join(dos, "fig_energie.png"); fig.savefig(a, dpi=200); plt.close(fig); return a

def rogner(src, dst, m=40):
    """Retire les marges blanches pour agrandir le dessin."""
    from PIL import Image, ImageChops
    i = Image.open(src).convert("RGB"); x = ImageChops.difference(i, Image.new("RGB", i.size, "white")).getbbox()
    i.crop((max(0,x[0]-m), max(0,x[1]-m), min(i.size[0],x[2]+m), min(i.size[1],x[3]+m))).save(dst); return dst

# ---------------------------------------------------------------- contenu
def contenu(p, avis, dos):
    r, v = p.r, p.val; b, w, rf, po, so, rs, nt, co, ch, fo, gr = (r[k] for k in ("calculer_besoins","verifier_ressource","dimensionner_refoulement","dimensionner_pompe","dimensionner_solaire","dimensionner_reservoir","simuler_reseau","estimer_cout","verifier_chateau","dimensionner_fondations","dimensionner_groupe")); hy, va = r["dimensionner_hybride"], r["comparer_variantes_energie"]
    c = rf["choix"]; FO = p.forages(); f1, f2, P, V = figures(p, dos); al = p.alertes(); B = []; add = lambda *x: B.append(x)
    dec = lambda k: f(p.decisions[k]["valeur"]) if k in p.decisions else f(v(k))
    ref_ok = ch["conforme"] and fo["B_retenu_m"] is not None
    # 1
    add("h1", "Synthèse")
    add("kpi", [(f(b["desservie"]), "personnes desservies en "+str(v("horizon"))), (f(b["pointe_m3j"],1)+" m³/j", "besoin du jour de pointe"), (f(w["couverture_pct"])+" %", "de la pointe couverte par "+("les forages" if len(FO) > 1 else "le forage")), (f(max([po["HMT_m"]]+[x["HMT_m"] for x in po["autres"]]),0)+" m", "hauteur manométrique totale"+(", la plus grande" if len(FO) > 1 else "")),
                (f(hy["champ_kWc"],1)+" kWc", f"champ solaire, {hy['couverture_pointe_pct']} % du pompage"), (f(hy["stockage_kWh"],1)+" kWh", f"batteries, avec un groupe de {hy['groupe_kVA']} kVA"), (f(co["TTC"]/1e6,1)+" M FCFA", "coût estimé TTC"), (f(ch["taux_max"]), "taux de travail des poteaux (limite 1,00)")])
    add("enc", "rouge", "Le projet n'est pas prêt pour l'exécution", [("La structure du château d'eau n'est pas conforme avec les hypothèses retenues. " if not ref_ok else "") + "Des données essentielles ne sont pas vérifiées sur le terrain. Ce rapport sert à décider des investigations à mener."])
    add("h2", "Avis technique"); add("p", avis)
    add("h2", "Points d'alerte"); add("bul", al)
    # 2
    add("h1", "Objet et données d'entrée")
    add("p", f"Ce rapport vérifie et redimensionne le système d'adduction d'eau potable simplifiée de {D.NOM} à l'horizon {v('horizon')}. Il couvre les besoins, le pompage, l'énergie, le stockage, la distribution, le château d'eau, les fondations, le coût des travaux et la conformité réglementaire.")
    lib = {"population_ref":("Population de référence","hab."),"annee_ref":("Année de référence",""),"horizon":("Horizon du projet",""),"taux":("Taux d'accroissement annuel",""),"taux_desserte":("Taux de desserte",""),"conso_l_hab_j":("Consommation spécifique","l/hab/j"),"coef_pertes":("Coefficient de pertes",""),"coef_pj":("Coefficient de pointe journalière",""),"coef_ph":("Coefficient de pointe horaire",""),"heures_pompage":("Durée de pompage prévue","h/j"),"niveau_dynamique_m":("Niveau dynamique du forage","m"),"cote_trop_plein_m":("Cote du trop-plein","m"),"irradiation":("Irradiation, mois défavorable","kWh/m²/j"),"sol_ELU_MPa":("Contrainte de sol à l'ELU","MPa")}
    val = lambda k: f"{f(v(k)*100,2 if k=='taux' else 0)} %" if k in ("taux","taux_desserte") else str(v(k)) if k in ("annee_ref","horizon") else f"{f(v(k))} {lib[k][1]}".strip()
    add("tab", "Données d'entrée et sources", ["Donnée","Valeur","Source dans le dossier"], [[lib[k][0], val(k), p.e[k][0][1]] for k in lib], [38,20,42])
    add("h2", "Contradictions tranchées par l'ingénieur")
    if not [k for k in p.decisions if k not in D.CHOIX]: add("p", "Aucune contradiction : chaque grandeur n'a qu'une valeur dans le dossier.")
    else: add("p", "Le dossier donne plusieurs valeurs pour les grandeurs suivantes. L'agent ne choisit jamais à la place de l'ingénieur : chaque décision est enregistrée avec sa justification.")
    if [k for k in p.decisions if k not in D.CHOIX]: add("tab", "Décisions de l'ingénieur", ["Grandeur","Valeurs du dossier","Retenu","Justification"], [[D.LIBELLES[k], " / ".join(f(x) for x,_ in p.e[k]), f"{dec(k)} {D.UNITES.get(k,'')}".strip(), d["justification"]] for k, d in p.decisions.items() if k not in D.CHOIX], [27,20,17,36])
    add("h2", "Anomalies relevées dans le dossier"); add("bul", [x for x in p.audit if not x.startswith("CONTRADICTION")] or ["Aucune anomalie détectée par les contrôles automatiques."])
    # 3
    add("h1", "Besoins en eau et ressource")
    n = v("horizon")-v("annee_ref")
    add("p", f"La population suit une loi géométrique : {f(v('population_ref'))} × (1 + {f(v('taux'))}) puissance {n}, soit {f(b['population'])} habitants en {v('horizon')}. Le besoin de production ajoute les pertes à la demande, puis la pointe journalière.")
    add("tab", f"Besoins en eau en {v('horizon')}", ["Grandeur","Valeur"], [["Population totale", f(b["population"])+" hab."],["Population desservie", f(b["desservie"])+" hab."],["Demande moyenne", f(b["demande_m3j"],1)+" m³/j"],["Besoin de production", f(b["production_m3j"],1)+" m³/j"],["Besoin du jour de pointe", f(b["pointe_m3j"],1)+" m³/j"],["Débit de pointe horaire", f(b["pointe_horaire_ls"],2)+" l/s"]], [62,38])
    add("p", f"Avec {f(p.debit())} m³/h pendant {f(v('heures_pompage'))} h, {'les '+str(len(FO))+' forages fournissent' if len(FO) > 1 else 'le forage fournit'} {f(w['volume_m3j'],1)} m³/j, soit {f(w['couverture_pct'])} % du jour de pointe." + ("" if w["suffisante"] else f" Il faudrait pomper {f(w['heures_necessaires'],1)} h par jour ou mobiliser une seconde ressource."))
    add("fig", f1, "Consommation horaire et pompage nécessaire le jour de pointe", 16)
    # 4
    add("h1", "Refoulement et pompage")
    add("p", f"{len(rf['options'])} diamètres sont comparés pour {'le forage 1, avec ' if len(FO) > 1 else ''}{dec('longueur_refoul_m')} m de conduite, avec la formule de Hazen-Williams (C = {f(v('hazen_williams'))}) et une majoration de {f(v('coef_singulieres'))} pour les pertes singulières. Règle de choix : le plus petit diamètre dont la perte unitaire reste sous 5 m/km et la pression maximale sous 16 bars.")
    add("tab", "Comparaison des diamètres de refoulement", ["Conduite PVC PN16","Vitesse (m/s)","Perte (m/km)","Perte totale (m)","Pression max. (bar)","Coût HT (M FCFA)"], [[f"DE {o['DE']}"+(" (retenu)" if o is c or o["DE"]==c["DE"] else ""), f(o["V_ms"],2), f(o["J_m_km"],2), f(o["pertes_m"],1), f(o["P_max_bar"],1), f(o["cout_FCFA"]/1e6,1)] for o in rf["options"]], [24,15,15,15,16,15])
    if rf["alerte"]: add("p", f"La vitesse de {f(c['V_ms'],2)} m/s est inférieure au repère de 0,5 m/s. Des purges régulières sont à prévoir, ou un autre diamètre est à justifier.")
    add("p", f"La hauteur géométrique vaut {f(po['H_geo_m'],2)} m et la hauteur manométrique totale {f(po['HMT_m'],1)} m. La puissance à l'arbre est de {f(po['P_arbre_kW'],2)} kW, d'où un moteur normalisé de {f(gr['moteur_kW'],1)} kW.")
    if not D.POMPE: add("p", "Aucune pompe n'est proposée dans le dossier : le modèle reste à choisir dans un catalogue, au point de fonctionnement ci-dessus.")
    else: add("p", f"La pompe {D.POMPE['nom']} du dossier donne {f(po['H_pompe_m'])} m à ce débit. " + {"suitable":"Elle convient au point de fonctionnement calculé.","head too low":"Sa hauteur est insuffisante : un modèle plus puissant est à choisir."}.get(po["avis"], f"Elle est très surdimensionnée : un modèle plus petit est à choisir dans le catalogue, avec environ {po['etages_indicatifs']} étages à titre indicatif."))
    if len(FO) > 1:
        cs, ps = [c]+rf["autres"], [dict(HMT_m=po["HMT_m"], P_arbre_kW=po["P_arbre_kW"])]+po["autres"]
        add("p", f"Les {len(FO)} forages pompent en même temps. Chacun a sa pompe et sa propre conduite jusqu'à la cuve. La même règle de choix s'applique à chaque conduite. Un essai de pompage simultané doit vérifier que les forages ne se gênent pas.")
        add("tab", "Forages, conduites et pompes", ["Forage","Débit (m³/h)","Altitude (m)","Niveau dyn. (m)","Conduite","HMT (m)","Moteur (kW)"], [[x["nom"], f(x["debit"]), f(x["cote"],2), f(x["niveau"],2), f"DE {k_['DE']}, {f(x['longueur'])} m", f(q_["HMT_m"],1), f(m_)] for x, k_, q_, m_ in zip(FO, cs, ps, gr["moteurs_kW"])], [15,13,14,14,21,11,12])
        add("bul", [f"{x['nom']}{' ('+x['lieu']+')' if x.get('lieu') else ''} : {x['source']}" for x in FO[1:]])
    # 5
    add("h1", "Alimentation en énergie")
    h = D.HYBRIDE; sb = hy["batteries"] == 0; M = lambda x: f(x/1e6, 1)
    add("p", f"{'Les pompes appellent' if len(FO) > 1 else 'La pompe appelle'} {f(hy['P_electrique_kW'],2)} kW. {'Les forages plafonnent' if len(FO) > 1 else 'Le forage plafonne'} le débit : le soleil de midi ne permet pas de pomper plus vite. Pomper {f(va['heures_pointe'],1)} h le jour de pointe demande {f(va['energie_jour_pointe_kWh'],1)} kWh" + (" et dépasse la durée utile d'ensoleillement." if va['heures_pointe'] > 8 else ", concentrés autour de midi.") + f" L'énergie vient donc du soleil, puis des batteries, puis du groupe.")
    add("h2", "Comparaison des variantes")
    add("tab", "Variantes solaire, batteries et groupe", ["Variante","Champ (kWc)","Batteries (kWh)","Pointe couverte (%)","Gasoil (l/an)","Investis. (M FCFA)","Coût global (M FCFA)"], [[x["nom"].replace(" %", NB+"%"), f(x["champ_kWc"],2), f(x["stockage_kWh"],1), f(x["couverture_pointe_pct"]), f(x["gasoil_L_an"]), M(x["investissement"]), M(x["global_actualise"])] for x in va["variantes"]], [28,11,13,13,11,12,12])
    add("p", f"L'investissement compte les modules, les batteries et l'onduleur, hors taxes. Le groupe, commun à toutes les variantes, n'y figure pas. Le coût global ajoute {h['duree_ans']} ans de gasoil, d'entretien du groupe et de remplacement des batteries. La consommation suppose la demande moyenne de {v('horizon')} dès la première année.")
    add("h2", "Solution retenue"); d_ = p.decisions["couverture_solaire_pct"]
    add("p", f"L'ingénieur demande une couverture d'au moins {f(d_['valeur'],0)} % le jour de pointe. Justification : {d_['justification']}. L'agent retient la combinaison la moins chère qui respecte ce choix.")
    add("tab", "Équipements retenus", ["Équipement","Valeur"], [["Champ solaire", f"{hy['modules']} modules de {D.MODULE['Wc']} Wc, soit {f(hy['champ_kWc'],2)} kWc"],["Câblage", f"{hy['chaines']} chaîne{'s' if hy['chaines']>1 else ''} de {hy['modules_par_chaine']} modules, {hy['tension_chaine_V']} V"],["Batteries LiFePO4", "aucune" if sb else f"{hy['batteries']} x {f(h['batterie_kWh'])} kWh, soit {f(hy['stockage_kWh'],1)} kWh dont {f(hy['stockage_utile_kWh'],1)} utiles"],["Autonomie sur batteries seules", f(hy["autonomie_batteries_h"],1)+" h de pompage"],["Onduleur hybride", "aucun" if sb else f"{hy['onduleurs']} x {hy['onduleur_kW']} kW, triphasé 400 V"],["Groupe électrogène", f"{hy['groupe_kVA']} kVA avec variateur, chargé à {hy['groupe_charge_pct']} %"],["Pompage le jour de pointe", f"de {f(hy['debut_pompage_h'],1)} h à {f(hy['fin_pompage_h'],1)} h, heure solaire"],["Part solaire sur l'année", f"{hy['couverture_annuelle_pct']} %"],["Gasoil et marche du groupe", f"{f(hy['gasoil_L_an'])} l et {f(hy['heures_groupe_an'])} h par an"],["Jour couvert, demande de pointe", f"{f(hy['heures_groupe_jour_couvert'],1)} h de groupe, {f(hy['gasoil_L_jour_couvert'],1)} l"]], [40,60])
    if not sb: add("fig", figure_energie(p, dos), "Exemple de journée de pointe : alimentation de la pompe et charge des batteries", 16)
    add("p", f"Le démarrage par variateur est obligatoire : en démarrage direct, le pompage appelle {f(gr['S_demarrage_direct_kVA'],1)} kVA, ce que l'onduleur ne peut pas fournir, et le groupe devrait passer à {f(gr['groupe_kVA'])} kVA. L'horaire centré sur midi demande {f(hy['volume_reservoir_requis_m3'],1)} m³ de réservoir pour {f(rs['volume_retenu_m3'])} m³ prévus.")
    add("h2", "Sensibilité et hypothèses")
    add("tab", "Sensibilité de la solution retenue", ["Hypothèse modifiée","Effet"], [[f"Irradiation de {f(hy['irradiation_prudente'],1)} au lieu de {f(v('irradiation'),1)} kWh/m²/j", f"Couverture de pointe : {hy['couverture_irradiation_prudente_pct']} % au lieu de {hy['couverture_pointe_pct']} %"],["Gasoil sans subvention, 1 050 FCFA/l", f"Coût global : {M(hy['global_gasoil_sans_subvention'])} au lieu de {M(hy['global_actualise'])} M FCFA"],["Batteries 50 % plus chères", f"Coût global : {M(hy['global_batteries_plus_50'])} au lieu de {M(hy['global_actualise'])} M FCFA"]], [50,50])
    px = {"HYBRIDE": f(h["prix_batterie"],0)+" FCFA", "ONDULEUR": f(h["prix_onduleur_kW"],0)+" FCFA/kW"}
    add("tab", "Hypothèses de l'étude énergie", ["Donnée","Valeur","Origine"], [[a, px.get(b_, b_), c_] for a, b_, c_ in D.SOURCES_ENERGIE], [30,22,48])
    # 6
    add("h1", "Stockage et distribution")
    add("p", f"Le volume théorique, calculé par bilan horaire, est de {f(rs['volume_theorique_m3'],1)} m³. Il suppose {f(w['heures_necessaires'],1)} h de pompage par jour à partir de 5 h. Le réservoir de {f(rs['volume_retenu_m3'])} m³ " + ("est suffisant sous cette condition." if rs["suffisant"] else "est insuffisant."))
    add("p", f"Le réseau de {f(round(sum(t[3] for t in D.TUYAUX)))} m alimente {sum(q_>0 for _,q_ in D.NOEUDS.values())} bornes-fontaines, pour {f(round(sum(q_ for _,q_ in D.NOEUDS.values()),2))} l/s au total. Le calcul EPANET donne des pressions de {f(nt['P_min_m'],1)} à {f(nt['P_max_m'],1)} m et des vitesses de {f(nt['V_min'],2)} à {f(nt['V_max'],2)} m/s. Le point critique est {nt['noeud_critique']}, " + ("sans marge sur le minimum." if nt["marge_m"] < .5 else f"avec {f(nt['marge_m'],1)} m de marge."))
    add("fig", f2, "Pressions aux bornes-fontaines en heure de pointe", 16)
    # 7
    add("h1", "Château d'eau et fondations")
    cv = v("contreventement") == "oui"
    add("p", f"Le château d'eau contient {f(ch['volume_utile_m3'],2)} m³ jusqu'au trop-plein, à {f(D.CHATEAU['sous_cuve'])} m sous cuve, sur trois poteaux de {ch['poteau'].replace('.',',')}. La tour est supposée " + ("contreventée. Le contreventement lui-même reste à dimensionner." if cv else "sans contreventement : chaque poteau travaille alors en console."))
    add("tab", "Vérification des poteaux, flambement et flexion combinés", ["Combinaison","Effort normal (kN)","Moment (kN.m)","Taux de travail"], [[x[0].replace(".",",").replace("G+","G + ").replace("Q+","Q + "), f(x[1],1), f(x[2],1), f(x[3])] for x in ch["verifications"]], [40,20,20,20])
    if ch["conforme"]: add("enc", "bleu", f"Poteaux vérifiés sous hypothèses : taux maximal {f(ch['taux_max'])}", ["Ce résultat dépend du contreventement, de l'épaisseur et de la pression de vent retenus au chapitre 2."])
    else: add("enc", "rouge", f"Structure non conforme : taux maximal {f(ch['taux_max'])} pour une limite de 1,00", ["Ne pas construire en l'état. " + (f"Épaisseur minimale trouvée : {f(ch['epaisseur_mini_mm'])} mm, à confirmer par un calcul complet." if ch["epaisseur_mini_mm"] else "Aucune épaisseur de la liste ne convient.")])
    add("p", f"La virole demande {f(ch['virole_requise_mm'],2)} mm selon la méthode API 650 ; {f(ch['virole_prevue_mm'])} mm sont prévus.")
    if fo["B_retenu_m"]:
        mot = {"uplift":"soulèvement","overturning":"renversement","soil pressure":"dépassement de la portance","sliding":"glissement"}.get(fo["motif_2m"])
        add("p", ("" if not D.KPUERE else "La semelle de 2,00 m du dossier convient. " if fo["semelle_2m_conforme"] else f"La semelle de 2,00 m du dossier ne convient pas : {mot}. ") + f"La semelle retenue mesure {f(fo['B_retenu_m'],2)} m de côté et {f(fo['h_m'],2)} m d'épaisseur, avec {fo['ferraillage']}. La contrainte au sol atteint {f(fo['contrainte_sol_kPa'])} kPa pour {f(fo['sol_ELU_kPa'],0)} kPa supposés. Aucune étude géotechnique ne confirme cette portance.")
    else: add("p", "Aucune semelle jusqu'à 5 m de côté ne convient.")
    add("p", "Bases de calcul : coefficients de l'EN 1990, courbe de flambement c de l'EN 1993-1-1, coefficient de forme du vent pris à 1,0. Il s'agit d'un prédimensionnement.")
    # 8
    add("h1", "Estimation du coût")
    li = [[n_, f(x)] for n_, x in D.POSTES] + [[f"Refoulement PVC DE {c['DE']}, {dec('longueur_refoul_m')} m", f(round(c["cout_FCFA"]))]]+[[f"Refoulement {x['nom'].lower()}, PVC DE {x['DE']}, {f(y['longueur'])} m", f(round(x["cout_FCFA"]))] for x, y in zip(rf["autres"], FO[1:])]+[[f"Modules solaires et supports, {hy['modules']} unités", f(hy["modules"]*D.MODULE["prix"])]]+([[f"Batteries, {hy['batteries']} unités de {f(D.HYBRIDE['batterie_kWh'])} kWh", f(round(hy["batteries"]*D.HYBRIDE["prix_batterie"]))],[f"Onduleur hybride, {hy['onduleurs']} x {hy['onduleur_kW']} kW", f(round(hy["onduleurs"]*hy["onduleur_kW"]*D.HYBRIDE["prix_onduleur_kW"]))]] if hy["batteries"] else [])+[["Total hors taxes", f(co["HT"])],["TVA 18 %", f(co["TTC"]-co["HT"])],["Total toutes taxes comprises", f(co["TTC"])]]
    add("tab", "Estimation par poste (FCFA)", ["Poste","Montant"], li, [66,34], 3)
    add("p", f"Le coût représente {f(co['par_personne'])} FCFA par personne desservie. {"Les prix unitaires sont ceux de l'étude initiale." if D.KPUERE else "Les montants des postes sont ceux saisis dans le formulaire."} Le refoulement et les modules sont recalculés ; la pompe, le groupe, le château d'eau et les fondations gardent leur montant de départ. Les prix des batteries et de l'onduleur sont des hypothèses. Avec un champ au fil du soleil et sans batterie, le total serait de {f(co['TTC_sans_batterie'])} FCFA TTC, mais le groupe fournirait {100-va['variantes'][0]['couverture_pointe_pct']} % du pompage de pointe.")
    # conformité
    import conformite as K; cf = r["verifier_conformite"]; add("h1", "Conformité réglementaire")
    add("enc", "rouge" if cf["non_conformes"] else "bleu", f"{cf['non_conformes']} non-conformité{'s' if cf['non_conformes']>1 else ''}, {cf['limites']} valeur{'s' if cf['limites']>1 else ''} limite{'s' if cf['limites']>1 else ''}, {cf['a_verifier']} point{'s' if cf['a_verifier']>1 else ''} à vérifier", ["Contrôle d'aide à l'ingénieur. Il ne remplace ni l'avis de l'administration, ni la lecture des textes en vigueur."])
    add("tab", "Contrôle des exigences", ["Exigence","Projet","Statut","Référence"], [[x["exigence"], x["valeur"], x["statut"], K.TEXTES[x["texte"]]["nom"].split("/")[0].replace(" (numéro à compléter)","")+", "+x["article"]] for x in cf["regles"]], [29,24,20,27])
    su = [f"{x['id']} : {x['exigence'].lower()}. {x['suite']}" for x in cf["regles"] if x["suite"] and x["id"] != "C7"]
    if su: add("h2", "Suites à donner"); add("bul", su)
    add("h2", "Textes utilisés"); add("tab", "Textes et état de lecture", ["Texte","Objet","Lecture par l'agent"], [[t["nom"], t["objet"], t["etat"]] for k_, t in K.TEXTES.items()], [38,34,28])
    # 9
    add("h1", "Recommandations et limites")
    rec = [["1","Réaliser un essai de pompage longue durée","Débit et niveau dynamique"],["1","Niveler le forage et lever le tracé du refoulement","Cote, longueur, hauteur de pompage"],["1","Réaliser une étude géotechnique au droit du château d'eau","Portance, dimensions des semelles"],["1","Faire dimensionner la tour et son contreventement par un ingénieur structure","Sécurité de l'ouvrage"]]
    if cf["non_conformes"]: rec.insert(0, ["1","Corriger les non-conformités du chapitre 9, puis relancer le calcul","Approbation du projet"])
    if not w["suffisante"]: rec.append(["1","Décider : pomper plus longtemps ou trouver une seconde ressource","Satisfaction des besoins"])
    if po["avis"] != "suitable": rec.append(["2","Choisir une autre pompe dans le catalogue","Énergie et durée de vie"])
    rec.append(["2","Demander des devis pour les batteries, l'onduleur et le groupe, et mesurer ou télécharger l'irradiation mensuelle du site","Taille du champ, coût de l'énergie"])
    rec += [*([["2","Relever la cuve ou augmenter un diamètre pour créer une marge de pression","Service au nœud "+nt["noeud_critique"]]] if nt["marge_m"] < .5 else []),["2","Actualiser les prix unitaires","Fiabilité du budget"],["1","Faire analyser l'eau du forage avant de poursuivre","Potabilité"]]
    rec.sort(key=lambda x: x[0])
    add("tab", "Actions à mener, par ordre de priorité", ["Priorité","Action","Ce qu'elle sécurise"], rec, [12,54,34])
    add("h2", "Ce que ce rapport ne couvre pas"); add("p", "Barres de contreventement, jonction entre cône et virole, plateforme, boulons et ancrages, armatures supérieures des semelles, poinçonnement, tassements, séisme, réseau électrique, qualité de l'eau et profils en long.")
    add("h2", "Validation"); add("tab", None, ["Rôle","Nom","Date et signature"], [["Établi par", D.RAPPORT["auteur"], ""],["Vérifié par", D.RAPPORT["verificateur"], ""]], [24,38,38])
    # annexes
    if D.ETAPES and D.ETAPES["resume"]:
        z, q0 = D.ETAPES["resume"], D.ETAPES["etapes"]; add("h1", "Annexe A : étapes du dimensionnement")
        add("p", "Cette note part des données de base et montre chaque calcul. L'étude la vérifie ensuite avec EPANET et avec les décisions de l'ingénieur.")
        cmp_ = [("Jour de pointe (m³/j)", z["pointe"], round(b["pointe_m3j"],1)), ("Pompage le jour de pointe (h)", z["heures"], w["heures_necessaires"]), ("Réservoir (m³)", z["volume"], rs["volume_retenu_m3"]), ("Hauteur sous cuve (m)", z["sous_cuve"], D.CHATEAU["sous_cuve"]), ("Hauteur manométrique (m)", z["hmt"], max([po["HMT_m"]]+[x["HMT_m"] for x in po["autres"]])), ("Bornes-fontaines", z["bornes"], sum(q_ > 0 for _, q_ in D.NOEUDS.values())), ("Conduites de distribution (m)", z["conduites"], round(sum(t[3] for t in D.TUYAUX)))]
        add("tab", "Dimensionnement et étude finale", ["Grandeur","Dimensionnement","Étude finale","Écart"], [[n_, f(a), f(e), "aucun" if abs(a-e) <= .01*max(abs(e),1) else f"{'+' if e > a else ''}{f(100*(e-a)/a,0)} %"] for n_, a, e in cmp_], [40,22,20,18])
        for i_, x in enumerate(q0, 1):
            add("h2", x["titre"]+(f" ({x['statut'].lower()})" if x["statut"] else "")); add("tab", f"Étape {i_}, {x['titre'][0].lower()+x['titre'][1:]}", ["Grandeur","Calcul","Résultat"], [list(l) for l in x["lignes"]], [33,42,25])
            if x["note"] and "vous demandera" not in x["note"]: add("p", x["note"])
        LA, LB = "B", "C"
    else: LA, LB = "A", "B"
    add("h1", f"Annexe {LA} : résultats du réseau")
    add("tab", "Pressions aux nœuds en heure de pointe", ["Nœud","Altitude (m)","Demande (l/s)","Pression (m)"], [[k, f(z,2), f(q_,1) if q_ else "0", f(P[k],2)] for k,(z,q_) in D.NOEUDS.items()], [25,25,25,25])
    add("tab", "Vitesses dans les conduites", ["Conduite","Entre","Longueur (m)","Diamètre intérieur (mm)","Vitesse (m/s)"], [[t, f"{a} et {b_}", f(L,2), f(d,1), f(V[t],2)] for t,a,b_,L,d in D.TUYAUX], [18,24,19,21,18])
    add("paysage",); add("h1", f"Annexe {LB} : plans provisoires")
    pl = r["produire_plans"]["dossier"]
    for i, (n_, t) in enumerate((("01_chateau","Château d'eau : élévation et plan"),("02_semelle","Semelle isolée : coupe et vue en plan"),("03_reseau","Réseau de distribution"),("04_synoptique","Schéma synoptique"))): add("plan", rogner(os.path.join(pl, n_+".png"), os.path.join(dos, n_+".png")), t)
    return B

def date(): d = datetime.date.today(); return f"{d.day}{'er' if d.day == 1 else ''} {MOIS[d.month-1]} {d.year}"
GARDE = [("Maître d'ouvrage","maitre_ouvrage"),("Bureau d'études","bureau"),("Établi par","auteur"),("Vérifié par","verificateur"),("Référence","reference"),("Indice","indice")]
MENTION = "DOCUMENT PROVISOIRE : NE PAS UTILISER POUR L'EXÉCUTION"

def produire(p, avis, base="rapport_avant_projet"):
    dos = "rapport_figures"; os.makedirs(dos, exist_ok=True); B = contenu(p, avis, dos); num = numeroter(B)
    for ext, fn in (("docx", word), ("pdf", pdf)):
        try: fn(num, f"{base}.{ext}")
        except PermissionError: raise ValueError(f"{base}.{ext} is open in another program. Close it, then call rediger_rapport again.") from None
    return {"fichiers": [base+".docx", base+".pdf"], "statut": "provisional, to be checked and signed"}

def numeroter(B):
    out, h, h2, t, g = [], 0, 0, 0, 0
    for x in B:
        if x[0] == "h1": h2 = 0; ann = x[1].startswith("Annexe"); h += not ann; pre = x[1][7] if ann else str(h); x = ("h1", x[1] if ann else f"{h}. {x[1]}")
        elif x[0] == "h2": h2 += 1; x = ("h2", f"{pre}.{h2} {x[1]}")
        elif x[0] == "tab" and x[1]: t += 1; x = ("tab", f"Tableau {t} : {x[1]}", *x[2:])
        elif x[0] in ("fig","plan"): g += 1; x = (x[0], x[1], f"Figure {g} : {x[2]}", *x[3:])
        out.append(x)
    return out
droite = lambda lignes, j: j > 0 and all(re.fullmatch(r"[\d\s\u00a0.,-]*(?: ?(?:%|m³/j|l/s|hab\.|instable))?", str(l[j])) for l in lignes) and any(l[j] for l in lignes)

NOUVELLE_PAGE = ("1. ", "2. ", "3. ", "Annexe")

# ---------------------------------------------------------------- Word
def word(B, chemin):
    from docx import Document
    from docx.enum.section import WD_ORIENT, WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
    from docx.oxml import OxmlElement as OE
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
    d = Document(); C = RGBColor.from_string; S = d.styles; R = D.RAPPORT
    d.core_properties.title = f"{R['sous_titre']} : {R['titre']}"; d.core_properties.author = "" if R["bureau"] == "À compléter" else R["bureau"]; d.core_properties.language = "fr-FR"
    def sty(n, t, c, g=False, av=0, ap=6, **k):
        s = S[n]; s.font.name = "Arial"; s.font.size = Pt(t); s.font.color.rgb = C(c); s.font.bold = g; s.font.italic = False
        rf = s.element.get_or_add_rPr().get_or_add_rFonts(); [rf.set(qn(f"w:{a}"), "Arial") for a in ("ascii","hAnsi","cs","eastAsia")]; [rf.attrib.pop(qn(f"w:{a}"), None) for a in ("asciiTheme","hAnsiTheme","cstheme","eastAsiaTheme")]
        s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(av), Pt(ap); s.paragraph_format.keep_with_next = k.get("suivi", False); return s
    sty("Normal", 10.5, ENCRE, ap=8).paragraph_format.line_spacing = 1.2; lg = OE("w:lang"); lg.set(qn("w:val"), "fr-FR"); S["Normal"].element.rPr.append(lg)
    sty("Heading 1", 19, BLEU, True, 22, 10, suivi=True); sty("Heading 2", 13, BLEU, True, 14, 6, suivi=True); sty("Caption", 9.5, GRIS, True, 8, 4, suivi=True); sty("List Bullet", 10.5, ENCRE, ap=4)
    sec = d.sections[0]; sec.page_width, sec.page_height = Cm(21), Cm(29.7); sec.left_margin = sec.right_margin = Cm(2.2); sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.2); sec.different_first_page_header_footer = True
    def fond(cel, c): e = OE("w:shd"); e.set(qn("w:val"),"clear"); e.set(qn("w:color"),"auto"); e.set(qn("w:fill"),c); cel._tc.get_or_add_tcPr().append(e)
    def champ(par, code, defaut="1"):
        for ty, tx in (("begin",0),(None,code),("separate",0),("t",defaut),("end",0)):
            ru = par.add_run()
            if ty in ("begin","separate","end"): e = OE("w:fldChar"); e.set(qn("w:fldCharType"), ty); ru._r.append(e)
            elif ty == "t":
                for i, l in enumerate([tx] if isinstance(tx, str) else tx): i and ru.add_break(); ru.add_text(l)
            else: e = OE("w:instrText"); e.set(qn("xml:space"),"preserve"); e.text = tx; ru._r.append(e)
    def bord(tbl, c, dedans=True):
        pr = tbl._tbl.tblPr; e = OE("w:tblBorders")
        for n in ("top","bottom")+(("insideH",) if dedans else ()): x = OE(f"w:{n}"); [x.set(qn(f"w:{a}"), z) for a, z in (("val","single"),("sz","4"),("space","0"),("color",c))]; e.append(x)
        m = OE("w:tblCellMar")
        for n, z in (("top","60"),("left","100"),("bottom","60"),("right","100")): x = OE(f"w:{n}"); x.set(qn("w:w"),z); x.set(qn("w:type"),"dxa"); m.append(x)
        for x, av in ((e, "w:tblLayout"), (m, "w:tblLook")):
            y = pr.find(qn(av)); y.addprevious(x) if y is not None else pr.append(x)
    def cellule(cel, t, t_=9.5, c=ENCRE, g=False, a=None):
        q = cel.paragraphs[0]; q.paragraph_format.space_after = Pt(0); q.paragraph_format.line_spacing = 1.05
        if a: q.alignment = a
        ru = q.add_run(str(t)); ru.font.size = Pt(t_); ru.font.color.rgb = C(c); ru.bold = g; return q
    def table(nl, larg, total=16.6):
        t = d.add_table(nl, len(larg)); t.autofit = False; t.alignment = WD_TABLE_ALIGNMENT.CENTER; so = sum(larg)
        for j, l in enumerate(larg):
            t.columns[j].width = Cm(total*l/so)
            for ce in t.columns[j].cells: ce.width = Cm(total*l/so)
        for ro in t.rows: e = OE("w:cantSplit"); ro._tr.get_or_add_trPr().append(e)
        return t
    def apres(pt=8): q = d.add_paragraph(); q.paragraph_format.space_after = Pt(0); q.paragraph_format.line_spacing = Pt(pt)
    # garde
    if R["logo"] and os.path.exists(R["logo"]): d.add_picture(R["logo"], height=Cm(2.2)); esp = 40
    else: esp = 100
    q = d.add_paragraph(); q.paragraph_format.space_before = Pt(esp); ru = q.add_run(R["sous_titre"]); ru.font.size = Pt(15); ru.font.color.rgb = C(GRIS)
    q = d.add_paragraph(); q.paragraph_format.line_spacing = 1.05; q.paragraph_format.space_after = Pt(14); ru = q.add_run(R["titre"]); ru.font.size = Pt(31); ru.bold = True; ru.font.color.rgb = C(BLEU)
    d.add_paragraph(R["lieu"]); t = table(1, [1]); fond(t.cell(0,0), ROSE); q = cellule(t.cell(0,0), MENTION, 10.5, ROUGE, True); q.paragraph_format.space_before = q.paragraph_format.space_after = Pt(7)
    apres(110); t = table(len(GARDE)+1, [35,65]); bord(t, "C9D6DC")
    for i, (l, k) in enumerate(GARDE+[("Date",None)]): cellule(t.cell(i,0), l, 10, GRIS); cellule(t.cell(i,1), R[k] if k else date(), 10, ENCRE, True)
    # sommaire
    q = d.add_paragraph(); q.paragraph_format.page_break_before = True; q.paragraph_format.space_after = Pt(12); ru = q.add_run("Sommaire"); ru.font.size = Pt(19); ru.bold = True; ru.font.color.rgb = C(BLEU)
    q = d.add_paragraph(); champ(q, 'TOC \\o "1-2" \\h \\z \\u', [x[1] for x in B if x[0] in ("h1","h2")])
    u = OE("w:updateFields"); u.set(qn("w:val"),"true"); st = d.settings.element
    y = next((e for e in st if e.tag in [qn("w:"+n) for n in ("hdrShapeDefaults","footnotePr","endnotePr","compat")]), None); y.addprevious(u) if y is not None else st.append(u)
    z = st.find(qn("w:zoom")); z is not None and z.set(qn("w:percent"), "100")
    [S[n].paragraph_format.tab_stops.clear_all() for n in ("Header","Footer")]
    def pied(s, larg):
        s.header.is_linked_to_previous = s.footer.is_linked_to_previous = False
        h = s.header.paragraphs[0]; h.text = ""; h.paragraph_format.tab_stops.clear_all(); h.paragraph_format.tab_stops.add_tab_stop(Cm(larg), 2)
        for x, c in ((R["titre"]+"\t", GRIS), ("Document provisoire", ROUGE)): ru = h.add_run(x); ru.font.size = Pt(8.5); ru.font.color.rgb = C(c)
        g = s.footer.paragraphs[0]; g.text = ""; g.paragraph_format.tab_stops.clear_all(); g.paragraph_format.tab_stops.add_tab_stop(Cm(larg), 2); g.add_run(f"{R['sous_titre']}, indice {R['indice']}\tPage "); champ(g, "PAGE"); g.add_run(" sur "); champ(g, "NUMPAGES")
        for ru in g.runs: ru.font.size = Pt(8.5); ru.font.color.rgb = C(GRIS)
    pied(sec, 16.6); prem = False
    for x in B:
        k = x[0]
        if k in ("h1","h2"): q = d.add_heading(x[1], int(k[1])); q.paragraph_format.page_break_before = k == "h1" and x[1].startswith(NOUVELLE_PAGE) and not prem; prem = False
        elif k == "p": d.add_paragraph(x[1])
        elif k == "bul": [d.add_paragraph(i, style="List Bullet") for i in x[1]]
        elif k == "kpi":
            t = table(2, [1]*4); bord(t, "FFFFFF")
            for i, (a, l) in enumerate(x[1]):
                ce = t.cell(i//4, i%4); fond(ce, CLAIR); cellule(ce, a, 15, BLEU, True).paragraph_format.space_before = Pt(4); q = ce.add_paragraph(); q.paragraph_format.space_after = Pt(5); q.paragraph_format.line_spacing = 1; ru = q.add_run(l); ru.font.size = Pt(8.5); ru.font.color.rgb = C(GRIS)
            apres()
        elif k == "enc":
            t = table(1, [1]); c1, c2 = (ROUGE, ROSE) if x[1] == "rouge" else (BLEU, CLAIR); ce = t.cell(0,0); fond(ce, c2); cellule(ce, x[2], 11.5, c1, True).paragraph_format.space_before = Pt(6)
            for l in x[3]: q = ce.add_paragraph(l); q.paragraph_format.space_before = Pt(3); q.paragraph_format.space_after = Pt(6)
            apres()
        elif k == "tab":
            _, ti, en, li, la = x[:5]; gras = x[5] if len(x) > 5 else 0
            if ti: d.add_paragraph(ti, style="Caption")
            t = table(len(li)+1, la); bord(t, "C9D6DC"); e = OE("w:tblHeader"); t.rows[0]._tr.get_or_add_trPr().append(e); dr = [droite(li, j) for j in range(len(en))]
            if en[0] == "Rôle": [setattr(ro, "height", Cm(1.3)) for ro in t.rows[1:]]
            for j, h in enumerate(en): fond(t.cell(0,j), BLEU); cellule(t.cell(0,j), h, 9.5, "FFFFFF", True, AL.RIGHT if dr[j] else None)
            for i, l in enumerate(li):
                for j, y in enumerate(l): cellule(t.cell(i+1,j), y, 9.5, ENCRE, i >= len(li)-gras or "(retenu)" in str(l[0]), AL.RIGHT if dr[j] else None)
                if i < len(li)-1 and len(li) < 16 and en[0] != "Exigence": [setattr(ce.paragraphs[0].paragraph_format, "keep_with_next", True) for ce in t.rows[i+1].cells]
            [setattr(ce.paragraphs[0].paragraph_format, "keep_with_next", True) for ce in t.rows[0].cells]; apres(10)
        elif k in ("fig","plan"):
            if k == "plan" and not prem_plan: d.add_page_break()
            prem_plan = False; q = d.add_paragraph(); q.alignment = AL.CENTER; q.paragraph_format.space_after = Pt(2); q.paragraph_format.keep_with_next = True; q.paragraph_format.line_spacing = 1
            pic = q.add_run().add_picture(x[1], width=Cm(x[3]) if k == "fig" else Cm(min(25.7, 13.6*larg_h(x[1])))); pic._inline.docPr.set("descr", x[2]); q = d.add_paragraph(x[2], style="Caption"); q.alignment = AL.CENTER; q.paragraph_format.keep_with_next = False; q.paragraph_format.space_before = Pt(2)
        elif k == "paysage":
            s = d.add_section(WD_SECTION.NEW_PAGE); s.orientation = WD_ORIENT.LANDSCAPE; s.page_width, s.page_height = Cm(29.7), Cm(21); s.left_margin = s.right_margin = Cm(2); s.top_margin, s.bottom_margin = Cm(2), Cm(1.6); s.different_first_page_header_footer = False; pied(s, 25.7); prem = True; prem_plan = True
    d.save(chemin)

def larg_h(ch):
    from PIL import Image
    w, h = Image.open(ch).size; return w/h

# ---------------------------------------------------------------- PDF
def polices():
    from reportlab.pdfbase import pdfmetrics as M; from reportlab.pdfbase.ttfonts import TTFont
    import matplotlib; mp = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
    for dos, n, g in ((os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),"arial.ttf","arialbd.ttf"),("/usr/share/fonts/truetype/liberation","LiberationSans-Regular.ttf","LiberationSans-Bold.ttf"),("/Library/Fonts","Arial.ttf","Arial Bold.ttf"),(mp,"DejaVuSans.ttf","DejaVuSans-Bold.ttf")):
        if os.path.exists(os.path.join(dos, n)) and os.path.exists(os.path.join(dos, g)): M.registerFont(TTFont("T", os.path.join(dos, n))); M.registerFont(TTFont("TB", os.path.join(dos, g))); break
    M.registerFontFamily("T", normal="T", bold="TB", italic="T", boldItalic="TB")

def pdf(B, chemin):
    from xml.sax.saxutils import escape as E
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle as PS
    from reportlab.lib.units import cm
    from reportlab.pdfgen import canvas
    from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, ListFlowable, ListItem, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
    from reportlab.platypus.tableofcontents import TableOfContents
    polices(); R = D.RAPPORT; H = lambda c: HexColor("#"+c); W = A4[0]-4.4*cm
    st = lambda n, t, c=ENCRE, g=False, **k: PS(n, fontName="TB" if g else "T", fontSize=t, leading=k.pop("lead", t*1.38), textColor=H(c), **k)
    N = st("n", 10.5, spaceAfter=8); H1 = st("h1", 19, BLEU, True, spaceAfter=12); H2 = st("h2", 13, BLEU, True, spaceBefore=12, spaceAfter=6, keepWithNext=1); LE = st("c", 9.5, GRIS, True, spaceBefore=6, spaceAfter=4, keepWithNext=1); CE = st("ce", 9.5, lead=12); CG = st("cg", 9.5, g=True, lead=12)
    class Toile(canvas.Canvas):                                        # pour « Page X sur Y »
        def __init__(s, *a, **k): super().__init__(*a, **k); s.etats = []
        def showPage(s): s.etats.append(dict(s.__dict__)); s._startPage()
        def save(s):
            for i, e in enumerate(s.etats, 1):
                s.__dict__.update(e); w, h = s._pagesize
                if i > 1:
                    m = 2.2*cm if h > w else 2*cm; s.setFont("T", 8.5); s.setFillColor(H(GRIS)); s.drawString(m, h-1.4*cm, R["titre"]); s.drawString(m, 1.1*cm, f"{R['sous_titre']}, indice {R['indice']}"); s.drawRightString(w-m, 1.1*cm, f"Page {i} sur {len(s.etats)}"); s.setFillColor(H(ROUGE)); s.drawRightString(w-m, h-1.4*cm, "Document provisoire")
                super().showPage()
            super().save()
    class Doc(BaseDocTemplate):
        def afterFlowable(s, x):
            niv = {"h1":0,"h2":1}.get(getattr(getattr(x, "style", None), "name", None))
            if niv is not None:
                k = f"s{s.page}-{id(x)}"; k = "s"+str(abs(hash(x.getPlainText()))); s.canv.bookmarkPage(k); s.canv.addOutlineEntry(x.getPlainText(), k, niv, niv == 0); s.notify("TOCEntry", (niv, E(x.getPlainText()), s.page, k))
    doc = Doc(chemin, pagesize=A4, title=f"{R['sous_titre']} : {R['titre']}", author="" if R["bureau"] == "À compléter" else R["bureau"], lang="fr-FR")
    PA = landscape(A4); fr = lambda w, h, m, ht, b: Frame(m, b, w-2*m, h-ht-b, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    def garde(c, _): c.setFillColor(H(BLEU)); c.rect(0, 0, .9*cm, A4[1], stroke=0, fill=1)
    doc.addPageTemplates([PageTemplate("garde", [fr(*A4, 2.2*cm, 2.5*cm, 2*cm)], onPage=garde), PageTemplate("P", [fr(*A4, 2.2*cm, 2.3*cm, 2*cm)]), PageTemplate("L", [fr(*PA, 2*cm, 2*cm, 1.7*cm)], pagesize=PA)])
    def tab(d_, la, sty, w=W, rep=0): so = sum(la); return Table(d_, [w*l/so for l in la], repeatRows=rep, style=TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]+sty))
    regles = [("LINEBELOW",(0,0),(-1,-1),.5,H("C9D6DC"))]; F = []
    def image(ch, w=None, hmax=None):
        from reportlab.lib.utils import ImageReader
        iw, ih = ImageReader(ch).getSize(); w = min(w, hmax*iw/ih) if hmax else w; return Image(ch, w, w*ih/iw)
    if R["logo"] and os.path.exists(R["logo"]):
        im = image(R["logo"], 7*cm, 2.2*cm); im.hAlign = "LEFT"; F += [im, Spacer(1, 2*cm)]
    else: F.append(Spacer(1, 4.2*cm))
    F += [Paragraph(E(R["sous_titre"]), st("g1", 15, GRIS, spaceAfter=8)), Paragraph(E(R["titre"]), st("g2", 31, BLEU, True, lead=37, spaceAfter=14)), Paragraph(E(R["lieu"]), N), Spacer(1, 6), tab([[Paragraph(MENTION, st("g3", 10.5, ROUGE, True))]], [1], [("BACKGROUND",(0,0),(-1,-1),H(ROSE)),("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),9)]), Spacer(1, 4.2*cm),
          tab([[Paragraph(E(l), st("g4", 10, GRIS)), Paragraph(E(R[k] if k else date()), st("g5", 10, g=True))] for l, k in GARDE+[("Date",None)]], [35,65], regles), NextPageTemplate("P"), PageBreak(), Paragraph("Sommaire", st("som", 19, BLEU, True, spaceAfter=12))]
    toc = TableOfContents(dotsMinLevel=0); toc.levelStyles = [st("t1", 10.5, ENCRE, True, spaceBefore=7), st("t2", 10, GRIS, leftIndent=14)]; F += [toc]; paysage = prem = False
    for i, x in enumerate(B):
        k = x[0]
        if k == "h1": F += ([] if prem else [PageBreak()] if x[1].startswith(NOUVELLE_PAGE) else [CondPageBreak((3.5+.95*len(B[i+1][3]) if B[i+1][0] == "tab" else 7)*cm), Spacer(1, 12)]) + [Paragraph(E(x[1]), H1)]; prem = False
        elif k == "h2": F += [CondPageBreak((3.5+.95*len(B[i+1][3]) if B[i+1][0] == "tab" else 3.5)*cm), Paragraph(E(x[1]), H2)]
        elif k == "p": F.append(Paragraph(E(x[1]), N))
        elif k == "bul": F += [ListFlowable([ListItem(Paragraph(E(t), st("li", 10.5, spaceAfter=3)), bulletColor=H(BLEU), value="•") for t in x[1]], bulletType="bullet", leftIndent=14, bulletFontSize=9), Spacer(1, 8)]
        elif k == "kpi":
            ce = [[Paragraph(E(a), st("k1", 15, BLEU, True)), Paragraph(E(l), st("k2", 8.5, GRIS, lead=11))] for a, l in x[1]]; F += [tab([ce[:4], ce[4:]], [1]*4, [("BACKGROUND",(0,0),(-1,-1),H(CLAIR)),("INNERGRID",(0,0),(-1,-1),4,white),("VALIGN",(0,0),(-1,-1),"TOP"),("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),9)]), Spacer(1, 10)]
        elif k == "enc":
            c1, c2 = (ROUGE, ROSE) if x[1] == "rouge" else (BLEU, CLAIR); F += [tab([[[Paragraph(E(x[2]), st("e1", 11.5, c1, True, spaceAfter=3))]+[Paragraph(E(l), st("e2", 10.5)) for l in x[3]]]], [1], [("BACKGROUND",(0,0),(-1,-1),H(c2)),("TOPPADDING",(0,0),(-1,-1),9),("BOTTOMPADDING",(0,0),(-1,-1),10),("LEFTPADDING",(0,0),(-1,-1),10)]), Spacer(1, 10)]
        elif k == "tab":
            _, ti, en, li, la = x[:5]; gras = x[5] if len(x) > 5 else 0; dr = [droite(li, j) for j in range(len(en))]; al = lambda s, j: PS(s.name+str(j), parent=s, alignment=2 if dr[j] else 0)
            da = [[Paragraph(E(h), al(st("th", 9.5, "FFFFFF", True, lead=12), j)) for j, h in enumerate(en)]] + [[Paragraph(E(str(y)) or "&nbsp;", al(CG if n >= len(li)-gras or "(retenu)" in str(l[0]) else CE, j)) for j, y in enumerate(l)] for n, l in enumerate(li)]
            t = tab(da, la, ([("BOTTOMPADDING",(0,1),(-1,-1),26)] if en[0] == "Rôle" else [])+regles+[("BACKGROUND",(0,0),(-1,0),H(BLEU))], rep=1); bl = ([Paragraph(E(ti), LE)] if ti else [])+[t]; F += ([KeepTogether(bl)] if len(li) < 16 and en[0] != "Exigence" else bl)+[Spacer(1, 10)]
        elif k == "fig": F.append(KeepTogether([image(x[1], x[3]*cm), Paragraph(E(x[2]), st("lf", 9.5, GRIS, True, alignment=1, spaceBefore=2, spaceAfter=8))]))
        elif k == "plan": F += ([] if F and B[i-1][0] == "h1" else [PageBreak()]) + [image(x[1], PA[0]-4*cm, 14.6*cm), Paragraph(E(x[2]), st("lp", 9.5, GRIS, True, alignment=1, spaceBefore=3))]
        elif k == "paysage": F += [NextPageTemplate("L"), PageBreak()]; prem = True
    doc.multiBuild(F, canvasmaker=Toile)
