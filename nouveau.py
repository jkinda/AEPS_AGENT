"""Un projet = un fichier JSON. appliquer() remplace les données de Kpuéré par celles du nouveau village."""
import json, math, re
import dossier_kpuere as D
PN10 = {63:57., 75:67.8, 90:81.4, 110:101.6, 125:115.4, 140:129.2, 160:147.6}     # diamètre intérieur, mm : À VÉRIFIER avec le fournisseur
CLES = [k for k in D.ENTREES if k not in D.CHOIX]
BORNES = {"population_ref":(50,50000),"annee_ref":(1990,2100),"horizon":(2020,2100),"taux":(0,.1),"taux_desserte":(.05,1),"conso_l_hab_j":(5,150),"coef_pertes":(1,2),"coef_pj":(1,3),"coef_ph":(1,6),
 "heures_pompage":(1,24),"heures_solaire":(1,12),"debit_forage_m3h":(.5,50),"niveau_dynamique_m":(0,200),"cote_forage_m":(0,900),"longueur_refoul_m":(10,20000),"cote_trop_plein_m":(0,950),"coef_singulieres":(1,2),
 "hazen_williams":(80,160),"volume_reservoir_m3":(3,300),"irradiation":(2,8),"rendement_chaine":(.1,.8),"rendement_pompe":(.2,.85),"pression_min_m":(3,40),"poteau_ep_mm":(3,20),"vent_q_daN_m2":(30,200),"sol_ELU_MPa":(.03,1),
 "groupe_surcharge":(1,4),"groupe_declassement":(.5,1),"gasoil_l_kWh":(.2,.8)}
NOMS = {"population_ref":"Population de référence","annee_ref":"Année de référence","horizon":"Horizon du projet","taux":"Taux d'accroissement","taux_desserte":"Taux de desserte","conso_l_hab_j":"Consommation spécifique","coef_pertes":"Coefficient de pertes",
 "coef_pj":"Pointe journalière","coef_ph":"Pointe horaire","heures_pompage":"Durée de pompage prévue","heures_solaire":"Heures solaires","niveau_dynamique_m":"Niveau dynamique","cote_trop_plein_m":"Cote du trop-plein","coef_singulieres":"Pertes singulières",
 "hazen_williams":"Coefficient de Hazen-Williams","volume_reservoir_m3":"Volume du réservoir","irradiation":"Irradiation","rendement_chaine":"Rendement de la chaîne solaire","rendement_pompe":"Rendement de la pompe","pression_min_m":"Pression minimale",
 "sol_ELU_MPa":"Contrainte de sol à l'ELU","groupe_surcharge":"Surcharge du groupe","groupe_declassement":"Déclassement du groupe","gasoil_l_kWh":"Consommation de gasoil"}

class Invalide(ValueError): pass
def nombre(x, nom, lo=None, hi=None, vide=False):
    if x in (None, ""):
        if vide: return None
        raise Invalide(f"{nom} : valeur manquante.")
    try: v = float(str(x).replace("\u00a0", "").replace(" ", "").replace(",", "."))
    except ValueError: raise Invalide(f"{nom} : « {x} » n'est pas un nombre.") from None
    if not math.isfinite(v) or (lo is not None and v < lo) or (hi is not None and v > hi): raise Invalide(f"{nom} : {str(x)} sort de la plage plausible de {lo:g} à {hi:g}. Vérifiez l'unité.")
    return int(v) if v == int(v) else v

