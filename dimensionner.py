"""Dimensionnement à partir des données fondamentales : population, forage, altitudes, positions des bornes.
Chaque étape rend sa formule avec les nombres. Le résultat est un projet complet, que l'étude vérifie ensuite avec EPANET."""
import math
import dossier_kpuere as D
import bornes, conformite, energie, nouveau, structure
from releve import approx
from outils import hydraulique, volume_reservoir
VOLUMES = [5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 100, 125, 150, 200, 250, 300]
F = lambda x, n=2: conformite.F(x, n)
# clé : (nom, minimum, maximum, facultatif)
CHAMPS = dict(population=("Population recensée",50,50000,0), annee=("Année du recensement",1990,2100,0), taux_pct=("Accroissement annuel, en %",0,10,0), horizon=("Horizon du projet",2020,2100,0), desserte_pct=("Taux de desserte, en %",5,100,0),
 dotation=("Consommation par personne",5,150,0), taille_menage=("Personnes par ménage",1,20,0), pertes=("Coefficient de pertes",1,2,0), pj=("Pointe journalière",1,3,0), ph=("Pointe horaire",1,6,0),
 debit=("Débit d'exploitation du forage",.5,50,0), niveau_dynamique=("Niveau dynamique",0,200,0), z_forage=("Altitude du terrain au forage",0,900,0), heures_max=("Durée maximale de pompage",1,24,0), longueur=("Distance du forage au château d'eau",10,20000,0),
 z_chateau=("Altitude du terrain au château d'eau",0,900,0), z_borne=("Altitude de la borne la plus haute",0,900,1), d_borne=("Distance de cette borne au château d'eau",10,20000,1), pression=("Pression minimale",3,40,0), detour=("Coefficient de détour des conduites",1,2,0),
 x_ce=("X du château d'eau",-1e7,1e7,1), y_ce=("Y du château d'eau",-1e7,1e7,1), irradiation=("Irradiation du mois défavorable",2,8,0), sol=("Contrainte de sol à l'ELU",.03,1,0), vent=("Pression de base du vent",30,200,0))

def arbre(pts):
    """Réseau ramifié le plus court (algorithme de Prim) : [(parent, enfant)], à partir de CE."""
    dans, reste, L = ["CE"], [n for n in pts if n != "CE"], []
    while reste:
        a, b = min(((a, b) for a in dans for b in reste), key=lambda c: math.dist(pts[c[0]][:2], pts[c[1]][:2])); L.append((a, b)); dans.append(b); reste.remove(b)
    return L

def exposant(n): return str(n).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))

def etapes(j):
    """Les étapes seules, pour l'annexe du rapport ; les dimensions de la cuve sont remises comme avant."""
    av = dict(D.CHATEAU)
    try: r = calculer(j); return dict(etapes=r["etapes"], resume=r["resume"])
    finally: D.CHATEAU.clear(); D.CHATEAU.update(av)

