"""Contrôle de conformité : chaque règle cite son texte, son article, et dit si le texte a été lu.
Un contrôle automatique aide l'ingénieur ; il ne vaut pas avis de l'administration."""
import math
import dossier_kpuere as D

LU, COPIE, NON_LU = "Lu sur le fac-similé officiel", "Lu par extraction automatique d'une copie FAOLEX, à relire", "TEXTE NON CONSULTÉ"
TEXTES = {
 "D2019": dict(nom="Décret n° 2019-0204/PRES/PM/MEA/MINEFID/MATDC/MS du 13 mars 2019", objet="Normes, critères et indicateurs d'accès à l'eau potable", url="https://faolex.fao.org/docs/pdf/bkf213260.pdf", etat=LU),
 "A2005": dict(nom="Arrêté conjoint n° 0019/MAHRH/MS du 5 avril 2005", objet="Normes de potabilité (valeurs guides de l'OMS, 2e édition)", url="https://faolex.fao.org/docs/pdf/bkf53276.pdf", etat=COPIE),
 "D2004": dict(nom="Décret n° 2004-582/PRES/PM/MAHRH/MFB", objet="Périmètres de protection de l'eau destinée à la consommation", url="https://faolex.fao.org/docs/pdf/bkf49888.pdf", etat=COPIE),
 "D2026": dict(nom="Décret adopté en Conseil des ministres le 22 octobre 2026 (numéro à compléter)", objet="Nouvelle nomenclature des ouvrages soumis à autorisation ou à déclaration ; relit le décret n° 2005-187", url="https://burkina24.com/2026/10/22/compte-rendu-du-conseil-des-ministres-du-jeudi-22-octobre-2026/", etat=NON_LU+", seul le compte rendu du Conseil a été lu"),
 "D2005": dict(nom="Décret n° 2005-187/PRES/PM/MAHRH/MCE du 4 avril 2005", objet="Ancienne nomenclature, en cours de remplacement", url="https://faolex.fao.org/docs/pdf/bkf53271.pdf", etat=COPIE),
 "PNAEP": dict(nom="Programme national d'AEP 2016-2030", objet="Hypothèses de planification, sans valeur de norme", url="https://www.pseau.org/outils/ouvrages/mea_PN_AEP_2016_2030.pdf", etat=COPIE),
}
# Décret 2019-0204, annexe 2 : (ménages par point de livraison, l/jour/personne) ; distance de 500 m et collecte de moins de 30 min pour les bornes-fontaines
ANNEXE2 = {"borne-fontaine": {"rural": (50, 25), "urbain 1": (60, 25), "urbain 2": (60, 25)}, "branchement": {"rural": (1.5, 40), "urbain 1": (1.2, 60), "urbain 2": (1.4, 50)}}
ANALYSES = [("arsenic_mg_l","Arsenic",.01,"mg/l"),("fluorures_mg_l","Fluorures",1.5,"mg/l"),("nitrates_mg_l","Nitrates",50,"mg/l"),("nitrites_mg_l","Nitrites",3,"mg/l"),("ecoli_100ml","E. coli",0,"pour 100 ml")]
F = lambda x, n=2: (f"{x:,.{n}f}".rstrip("0").rstrip(".") if n and "." in f"{x:.{n}f}" else f"{x:,.0f}").replace(",", "\u00a0").replace(".", ",")
OK, LIM, NON, VER, INF = "CONFORME", "LIMITE", "NON CONFORME", "À VÉRIFIER", "INFORMATION"

