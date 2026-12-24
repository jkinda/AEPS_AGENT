"""Input data for one project, each value with its source.
A LIST of candidates means the source document contradicts itself: no tool may use
that input until an engineer has decided. Copy this file to start another project."""

ENTREES = {
    "population_ref":      [(2092, "p. 24, RGPH 2019")],
    "annee_ref":           [(2019, "p. 24")],
    "horizon":             [(2040, "p. 26")],
    "taux":                [(0.0268, "p. 24, taux régional Sud-Ouest 2006-2019")],
    "taux_desserte":       [(0.80, "p. 25, étude de faisabilité")],
    "conso_l_hab_j":       [(17, "p. 25, étude de faisabilité")],
    "coef_pertes":         [(1.1, "p. 26")],
    "coef_pj":             [(1.2, "p. 26")],
    "coef_ph":             [(2.5, "p. 26")],
    "heures_pompage":      [(8.5, "p. 26 : 6 h solaires et 2,5 h de groupe")],
    "heures_solaire":      [(6, "p. 26")],
    "debit_forage_m3h":    [(5.00, "p. 26, 28, 30"), (5.17, "p. 11, 33, 34, 48 et devis p. 54")],
    "niveau_dynamique_m":  [(25.29, "p. 26")],
    "cote_forage_m":       [(267.75, "p. 29 (tableau 8), 30, 40"), (199.75, "p. 11, 26, 29")],
    "longueur_refoul_m":   [(1200, "p. 28, 39 (tableaux)"), (5000, "p. 11, 30, 48 et devis p. 57")],
    "cote_trop_plein_m":   [(292.44, "p. 29")],
    "coef_singulieres":    [(1.2, "p. 26")],
    "hazen_williams":      [(150, "p. 26")],
    "volume_reservoir_m3": [(20, "p. 37")],
    "irradiation":         [(5.6, "p. 34, mois le plus défavorable")],
    "rendement_chaine":    [(0.37, "p. 34")],
    "rendement_pompe":     [(0.55, "p. 33")],
    "pression_min_m":      [(10, "p. 44")],
    # --- tank structure and foundations (annex 3, PDF pages 88 to 100) ---
    "poteau_ep_mm":        [(4, "annexe 3, PDF p. 91 et 93, calcul"), (5, "annexe 3, PDF p. 88, fiche de données")],
    "contreventement":     [("oui", "supposé par le coefficient de flambement 0,7, PDF p. 94, mais aucun contreventement n'est décrit"), ("non", "supposé par les moments en console, PDF p. 90")],
    "vent_q_daN_m2":       [(50.69, "annexe 3, PDF p. 90, valeur utilisée dans le calcul"), (70, "annexe 3, PDF p. 90, valeur annoncée dans le texte")],
    "sol_ELU_MPa":         [(0.20, "annexe 3, PDF p. 97, valeur courante pour argile ferme : AUCUNE étude de sol")],
    # --- generator: ASSUMPTIONS, not in the thesis unless stated ---
    "groupe_surcharge":    [(2.0, "p. 34, coefficient 2 du mémoire pour le démarrage")],
    "groupe_declassement": [(0.95, "HYPOTHÈSE : déclassement dû à la chaleur, à confirmer par le fabricant")],
    "gasoil_l_kWh":        [(0.35, "HYPOTHÈSE : consommation à charge partielle, à confirmer par le fabricant")],
}

# hour block start, end, hourly coefficient (p. 36)
PROFIL = [(0,6,.1),(6,8,3),(8,11,1.2),(11,14,1),(14,18,2),(18,20,1.5),(20,22,.1),(22,24,.1)]

# outer diameter: (inner mm, wall mm, price FCFA/m). 63 and 75 from p. 28-29; 90 and 110 walls: CHECK with supplier
PVC_PN16 = {63:(53.6,4.7,6000), 75:(64.0,5.5,7000), 90:(76.8,6.6,8000), 110:(93.8,8.1,9000)}

# Only pump documented in the thesis (p. 31 and annex 2)
POMPE = {"nom":"Grundfos SP 5A-38","courbe":[(5,155),(6,115)],"etages":38,"P2_kW":4.0}
MODULE = {"Wc":320,"V":38.5,"onduleur_V":(530,750),"prix":195000+85000}