def exporter():
    """Le dossier Kpuéré au format JSON : exemple du formulaire et test d'équivalence."""
    di = {v: k for k, v in PN10.items()}
    return dict(nom=D.NOM, lieu=D.RAPPORT["lieu"], rapport={k: ("" if D.RAPPORT[k] == "À compléter" else D.RAPPORT[k]) for k in ("maitre_ouvrage","bureau","auteur","verificateur","reference","indice")},
        entrees={k: [list(c) for c in D.ENTREES[k]] for k in CLES}, reseau=dict(cote_eau_min=D.RESERVOIR[1], noeuds=[["CE", *_xy("CE"), "", ""]]+[[n, *_xy(n), z, q or ""] for n, (z, q) in D.NOEUDS.items()], tuyaux=[[a, b, L, di[d]] for _, a, b, L, d in D.TUYAUX]),
        chateau=dict(D=D.CHATEAU["D"], sous_cuve=D.CHATEAU["sous_cuve"], d_poteau=D.CHATEAU["d_poteau"], e_tole=D.CHATEAU["e_tole"], H=D.CHATEAU["H"]), pompe=dict(nom=D.POMPE["nom"], q1=5, h1=155, q2=6, h2=115, etages=38),
        energie=dict(module_Wc=D.MODULE["Wc"], module_V=D.MODULE["V"], module_prix=D.MODULE["prix"], prix_batterie=D.HYBRIDE["prix_batterie"], prix_onduleur_kW=D.HYBRIDE["prix_onduleur_kW"], prix_gasoil=D.HYBRIDE["prix_gasoil"], source_prix=""),
        postes=[list(x) for x in D.POSTES], conformite={**D.CONFORMITE}, decisions={}, forages=[], fondamentales=fondamentales())
def fondamentales():
    """Données de base de Kpuéré. Là où le mémoire se contredit, valeur du scénario A, signalée comme non vérifiée."""
    e = {k: c[0] for k, c in D.ENTREES.items()}; A = "SCÉNARIO A, non vérifié ; mémoire : "; x0, y0 = _xy("CE"); ch = D.CHATEAU
    l = dict(population=e["population_ref"], annee=e["annee_ref"], taux_pct=(2.68, e["taux"][1]), horizon=e["horizon"], desserte_pct=(80, e["taux_desserte"][1]), dotation=e["conso_l_hab_j"], taille_menage=(5.6,"RGPH 2019, milieu rural"), pertes=e["coef_pertes"], pj=e["coef_pj"], ph=e["coef_ph"],
        debit=(5, A+"5 ou 5,17"), niveau_dynamique=e["niveau_dynamique_m"], z_forage=(199.75, A+"267,75 ou 199,75"), heures_max=(14,"Hypothèse"), longueur=(5000, A+"1 200 ou 5 000"), z_chateau=(round(292.44-ch["H"]-ch["sous_cuve"],2),"Déduit du trop-plein, p. 29"), x_ce=(x0,""), y_ce=(y0,""),
        pression=e["pression_min_m"], detour=(1.1,"Hypothèse"), irradiation=e["irradiation"], sol=e["sol_ELU_MPa"], vent=(70, A+"50,69 ou 70"))
    return dict(valeurs={k: x[0] for k, x in l.items()}, sources={k: x[1] for k, x in l.items()}, bornes=[[*_xy(n), z] for n, (z, q) in D.NOEUDS.items() if q])
def _xy(n): x, y = D.XY[n]; return round(x*D.PIXELS, 1), round(-y*D.PIXELS, 1)