def calculer(j):
    v = {}
    for k, (nom, lo, hi, opt) in CHAMPS.items(): v[k] = nouveau.nombre((j.get("valeurs") or {}).get(k), nom, lo, hi, bool(opt))
    nom = " ".join(str(j.get("nom") or "").split())
    if not 2 <= len(nom) <= 60: raise nouveau.Invalide("Nom du village : entre 2 et 60 caractères.")
    if v["horizon"] <= v["annee"]: raise nouveau.Invalide("L'horizon doit suivre l'année du recensement.")
    pts = {}
    for i, l in enumerate((x for x in j.get("bornes") or [] if any(str(c).strip() for c in x)), 1): pts[f"BF{i}"] = tuple(nouveau.nombre(l[c], f"Borne {i}, {n}", *b) for c, n, b in ((0,"X",(-1e7,1e7)),(1,"Y",(-1e7,1e7)),(2,"altitude",(0,900))))
    x0, y0 = v["x_ce"] or 0, v["y_ce"] or 0; pts = {k: (round(x-x0, 2), round(y-y0, 2), z) for k, (x, y, z) in pts.items()}
    if not pts and (v["z_borne"] is None or v["d_borne"] is None): raise nouveau.Invalide("Donnez la position des bornes, ou bien l'altitude et la distance de la borne la plus haute.")
    FO = [dict(nom="Forage 1", q=v["debit"], nd=v["niveau_dynamique"], z=v["z_forage"], L=v["longueur"])]
    for i, l in enumerate((x for x in j.get("forages") or [] if any(str(c).strip() for c in x[:5])), 2):
        n = f"Forage {i}"; FO.append(dict(nom=n, q=nouveau.nombre(l[1], n+", débit", .5, 50), nd=nouveau.nombre(l[2], n+", niveau dynamique", 0, 200), z=nouveau.nombre(l[3], n+", altitude", 0, 900), L=nouveau.nombre(l[4], n+", longueur de conduite", 10, 20000)))
    if len(FO) > 6: raise nouveau.Invalide("Six forages au plus.")
    Q = round(sum(x["q"] for x in FO), 3); un = len(FO) == 1
    E, av = [], []; et = lambda titre, lignes, note="", statut="": E.append(dict(titre=titre, lignes=lignes, note=note, statut=statut))
    # 1 besoins
    n = v["horizon"]-v["annee"]; pop = round(v["population"]*(1+v["taux_pct"]/100)**n); des = round(pop*v["desserte_pct"]/100); dem = des*v["dotation"]/1000; prod = dem*v["pertes"]; P = prod*v["pj"]; Qh = P/24*v["ph"]/3.6
    mini = conformite.ANNEXE2["borne-fontaine"]["rural"][1]; ok = v["dotation"] >= mini
    et("Population et besoins en eau", [["Population en "+str(v["horizon"]), f"{F(v['population'],0)} × (1 + {F(v['taux_pct']/100,4)})"+exposant(n), F(pop,0)+" hab."], ["Population desservie", f"{F(pop,0)} × {F(v['desserte_pct'])} %", F(des,0)+" hab."], ["Demande moyenne", f"{F(des,0)} × {F(v['dotation'])} l ÷ 1 000", F(dem,1)+" m³/j"], ["Production, pertes comprises", f"{F(dem,1)} × {F(v['pertes'])}", F(prod,1)+" m³/j"], ["Jour de pointe", f"{F(prod,1)} × {F(v['pj'])}", F(P,1)+" m³/j"], ["Pointe horaire", f"{F(P,1)} ÷ 24 × {F(v['ph'])} ÷ 3,6", F(Qh)+" l/s"]],
       "" if ok else f"Le décret 2019-0204 demande au moins {mini} l par jour et par personne à la borne-fontaine, en milieu rural.", "" if ok else "NON CONFORME")
    # 2 bornes
    men = conformite.ANNEXE2["borne-fontaine"]["rural"][0]; nb = math.ceil(des/v["taille_menage"]/men); nr = len(pts) or nb; q = math.ceil(Qh/nr*100-1e-9)/100
    et("Bornes-fontaines", [["Bornes nécessaires", f"{F(des,0)} ÷ {F(v['taille_menage'])} personnes ÷ {men} ménages", f"{nb} bornes"], ["Débit par borne en pointe", f"{F(Qh)} l/s ÷ {nr}", F(q)+" l/s"]],
       f"Vous avez placé {len(pts)} bornes : il en manque {nb-len(pts)} pour respecter le décret 2019-0204." if pts and len(pts) < nb else "Le débit de pointe est réparti également entre les bornes. Vérifiez aussi qu'aucune habitation n'est à plus de 500 m d'une borne.", "NON CONFORME" if pts and len(pts) < nb else "")
    mz = (j.get("maisons") or {}).get("points") or []; dmax = None
    if mz and pts:
        di_, ch_ = bornes.distances(mz, [(x+x0, y+y0) for x, y, _ in pts.values()], v["detour"]); dmax = round(float(di_.max())); part = 100*float((di_ <= 500).mean()); mb = float(ch_.max())*des/v["taille_menage"]; e2 = E[-1]
        e2["lignes"] += [["Maisons à moins de 500 m en marchant", f"{len(mz)} maisons repérées, vol d'oiseau × {F(v['detour'])}", F(math.floor(part*10)/10,1)+" %"], ["Maison la plus éloignée", "", F(dmax,0)+" m"], ["Borne la plus chargée, si chacun va à la plus proche", f"{F(100*float(ch_.max()),0)} % des maisons", F(mb,0)+" ménages"]]
        if part < 95: e2["note"] += " Des maisons sont trop loin : déplacez ou ajoutez des bornes, ou prévoyez un point d'eau séparé."; e2["statut"] = e2["statut"] or "À REVOIR"
        if mb > 50: e2["note"] += f" Si chacun va à la borne la plus proche, la plus chargée dépasse 50 ménages : ajoutez-y un robinet ou une borne, ou répartissez les familles."
    # 3 ressource
    T = P/Q; hm = v["heures_max"]; manque = P/hm-Q; ok3 = P <= 1.02*Q*hm; servie = round(Q*hm*1000/(v["dotation"]*v["pertes"]*v["pj"])); plus = 0 if ok3 else math.ceil(manque/v["debit"]-.02)
    et("Forages et durée de pompage", ([] if un else [["Débit total, forages ensemble", " + ".join(F(x["q"]) for x in FO), F(Q)+" m³/h"]])+[["Débit nécessaire", f"{F(P,1)} m³ ÷ {F(hm)} h", F(P/hm)+" m³/h"], ["Pompage le jour de pointe", f"{F(P,1)} m³ ÷ {F(Q)} m³/h", F(T,1)+" h"], ["Population que cette ressource peut servir", f"{F(Q)} × {F(hm)} × 1 000 ÷ ({F(v['dotation'])} × {F(v['pertes'])} × {F(v['pj'])})", F(servie,0)+" hab."]],
       "" if ok3 else f"Il manque {F(manque)} m³/h pour pomper en {F(hm)} h, soit {plus} forage{'s' if plus > 1 else ''} de plus comme le forage 1. " + ("La suite suppose un pompage plus long avec la ressource actuelle." if T <= 24 else "Même 24 h de pompage ne suffisent pas."), "" if ok3 else "INSUFFISANT")
    if T > 24: return dict(etat="fini", etapes=E, avertissements=[f"Calcul arrêté : il manque {F(manque)} m³/h, soit {plus} forage{'s' if plus > 1 else ''} de plus comme le forage 1."], projet=None, resume=None, forages_manquants=plus)
    # 4 réservoir
    a0 = energie.fenetre_pompage(T)[0]; v1, v2 = volume_reservoir(P, Q, T, 5 if T <= 19 else 24-T), volume_reservoir(P, Q, T, a0); vol = next((x for x in VOLUMES if x >= max(v1, v2)-1e-9), None)
    if vol is None: raise nouveau.Invalide(f"Réservoir de {F(max(v1,v2),0)} m³ : hors du domaine d'un château d'eau d'AEPS.")
    dia = next(x/10 for x in range(20, 121, 2) if vol/(math.pi*(x/10)**2/4) <= .95*x/10); H = math.ceil(20*vol/(math.pi*dia**2/4))/20
    et("Réservoir", [["Pompage à partir de 5 h", "écart maximal entre volume pompé et volume consommé", F(v1,1)+" m³"], ["Pompage centré sur midi", "même bilan, minute par minute", F(v2,1)+" m³"], ["Volume retenu", "volume courant supérieur", f"{vol} m³"], ["Cuve cylindrique", f"π × {F(dia)}² ÷ 4 × {F(H)}", f"diamètre {F(dia)} m, hauteur {F(H)} m"]], "Le pompage est court : pomper plus longtemps à débit réduit demanderait une cuve plus petite." if T < 10 and max(v1,v2) > .4*P else "")
    # 5 réseau et hauteur de la cuve
    di = nouveau.PN10; lim = 5.
    def conduite(q_ls):
        for de, d in di.items():
            V, J = hydraulique(q_ls*3.6, d, 150)
            if J <= lim and V <= 1.5: return de, V, J
        raise nouveau.Invalide(f"Débit de {F(q_ls)} l/s : trop grand pour les conduites PVC de la liste.")
    tuyaux = []; charge = {"CE": 0.}
    if pts:
        g = {"CE": (0., 0., v["z_chateau"]), **pts}; A = arbre(g); aval = {}
        if any(math.dist(g[a][:2], g[b][:2]) < 1 for a, b in A): raise nouveau.Invalide("Deux bornes, ou une borne et le château d'eau, sont au même point.")
        for a, b in reversed(A): aval[b] = aval.get(b, 0)+q; aval[a] = aval.get(a, 0)+aval[b]
        for a, b in A:
            de, V, J = conduite(aval[b]); L = round(math.dist(g[a][:2], g[b][:2])*v["detour"], 1); charge[b] = charge[a]+J*L/1000; tuyaux.append([a, b, L, de, aval[b], V, J])
        crit = max(pts, key=lambda b: pts[b][2]+charge[b]); zc, pc = pts[crit][2], charge[crit]
    else:
        de, V, J = conduite(nr*q); crit, zc, pc = "borne la plus haute", v["z_borne"], J*v["d_borne"]*v["detour"]/1000; tuyaux.append(["CE", "borne", round(v["d_borne"]*v["detour"],1), de, nr*q, V, J])
    marge = .5; brut = zc+v["pression"]+marge+pc-v["z_chateau"]; hs = max(5., math.ceil(2*brut-1e-9)/2)
    par = {}
    for t in tuyaux: par[t[3]] = par.get(t[3], 0)+t[2]
    et("Réseau de distribution", [[f"Conduites PVC DE {de}", "la plus petite avec une perte d'au plus 5 m/km", F(L,0)+" m"] for de, L in sorted(par.items())]+[["Perte de charge jusqu'au point critique", f"Hazen-Williams, vers {crit}", F(pc)+" m"]],
       "Tracé : réseau ramifié le plus court entre les bornes, longueurs majorées du coefficient de détour. À adapter aux rues et aux parcelles." if pts else "Calcul simplifié et prudent : tout le débit va jusqu'à la borne la plus haute. Placez les bornes pour obtenir un vrai réseau.")
    et("Hauteur du château d'eau", [["Hauteur sous cuve", f"{F(zc)} + {F(v['pression'])} + {F(marge)} de marge + {F(pc)} − {F(v['z_chateau'])} = {F(brut)}", F(hs)+" m"], ["Cote de l'eau au plus bas", f"{F(v['z_chateau'])} + {F(hs)}", F(v["z_chateau"]+hs)+" m"], ["Cote du trop-plein", f"{F(v['z_chateau']+hs)} + {F(H)}", F(v["z_chateau"]+hs+H)+" m"]],
       "Tour très haute : cherchez un terrain plus élevé pour le château d'eau, ou des conduites plus grosses." if hs > 15 else "Le minimum constructif de 5 m a été retenu." if brut < 4.5 else "", "À REVOIR" if hs > 15 else "")
    if hs > 30: raise nouveau.Invalide(f"Il faudrait une cuve à {F(hs)} m de haut. Choisissez un terrain plus élevé ou séparez le réseau en deux zones.")
    zt = v["z_chateau"]+hs+H
    for x in FO:
        if zt-x["z"]+x["nd"] <= 0: raise nouveau.Invalide(f"{x['nom']} : le trop-plein est plus bas que l'eau du forage. Vérifiez les altitudes.")
    # projet complet
    h = "Hypothèse"; S = lambda x, s: [[x, s]]; dn = "Dimensionnement, étape "
    src = {k: " ".join(str(x or "").split()) for k, x in (j.get("sources") or {}).items()}; so = lambda k: src.get(k) or ""
    ent = {"population_ref":S(v["population"],so("population")),"annee_ref":S(v["annee"],so("annee")),"horizon":S(v["horizon"],so("horizon")),"taux":S(round(v["taux_pct"]/100,6),so("taux_pct")),"taux_desserte":S(v["desserte_pct"]/100,so("desserte_pct")),"conso_l_hab_j":S(v["dotation"],so("dotation")),"coef_pertes":S(v["pertes"],so("pertes")),"coef_pj":S(v["pj"],so("pj")),"coef_ph":S(v["ph"],so("ph")),
      "heures_pompage":S(min(24,math.ceil(2*T-1e-9)/2),dn+"3"),"heures_solaire":S(6,h),"debit_forage_m3h":S(v["debit"],so("debit")),"niveau_dynamique_m":S(v["niveau_dynamique"],so("niveau_dynamique")),"cote_forage_m":S(v["z_forage"],so("z_forage")),"longueur_refoul_m":S(v["longueur"],so("longueur")),"cote_trop_plein_m":S(round(zt,2),dn+"6"+(", terrain MNT" if approx(so("z_chateau")) else "")),"coef_singulieres":S(1.2,h),"hazen_williams":S(150,"PVC"),"volume_reservoir_m3":S(vol,dn+"4"),
      "irradiation":S(v["irradiation"],so("irradiation")),"rendement_chaine":S(.337,"0,8 x 0,9 x 0,85 x 0,55"),"rendement_pompe":S(.55,h),"pression_min_m":S(v["pression"],so("pression")),"poteau_ep_mm":S(8,dn+"8"),"contreventement":S("oui","Imposé par le dimensionnement : tour contreventée"),"vent_q_daN_m2":S(v["vent"],so("vent")),"sol_ELU_MPa":S(v["sol"],so("sol")),"groupe_surcharge":S(2,h),"groupe_declassement":S(.95,h),"gasoil_l_kWh":S(.35,h)}
    # 7 refoulement et pompe
    eh = D.HYBRIDE; l7, Pt = [], 0
    for x in FO:
        stat = zt-x["z"]; opts = []; p_ = "" if un else x["nom"]+", "; maj = lambda t: t if un else t[0].lower()+t[1:]
        for de, (d, ep, _) in {**D.PVC_PN16, 125:(106.6,9.2,0), 140:(119.4,10.3,0), 160:(136.4,11.8,0)}.items():
            V, J = hydraulique(x["q"], d, 150); c = 9900/math.sqrt(48.3+33*d/ep); opts.append((de, V, J, (stat+.866*c*V/9.81)/10.2))
        r = next((o for o in opts if o[2] <= 5 and o[3] <= 16), None)
        if r is None: raise nouveau.Invalide(f"{x['nom']} : aucune conduite de refoulement PVC PN16 de la liste ne convient.")
        pr = r[2]*x["L"]/1000*1.2; hmt = stat+x["nd"]+pr; Pa = 2.725e-3*x["q"]*hmt/.55; Pt += Pa; x["hmt"] = hmt
        l7 += [[p_+maj("Conduite de refoulement"), f"perte {F(r[2])} m/km, vitesse {F(r[1])} m/s, {F(r[3],1)} bars", f"PVC PN16 DE {r[0]}"], [p_+maj("Hauteur manométrique totale"), f"({F(zt)} − {F(x['z'])}) + {F(x['nd'])} + {F(pr,1)}", F(hmt,1)+" m"], [p_+maj("Puissance à l'arbre"), f"0,002725 × {F(x['q'])} × {F(hmt,1)} ÷ 0,55", F(Pa)+" kW"], [p_+"pompe à demander" if p_ else "Pompe à demander", "", f"{F(x['q'])} m³/h à {F(hmt,0)} m"]]
    Pa = Pt; Pe = Pa/eh["rend_moteur"]/eh["rend_variateur"]; hmt = max(x["hmt"] for x in FO)
    et("Refoulement et pompes" if not un else "Refoulement et pompe", l7, "" if un else "Une pompe et une conduite par forage, jusqu'à la cuve. Un essai simultané doit vérifier que les forages ne se gênent pas.")
    # 8 structure
    D.CHATEAU.update(D=dia, H=H, sous_cuve=hs); sol = None
    for ep_t in (5, 6, 8, 10):
        for dp in (220, 270, 320, 406):
            for ep in D.EPAISSEURS:
                D.CHATEAU.update(d_poteau=dp, e_tole=ep_t); c = structure.chateau(ep, "oui", v["vent"])
                if c["conforme"] and c["taux_max"] <= .9 and (sol is None or c["poids_acier_kN"] < sol[3]["poids_acier_kN"]): sol = (dp, ep, ep_t, c)
        if sol: break
    if sol:
        dp, ep, ep_t, c = sol; D.CHATEAU.update(d_poteau=dp, e_tole=ep_t); fo = structure.fondations(c["reactions"], 1000*v["sol"]); B = fo["B_retenu_m"]; ent["poteau_ep_mm"] = S(ep, dn+"8")
        et("Structure et fondations", [["Trois poteaux contreventés", "la section la plus légère sous 90 % de la résistance", f"{dp} × {F(ep)} mm"], ["Tôle de la cuve", f"API 650 : {F(c['virole_requise_mm'])} mm requis", f"{ep_t} mm"], ["Semelles isolées", f"sol à {F(v['sol'])} MPa, soulèvement compris", f"{F(B)} × {F(B)} × {F(fo['h_m'])} m" if B else "aucune jusqu'à 5 m"]], "Prédimensionnement : le contreventement, les assemblages et l'étude de sol restent à faire.", "" if B else "À REVOIR")
        if not B: av.append("Aucune semelle isolée jusqu'à 5 m ne convient : prévoir un radier ou des pieux.")
    else: raise nouveau.Invalide("Structure : aucun poteau de la liste ne convient. Réduisez la hauteur ou le volume.")
    # 9 énergie
    Tm = prod/Q; gr = energie.grille(Pe, T, Tm, v["irradiation"]); ca = {}; gp = energie.groupe(Pe); li = []
    for c_ in (70, 90, 100):
        x = energie.meilleur(gr, c_, Pe, Tm, v["irradiation"], ca)
        li.append([f"Au moins {c_} % solaire", f"{F(x['gasoil_L_an'],0)} l de gasoil par an, {F(x['global_actualise']/1e6,1)} M FCFA sur {eh['duree_ans']} ans" if x else "", f"{F(x['modules']*D.MODULE['Wc']/1000,1)} kWc, "+(f"{F(x['batteries']*eh['batterie_kWh'],1)} kWh" if x['batteries'] else "sans batterie") if x else "impossible"])
    et("Énergie", [["Puissance électrique du pompage", f"{F(Pa)} ÷ 0,85 ÷ 0,96", F(Pe)+" kW"], ["Énergie du jour de pointe", f"{F(Pe)} × {F(T,1)} h", F(Pe*T,1)+" kWh"]]+li+[["Groupe électrogène, avec variateur", f"{F(Pe)} ÷ 0,8 ÷ 0,95, plus 10 %", f"{gp['groupe_kVA']} kVA" if gp["groupe_kVA"] else "hors liste"]], "L'étude complète vous demandera la part solaire à retenir.")
    Lt = sum(t[2] for t in tuyaux); k = " (repère Kpuéré)"; u = dict(D.POSTES)
    postes = [[a+k, round(m)] for a, m in (("Amenée, installation et repli",6e6),("Captage et équipements d'exhaure",19.45e6*len(FO)),("Énergie solaire, hors modules",1737500),("Énergie thermique",21.165e6),("Réservoir",13.05e6*vol/20),("Conduites, hors refoulement",14.519e6/3198*Lt),("Robinetterie et bouchons",1618000/6*nr),("Points de desserte",2.5e6*nr),("Essais, local et clôture",8e6))]
    av.append("Coûts : montants du devis de Kpuéré, ramenés au volume, aux mètres et aux bornes. À remplacer par vos prix.")
    if any(x["statut"] == "NON CONFORME" for x in E): av.insert(0, "Le projet ne respecte pas le décret 2019-0204 : voir les étapes marquées.")
    if not ok3: av.insert(0, f"Ressource insuffisante en {F(hm)} h par jour : il manque {F(manque)} m³/h, soit {plus} forage{'s' if plus > 1 else ''} de plus comme le forage 1.")
    orig = [str(l[3]) for l in j.get("bornes") or [] if len(l) > 3 and str(l[0]).strip()]+[so("z_chateau"), so("z_forage")]+[str(l[5]) for l in j.get("forages") or [] if len(l) > 5]; nm = sum(map(approx, orig)); nl = sum("Levé" in o for o in orig)
    if nm and nl: av.insert(0, f"Altitudes mélangées : {nl} viennent d'un levé et {nm} du satellite ou d'un GPS de poche. Les deux n'ont pas forcément le même zéro : un décalage fausserait la hauteur de pompage et la pression. Levez tous les points.")
    if nm: av.insert(0, f"{nm} altitude{'s viennent' if nm > 1 else ' vient'} du satellite ou d'un GPS de poche : erreur possible de plusieurs mètres, alors que la marge de pression est de 0,5 m. Faites un levé topographique avant de fixer la hauteur de la cuve.")
    fx = lambda l: [[x[0], x[1], x[2], x[3]] for x in l]
    projet = dict(nom=nom, lieu=j.get("lieu") or "", rapport={}, entrees=ent, reseau=dict(cote_eau_min=round(v["z_chateau"]+hs,2), noeuds=[["CE",0,0,"",""]]+[[b,x,y,z,q] for b,(x,y,z) in pts.items()], tuyaux=fx(tuyaux) if pts else []), chateau=dict(D=dia, H=H, sous_cuve=hs, d_poteau=dp, e_tole=ep_t), pompe={}, forages=[list(l)+[""]*(6-len(l)) for l in j.get("forages") or [] if any(str(c).strip() for c in l[:5])],
        energie=dict(module_Wc=D.MODULE["Wc"], module_V=D.MODULE["V"], module_prix=D.MODULE["prix"], prix_batterie=eh["prix_batterie"], prix_onduleur_kW=eh["prix_onduleur_kW"], prix_gasoil=eh["prix_gasoil"], source_prix=""), postes=postes, conformite=dict(milieu="rural", taille_menage=v["taille_menage"], geologie="socle", analyses={}, **({} if dmax is None else dict(distance_max_m=dmax, distance_source=f"{len(mz)} maisons repérées, {(j['maisons'].get('source') or 'carte')}"))), decisions={}, fondamentales=j)
    return dict(etat="fini", etapes=E, avertissements=av, projet=projet, reseau_complet=bool(pts), forages_manquants=plus, resume=dict(pointe=round(P,1), bornes=nr, heures=round(T,1), volume=vol, forages=len(FO), sous_cuve=hs, hmt=round(hmt,1), conduites=round(Lt), semelle=B))