# Bill of quantities, excl. tax (p. 54-58), items the design does not change
COUT_FIXE = 139_739_500 - 35_000_000 - 15*(195_000+85_000)
TVA = .18

RESERVOIR = ("CE", 290.6)
NOEUDS = {"N1":(276.34,0),"N2":(276.15,0),"BF6":(277.88,.4),"N3":(277.73,0),"N4":(275.71,0),"N5":(276.24,0),
 "N6":(273.91,0),"N7":(270.17,0),"N8":(267.36,0),"N9":(266.26,0),"N10":(265.8,0),"N11":(263.63,0),"N12":(263.63,0),
 "BF4":(263.56,.4),"N13":(273.29,0),"N14":(276.07,0),"N15":(275.47,0),"N16":(273.26,0),"N17":(274.29,0),
 "BF1":(275.81,.4),"BF3":(269.9,.4),"BF5":(266.93,.4),"N18":(266.76,0),"N19":(266.6,0),"BF2":(273.42,.4)}
# Lengths and diameters: p. 39. Connections: read from figure 7 (p. 44) and matched on flow and head.
TUYAUX = [("T1","CE","N1",164.3,67.8),("T2","N1","N2",195.88,67.8),("T3","N2","N13",130.93,67.8),("T4","N13","N14",126.77,67.8),
 ("T5","N14","N4",18.72,67.8),("T6","N4","N5",90.79,67.8),("T7","N5","N15",53.06,57),("T8","N15","N16",92.45,57),
 ("T9","N16","BF2",10.23,57),("T10","N5","N6",162.67,57),("T11","N6","N17",133.61,57),("T12","N17","BF1",89.32,57),
 ("T13","N6","N7",338.71,57),("T14","N7","BF3",101.1,57),("T15","N7","N8",254.72,57),("T16","N8","N9",165.73,57),
 ("T17","N9","N19",51.16,57),("T18","N19","N18",56.15,57),("T19","N18","BF5",21.55,57),("T20","N9","N10",43.81,57),
 ("T21","N10","N11",448.22,57),("T22","N11","N12",144.45,57),("T23","N12","BF4",54.09,57),
 ("T25","N3","N14",108.15,67.8),("T26","N2","BF6",102.32,67.8),("T27","BF6","N3",39.57,67.8)]

# What the thesis states, used only to audit it: node -> (altitude, head, pressure), p. 40-41
NOEUDS_DECLARES = {"N0":(267.75,290.1,13.21),"N1":(276.34,289.5,13.14),"N2":(276.15,288.1,11.97),"BF6":(277.88,287.9,10.01),
 "N3":(277.73,287.8,10.11),"N4":(275.71,287.6,11.92),"N5":(276.24,287.2,10.94),"N6":(273.91,285.9,12.03),"N7":(270.17,284.4,14.27),
 "N8":(267.36,283.9,16.54),"N9":(266.26,283.6,17.29),"N10":(265.8,283.5,17.73),"N11":(263.63,283.3,19.64),"N12":(263.63,283.2,19.55),
 "BF4":(263.56,283.2,19.59),"N13":(273.29,287.9,14.63),"N14":(276.07,287.7,11.65),"N15":(275.47,287.2,11.68),"N16":(273.26,287.1,13.83),
 "N17":(274.29,285.9,11.58),"BF1":(275.81,285.8,10.0),"BF3":(269.9,284.4,14.48),"BF5":(266.93,283.5,16.55),"N18":(266.76,283.5,16.73),
 "N19":(266.6,283.5,16.92),"BF2":(273.42,287.1,13.67)}
DECLARE = {"vitesse_ms":0.45,"J_texte":3.5,"J_tableau":1.074,"HMT":139,"modules_calcul":18,"modules_devis":15,"HMT_devis":110,
           "Qe_reservoir":6.545,"somme_profil":24}

# Seen by a human reader, not detected by the code
REMARQUES = ["Annexe 3 : les trois dernières captures Robot portent le titre « AEPS DE BOUSSOUKOULA », un autre projet",
             "Annexe 3 : la note du château annonce de l'acier S355 mais calcule avec 235 MPa, et cite le fuel comme liquide stocké"]