def controler(p):
    c, r, R = D.CONFORMITE, p.r, []; b, q, FO = r["calculer_besoins"], p.debit(), p.forages(); qm = min(x["debit"] for x in FO); mil = c.get("milieu", "rural"); men, dot = ANNEXE2["borne-fontaine"][mil]
    def add(id_, exigence, valeur, statut, texte, article, suite=""): R.append(dict(id=id_, exigence=exigence, valeur=valeur, statut=statut, texte=texte, article=article, suite=suite))
    conso = p.val("conso_l_hab_j"); besoin = b["pointe_m3j"]*dot/conso; h = besoin/q
    add("C1", f"Au moins {dot} l par jour et par personne à la borne-fontaine", f"{F(conso)} l/j/personne", OK if conso >= dot else NON, "D2019", "art. 6 et annexe 2, niveau 2",
        "" if conso >= dot else f"Avec {dot} l, le jour de pointe demande {F(besoin,1)} m³ et {F(h,1)} h de pompage" + (" : impossible avec cette ressource." if h > 24 else "."))
    bf = [n for n, (z, d) in D.NOEUDS.items() if d > 0]; m = b["desservie"]/c["taille_menage"]/len(bf); il_faut = math.ceil(b["desservie"]/c["taille_menage"]/men)
    add("C2", f"Au plus {men} ménages par point de livraison", f"{F(m,0)} ménages par borne ({len(bf)} bornes, {F(c['taille_menage'],1)} personnes par ménage)", OK if m <= men else NON, "D2019", "art. 6 et annexe 2, niveau 2", "" if m <= men else f"Il faudrait {il_faut} bornes, ou des branchements particuliers.")
    d = c.get("distance_max_m"); ds = c.get("distance_source") or ""; est = "repérées" in ds
    add("C3", "Borne à 500 m au plus de l'habitation", f"{F(d,0)} m"+(f" ({ds})" if ds else "") if d is not None else "non renseignée", VER if d is None or (est and d <= 500) else OK if d <= 500 else NON, "D2019", "art. 6 et annexe 2, niveau 2", "Mesurer la distance de l'habitation la plus éloignée." if d is None else "Distance estimée sur des maisons repérées à distance : à confirmer sur le terrain." if est and d <= 500 else "" if d <= 500 else "Ajouter ou déplacer une borne, ou prévoir un point d'eau séparé pour les maisons isolées.")
    add("C4", "Collecte de l'eau en moins de 30 minutes, attente comprise", "à mesurer sur le terrain", VER, "D2019", "art. 6 et annexe 2, niveau 2")
    P = r["simuler_reseau"]["P_min_m"]
    add("C5", "Pression de service d'au moins 10 m d'eau", f"{F(P)} m au nœud {r['simuler_reseau']['noeud_critique']}", NON if P < 9.95 else LIM if P < 10.5 else OK, "D2019", "art. 4 et annexe 1, AEPS", "" if P >= 10.5 else "Relever la cuve ou augmenter un diamètre.")
    add("C6", "Forage d'au moins 5 m³/h, « en général »", " ; ".join(f"{F(x['debit'])} m³/h" for x in FO), NON if qm < 5 else LIM if qm < 5.25 else OK, "D2019", "art. 4 et annexe 1, AEPS", "" if qm >= 5.25 else "Confirmer le débit par un essai de pompage de longue durée.")
    an = c.get("analyses") or {}
    for k, nom, lim, u in ANALYSES:
        x = an.get(k); add("C7", f"{nom} : {F(lim)} {u} au plus" if lim else f"{nom} : absence {u}", "analyse absente" if x is None else f"{F(x,3)} {u}", VER if x is None else OK if x <= lim else NON, "A2005", "art. 2 et annexe OMS ; décret 2019-0204, art. 3", "" if x is not None and x <= lim else "Faire analyser l'eau de chaque forage." if x is None else "Traitement ou autre ressource : ne pas distribuer.")
    cl = c.get("perimetre_cloture")
    add("C8", "Périmètre de protection immédiate, clôturé et acquis par le maître d'ouvrage", {"oui":"prévu","non":"non prévu"}.get(cl, "non renseigné"), {"oui":OK,"non":NON}.get(cl, VER), "D2004", "art. 2, 3 et 5", "" if cl == "oui" else "Prévoir la clôture et le foncier au devis.")
    s = 5 if c.get("geologie", "socle") == "socle" else 10
    add("C9", "Déclaration ou autorisation du prélèvement", " ; ".join(f"{F(x['debit'])} m³/h" for x in FO)+", en zone " + ("de socle" if s == 5 else "sédimentaire"), VER, "D2026", "rubriques à lire dans le nouveau texte", f"L'ancien décret de 2005 (rubriques 3.1.1.1 et 3.1.1.2) donnait : {'déclaration' if q <= s else 'autorisation'} pour {F(q)} m³/h au total, seuil {s} m³/h. Le nouveau texte durcit certains régimes : consulter la direction régionale chargée de l'eau.")
    pb = b["desservie"]/len(bf); add("C10", "Repère de planification : 500 personnes par borne-fontaine", f"{F(pb,0)} personnes", INF, "PNAEP", "milieu rural, planification", "Le décret de 2019 est plus exigeant et postérieur.")
    n = {x: sum(y["statut"] == x for y in R) for x in (NON, LIM, VER, OK)}
    return dict(regles=R, non_conformes=n[NON], limites=n[LIM], a_verifier=n[VER], conformes=n[OK], besoin_dotation_reglementaire_m3j=round(besoin, 1), heures_dotation_reglementaire=round(h, 1),
                avertissement="Contrôle d'aide, sans valeur d'avis officiel")