def appliquer(j):
    """Vérifie tout, puis remplace les données du module dossier. Les listes de valeurs restent des contradictions à trancher."""
    nom = " ".join(str(j.get("nom", "")).split())
    if not 2 <= len(nom) <= 60: raise Invalide("Nom du village : entre 2 et 60 caractères.")
    e = {}
    for k in CLES:
        l = j["entrees"].get(k) or []; e[k] = []
        if not l: raise Invalide(f"{NOMS.get(k) or D.LIBELLES.get(k, k)} : valeur manquante.")
        for v, s in l:
            n = NOMS.get(k) or D.LIBELLES.get(k, k)
            if k == "contreventement":
                if v not in ("oui", "non"): raise Invalide(f"{n} : répondez oui ou non.")
            else: v = nombre(v, n, *BORNES[k])
            if v not in [x for x, _ in e[k]]: e[k].append((v, " ".join(str(s or "").split()) or "SOURCE NON INDIQUÉE"))
    if e["horizon"][0][0] <= e["annee_ref"][0][0]: raise Invalide("L'horizon doit suivre l'année de référence.")
    # réseau
    R = j["reseau"]; N, XY = {}, {}
    for l in R["noeuds"]:
        n = str(l[0]).strip()
        if not n: continue
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,12}", n): raise Invalide(f"Nœud « {n} » : utilisez 1 à 12 lettres ou chiffres, sans espace.")
        if n in XY: raise Invalide(f"Nœud {n} : écrit deux fois.")
        XY[n] = (nombre(l[1], f"Nœud {n}, X", -1e7, 1e7), nombre(l[2], f"Nœud {n}, Y", -1e7, 1e7))
        if n != "CE": N[n] = (nombre(l[3], f"Nœud {n}, altitude", 0, 900), nombre(l[4], f"Nœud {n}, débit", 0, 20, True) or 0)
    if "CE" not in XY: raise Invalide("Le réseau doit contenir un nœud CE, le château d'eau.")
    if not any(q > 0 for _, q in N.values()): raise Invalide("Donnez un débit à au moins un nœud : c'est une borne-fontaine.")
    T, voisins = [], {n: set() for n in XY}
    for i, l in enumerate((x for x in R["tuyaux"] if str(x[0]).strip() or str(x[1]).strip()), 1):
        a, b = str(l[0]).strip(), str(l[1]).strip()
        for n in (a, b):
            if n not in XY: raise Invalide(f"Conduite {i} : le nœud « {n} » n'existe pas.")
        if a == b: raise Invalide(f"Conduite {i} : elle relie {a} à lui-même.")
        droit = math.dist(XY[a], XY[b]); L = nombre(l[2], f"Conduite {i}, longueur", .5, 20000, True) or round(droit, 1); de = nombre(l[3], f"Conduite {i}, diamètre", 1, 1000)
        if not L: raise Invalide(f"Conduite {i} : {a} et {b} sont au même point ; donnez une longueur.")
        if de not in PN10: raise Invalide(f"Conduite {i} : diamètre {de} inconnu. Choisissez parmi {', '.join(map(str, PN10))}.")
        T.append((f"T{i}", a, b, L, PN10[de])); voisins[a].add(b); voisins[b].add(a)
    vus, pile = {"CE"}, ["CE"]
    while pile:
        for n in voisins[pile.pop()]-vus: vus.add(n); pile.append(n)
    if set(XY)-vus: raise Invalide("Nœuds non reliés au château d'eau : " + ", ".join(sorted(set(XY)-vus)) + ".")
    ch = j["chateau"]; H = nombre(ch.get("H"), "Hauteur de la cuve", .5, 12, True); dia = nombre(ch["D"], "Diamètre de la cuve", 1, 12)
    H = H or math.ceil(20*e["volume_reservoir_m3"][0][0]/(math.pi*dia**2/4))/20
    chat = dict(D=float(dia), H=H, sous_cuve=float(nombre(ch["sous_cuve"], "Hauteur sous cuve", 3, 30)), d_poteau=nombre(ch["d_poteau"], "Diamètre des poteaux", 100, 1000), e_tole=nombre(ch["e_tole"], "Épaisseur de la tôle", 2, 20))
    eau = nombre(R.get("cote_eau_min"), "Cote de l'eau au plus bas dans la cuve", 0, 950)
    if eau > e["cote_trop_plein_m"][0][0]: raise Invalide("L'eau au plus bas dans la cuve ne peut pas dépasser le trop-plein.")
    postes = [(str(n).strip(), nombre(x, f"Poste « {n} »", 0, 1e10)) for n, x in j["postes"] if str(n).strip()]
    en, cf = j["energie"], j["conformite"]; po = j.get("pompe") or {}; pompe = None
    if str(po.get("nom", "")).strip(): pompe = {"nom":str(po["nom"]).strip()[:60], "courbe":[(nombre(po["q1"],"Pompe, débit 1",.1,100), nombre(po["h1"],"Pompe, hauteur 1",1,600)),(nombre(po["q2"],"Pompe, débit 2",.1,100), nombre(po["h2"],"Pompe, hauteur 2",1,600))], "etages":nombre(po.get("etages") or 1,"Pompe, étages",1,200)}
    if pompe and pompe["courbe"][0][0] == pompe["courbe"][1][0]: raise Invalide("Pompe : donnez deux débits différents.")
    if cf.get("milieu") not in ("rural","urbain 1","urbain 2"): raise Invalide("Conformité : choisissez le milieu.")
    prix = {k: nombre(en[k], t, *b) for k, t, b in (("module_Wc","Module, puissance",(50,800)),("module_V","Module, tension",(10,80)),("module_prix","Module, prix",(1000,2e6)),("prix_batterie","Batterie, prix",(1000,2e7)),("prix_onduleur_kW","Onduleur, prix par kW",(1000,5e6)),("prix_gasoil","Gasoil, prix",(100,5000)))}
    conf = dict(milieu=cf["milieu"], taille_menage=nombre(cf.get("taille_menage"), "Taille des ménages", 1, 20), geologie="sédimentaire" if str(cf.get("geologie","")).startswith("s\u00e9") else "socle", distance_max_m=nombre(cf.get("distance_max_m"), "Distance maximale", 0, 20000, True), distance_source=" ".join(str(cf.get("distance_source") or "").split())[:120],
        perimetre_cloture=cf.get("perimetre_cloture") if cf.get("perimetre_cloture") in ("oui","non") else None, analyses={k: nombre(v, f"Analyse {k}", 0, 1e5) for k, v in (cf.get("analyses") or {}).items() if v not in (None, "")})
    fo = []
    for i, l in enumerate((x for x in j.get("forages") or [] if any(str(c).strip() for c in x[:5])), 2):
        n = f"Forage {i}"; fo.append(dict(nom=n, debit=nombre(l[1], n+", débit", .5, 50), niveau=nombre(l[2], n+", niveau dynamique", 0, 200), cote=nombre(l[3], n+", altitude", 0, 900), longueur=nombre(l[4], n+", longueur de conduite", 10, 20000), lieu=str(l[0]).strip()[:40], source=" ".join(str(l[5] if len(l) > 5 else "").split()) or "SOURCE NON INDIQUÉE"))
    if len(fo) > 5: raise Invalide("Six forages au plus.")
    from releve import approx; mnt = sum(approx(s_) for k_ in ("cote_forage_m","cote_trop_plein_m") for _, s_ in e[k_]) + sum(approx(x["source"]) for x in fo)
    z_mnt = [nombre(b[2], "Borne", 0, 900, True) for b in (j.get("fondamentales") or {}).get("bornes") or [] if len(b) > 3 and approx(b[3])]; mnt += sum(1 for z, q_ in N.values() if q_ and z in z_mnt)
    # tout est valide : on remplace
    choix = {k: D.ENTREES[k] for k in D.CHOIX}; D.ENTREES.clear(); D.ENTREES.update(e); D.ENTREES.update(choix); D.PLAGES.update({k: b for k, b in BORNES.items()}); [D.LIBELLES.setdefault(k, n) for k, n in NOMS.items()]
    for k in CLES: D.IMPACT.setdefault(k, "Plusieurs valeurs ont été saisies. Retenez celle que vous pouvez prouver.")
    D.NOEUDS.clear(); D.NOEUDS.update(N); D.TUYAUX[:] = T; D.XY.clear(); D.XY.update(XY); D.RESERVOIR = ("CE", eau); D.PIXELS = None; D.CHATEAU.update(chat); D.POMPE = pompe
    D.POSTES[:] = postes; D.COUT_FIXE = sum(x for _, x in postes); D.NOM, D.KPUERE, D.GROUPE_DEVIS, D.NOEUDS_DECLARES, D.REMARQUES = nom, False, None, {}, []
    if (prix["prix_batterie"], prix["prix_onduleur_kW"], prix["prix_gasoil"]) != (D.HYBRIDE["prix_batterie"], D.HYBRIDE["prix_onduleur_kW"], D.HYBRIDE["prix_gasoil"]):
        src = " ".join(str(en.get("source_prix") or "").split()) or "Saisi, source non indiquée"
        for l in D.SOURCES_ENERGIE:
            if l[1] in ("HYBRIDE","ONDULEUR"): l[2] = src
            if l[0] == "Prix du gasoil": l[1], l[2] = f"{prix['prix_gasoil']} FCFA/l", src
    D.MODULE.update(Wc=prix["module_Wc"], V=prix["module_V"], prix=prix["module_prix"]); D.HYBRIDE.update(prix_batterie=prix["prix_batterie"], prix_onduleur_kW=prix["prix_onduleur_kW"], prix_gasoil=prix["prix_gasoil"])
    lo, hi = max(1, math.ceil(260/D.MODULE["V"])), int(560//D.MODULE["V"]); D.HYBRIDE["modules_serie"] = (lo, hi)
    D.PVC_PN16.update({125:(106.6,9.2,11000),140:(119.4,10.3,13000),160:(136.4,11.8,16000)}); D.MOTEURS_kW[:] = [.55,.75,1.1,1.5,2.2,3.,4.,5.5,7.5,9.2,11,13,15,18.5,22,30]; D.GROUPES_kVA[:] = [5,8,10,15,20,25,30,40,50,60,80,100,130,160,200]
    D.FORAGES[:] = fo; D.ALTITUDES_MNT = mnt; D.CONFORMITE.clear(); D.CONFORMITE.update(conf); ra = j.get("rapport") or {}
    D.RAPPORT.update(titre=f"Adduction d'eau potable simplifiée de {nom}", lieu=" ".join(str(j.get("lieu") or "Burkina Faso").split())[:160], logo=None, **{k: " ".join(str(ra.get(k) or "").split())[:90] or ("A" if k == "indice" else "À compléter") for k in ("maitre_ouvrage","bureau","auteur","verificateur","reference","indice")})

def controle_general(p):
    """Contrôles de cohérence qui remplacent l'audit du mémoire."""
    a = []; F = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
    nus = [NOMS.get(k) or D.LIBELLES.get(k, k) for k, l in D.ENTREES.items() if k not in D.CHOIX and any(s == "SOURCE NON INDIQUÉE" for _, s in l)]
    nus += [x["nom"] for x in D.FORAGES if x["source"] == "SOURCE NON INDIQUÉE"]
    if nus: a.append(f"SOURCES ABSENTES ({len(nus)}) : " + ", ".join(nus))
    for t, x, y, L, _ in D.TUYAUX:
        d = math.dist(D.XY[x], D.XY[y])
        if L < .98*d: a.append(f"CONDUITE {t} ({x} à {y}) : longueur de {F(L,1)} m, plus courte que la ligne droite de {F(d,1)} m")
        if d and L > 2*d and d > 30: a.append(f"CONDUITE {t} ({x} à {y}) : longueur de {F(L,1)} m, plus du double de la ligne droite")
    zs = [z for z, _ in D.NOEUDS.values()]
    if max(zs)-min(zs) > 60: a.append(f"ALTITUDES : {F(max(zs)-min(zs),1)} m d'écart entre les nœuds, à relire")
    q, h = sum(d for _, d in D.NOEUDS.values()), D.ENTREES
    if all(len(h[k]) == 1 for k in ("population_ref","annee_ref","horizon","taux","taux_desserte","conso_l_hab_j","coef_pertes","coef_pj","coef_ph")):
        from outils import Projet
        x = Projet().calculer_besoins()["pointe_horaire_ls"]
        if q < x-.005: a.append(f"DÉBITS DU RÉSEAU : {F(q)} l/s aux bornes, moins que la pointe horaire de {F(x)} l/s")
    return a

def charger(chemin):
    with open(chemin, encoding="utf-8") as f: j = json.load(f)
    appliquer(j); return j