CHATEAU = dict(D=3.0, H=2.83, h_cone=.6, e_tole=5, sous_cuve=11.0, d_poteau=320, n=3, R=1.5, plateforme_kg=290.88, equip_kg=500, exploit_kg=100,
               fy=235, fu=340, E=210000, kh=1.10, ks=1.3, delta=.8)
EPAISSEURS = [4, 5, 6.3, 8, 10, 12.5]          # mm, usual tube walls: CHECK availability
SEMELLE = dict(h=.40, fut=.65, h_fut=.60, sol_sur=.50, gamma_c=24.53, gamma_s=20, tan_delta=.58, enrobage=.05, fe=400)
MOTEURS_kW = [.55,.75,1.1,1.5,2.2,3.0,4.0,5.5,7.5]
MOTEUR_REF = dict(kW=4.0, I=9.6, cosphi=.85, demarrage=5.0)   # MS4000, PDF p. 76, at 400 V; other sizes scaled from it
GROUPES_kVA = [5,8,10,15,20,25,30,40]
NOTE_ORIGINALE = dict(A_cm2=158.84, d=32, di=31.2, volume=22.83, qdyn=55.78)
# Plan coordinates read on figure 7 (pixels; about 1.43 m per pixel). No georeference.
XY = {"CE":(118,305),"N1":(234,305),"N2":(241,441),"BF6":(312,432),"N3":(340,427),"N14":(331,503),"N4":(328,515),"N13":(247,534),"N5":(385,486),
 "N15":(375,522),"N16":(416,573),"BF2":(422,569),"N6":(493,449),"N17":(494,354),"BF1":(431,352),"N7":(703,338),"BF3":(742,397),"N8":(857,246),
 "N9":(964,201),"N10":(987,179),"N11":(1268,39),"N12":(1298,136),"BF4":(1336,137),"N19":(975,235),"N18":(978,274),"BF5":(964,275)}

# Textes et bornes de la fenêtre de décision. Les bornes ne servent qu'à repérer une faute de frappe ou d'unité.
LIBELLES = {"debit_forage_m3h":"Débit d'exploitation du forage","cote_forage_m":"Cote du terrain au forage","longueur_refoul_m":"Longueur du refoulement",
 "poteau_ep_mm":"Épaisseur des poteaux du château","contreventement":"Tour contreventée","vent_q_daN_m2":"Pression de base du vent"}
UNITES = {"debit_forage_m3h":"m³/h","cote_forage_m":"m","longueur_refoul_m":"m","poteau_ep_mm":"mm","vent_q_daN_m2":"daN/m²"}
PLAGES = {"debit_forage_m3h":(.5,50),"cote_forage_m":(150,292),"longueur_refoul_m":(10,20000),"poteau_ep_mm":(3,20),"vent_q_daN_m2":(30,200)}
IMPACT = {"debit_forage_m3h":"Ce débit fixe le volume journalier, la conduite, la pompe et la durée de pompage. Preuve attendue : essai de pompage.",
 "cote_forage_m":"Cette cote change la hauteur de pompage de 68 m au plus, donc la pompe et le champ solaire. Preuve attendue : nivellement.",
 "longueur_refoul_m":"Cette longueur change les pertes de charge et le premier poste du devis. Preuve attendue : tracé levé.",
 "poteau_ep_mm":"Elle décide de la résistance des poteaux. Preuve attendue : plan d'atelier ou mesure.",
 "contreventement":"Sans contreventement, la tour peut être dangereuse. Preuve attendue : plan montrant le contreventement.",
 "vent_q_daN_m2":"Elle change l'effort dans les poteaux et le soulèvement des semelles. Preuve attendue : règlement de vent retenu."}

# --- Page de garde du rapport : À REMPLIR. logo = chemin d'une image PNG ou JPG, ou None ---
RAPPORT = dict(titre="Adduction d'eau potable simplifiée de Kpuéré", sous_titre="Rapport d'avant-projet", lieu="Commune de Kpuéré, province du Noumbiel, région du Djôrô, Burkina Faso",
 maitre_ouvrage="À compléter", bureau="À compléter", auteur="À compléter", verificateur="À compléter", reference="À compléter", indice="A", logo=None)
# Postes du devis initial hors conduite de refoulement et modules solaires (p. 54 à 58), FCFA HT
POSTES = [("Amenée, installation et repli",6_000_000),("Captage et équipements d'exhaure",19_450_000),("Énergie solaire, hors modules",5_937_500-15*280_000),("Énergie thermique",21_165_000),
 ("Réservoir",13_050_000),("Conduites, hors refoulement",49_519_000-35_000_000),("Robinetterie et bouchons",1_618_000),("Points de desserte",15_000_000),("Essais, local et clôture",8_000_000)]

# --- Énergie hybride. Prix du gasoil : prix officiel. Tout le reste est HYPOTHÈSE, à remplacer par des devis et des fiches de fabricants ---
IMPORT = 1.5                                    # HYPOTHÈSE : transport, douane, pose, appliqué aux prix publics européens
EURO = 655.957
HYBRIDE = dict(rend_champ=.72, rend_moteur=.85,  # p. 34 : modules 0,8 x câblage 0,9 ; moteur 0,85
 rend_variateur=.96, rend_onduleur=.95, rend_batterie=.92, profondeur=.80, regime_max=.5, reprise=.25, seuil_pompe=.35,
 batterie_kWh=5.12, onduleurs_kW=[5,6,8,10,12], ratio_pv=1.3, modules_serie=(7,14), jour_couvert=.5, cosphi_groupe=.8, gasoil_l_kWh=.35,
 prix_batterie=round(1158*EURO*IMPORT,-4), prix_onduleur_kW=round(2350/12*EURO*IMPORT,-3),
 prix_gasoil=750, entretien_groupe_h=500, vie_batterie_ans=12, cycles_batterie=6000, duree_ans=15, actualisation=.05)
GASOIL_SANS_SUBVENTION = 1050
SOURCES_ENERGIE = [["Prix du gasoil","750 FCFA/l","Prix officiel depuis le 10 août 2026"],["Gasoil sans subvention","1 050 FCFA/l","Coût réel annoncé par la Primature, août 2026"],
 ["Batterie LiFePO4 de 5,12 kWh","HYBRIDE","Prix public européen de 1 158 euros, majoré de 50 % (hypothèse)"],["Onduleur hybride 48 V triphasé","ONDULEUR","Prix public européen de 2 350 euros pour 12 kW, majoré de 50 % (hypothèse)"],
 ["Profondeur de décharge, durée de vie","80 %, 12 ans","Hypothèse, 6 000 cycles au plus"],["Entretien du groupe","500 FCFA/h","Hypothèse"],["Pompe sans batterie","seuil de 35 %","Hypothèse : vitesse variable, aucun débit sous ce seuil de puissance"],["Jours couverts","1 jour sur 5","Hypothèse : moitié de l'irradiation, même moyenne"],["Étude économique","15 ans, 5 %","Hypothèse, actualisation hors inflation"]]
INSOLATION_AOUT_H = 170/31                      # Gaoua, 1991-2020 (climatsetvoyages.com) : 170 h de soleil en août
LATITUDE = 9.474                                # p. 14 du mémoire : 9°28'25" N
# Un choix de projet n'est pas une contradiction du dossier : il se décide APRÈS comparaison des variantes.
CHOIX = {"couverture_solaire_pct"}
ENTREES["couverture_solaire_pct"] = [(70,"option : plus de groupe"),(90,"option : groupe en appoint"),(100,"option : groupe en secours seulement")]
LIBELLES["couverture_solaire_pct"] = "Part minimale du pompage assurée par le soleil et les batteries"; UNITES["couverture_solaire_pct"] = "%"; PLAGES["couverture_solaire_pct"] = (0,100)
IMPACT["couverture_solaire_pct"] = "Ce choix fixe le nombre de modules et de batteries, et la consommation de gasoil. Justification attendue : budget, accès au carburant, maintenance."

# --- Identité du projet et données de conformité. nouveau.py remplace ces valeurs pour un autre village ---
NOM, KPUERE, GROUPE_DEVIS, PIXELS, SEUIL_IRR = "Kpuéré", True, 15, 1.43, None
CONFORMITE = dict(milieu="rural", taille_menage=5.6, geologie="socle", distance_max_m=None, perimetre_cloture=None, analyses={})   # 5,6 : RGPH 2019, milieu rural

# --- Forages en plus du premier : dict(nom, debit, niveau, cote, longueur, source). Chacun a sa pompe et sa conduite jusqu'à la cuve ---
FORAGES, ETAPES, ALTITUDES_MNT = [], None, 0
