# Note de calcul provisoire : AEPS de Kpuéré

**Projet de note à vérifier et à signer par un ingénieur.** Les chiffres viennent des outils de calcul, pas du modèle de langage.

## Alertes

- RESSOURCE : le forage couvre 65 % de la pointe ; il faudrait 13,1 h de pompage par jour.
- REFOULEMENT : vitesse 0,43 m/s, risque de dépôts.
- RÉSEAU : pression de 9,99 m au nœud BF1, aucune marge.
- GROUPE : 20 kVA en démarrage direct, 8 kVA si la pompe démarre toujours par variateur ; le devis garde 15 kVA.
- SOLEIL : la couverture tombe de 98 à 86 % si l'irradiation vaut 4,9 et non 5,6 kWh/m²/j.
- BATTERIES : prix, durée de vie et rendement sont des hypothèses ; un local ventilé et ombragé est nécessaire.
- SOL : contrainte admissible supposée, aucune étude géotechnique.

## Décisions de l'ingénieur

- **debit_forage_m3h** = 5.0 (confirme [document : p. 26, 28, 30])
- **cote_forage_m** = 199.75 (confirme [document : p. 11, 26, 29])
- **longueur_refoul_m** = 5000.0 (confirme [document : p. 11, 30, 48 et devis p. 57])
- **poteau_ep_mm** = 5.0 (confirme [document : annexe 3, PDF p. 88, fiche de données])
- **contreventement** = oui (confirme [document : supposé par le coefficient de flambement 0,7, PDF p. 94, mais aucun contreventement n'est décrit])
- **vent_q_daN_m2** = 50.69 (confirme [document : annexe 3, PDF p. 90, valeur utilisée dans le calcul])
- **couverture_solaire_pct** = 90.0 (confirme [option : groupe en appoint])

## Calculer besoins

| Grandeur | Valeur |
|---|---|
| population | 3646 |
| desservie | 2917 |
| demande_m3j | 49.6 |
| production_m3j | 54.5 |
| pointe_m3j | 65.46 |
| pointe_horaire_ls | 1.89 |

## Verifier ressource

| Grandeur | Valeur |
|---|---|
| volume_m3j | 42.5 |
| couverture_pct | 65 |
| heures_necessaires | 13.1 |
| suffisante | False |

## Dimensionner refoulement

| Grandeur | Valeur |
|---|---|
| choix | DE = 75, V_ms = 0.43, J_m_km = 3.32, pertes_m = 19.9, surpression_m = 18.1, P_max_bar = 10.9, cout_FCFA = 35000000.0 |
| regle | smallest DE with J <= 5 m/km and P <= PN16 |
| alerte | V below 0.5 m/s: risk of deposits, engineer to accept or change DE |

## Dimensionner pompe

| Grandeur | Valeur |
|---|---|
| H_geo_m | 117.98 |
| HMT_m | 137.9 |
| P_arbre_kW | 3.42 |
| pompe_verifiee | Grundfos SP 5A-38 |
| H_pompe_m | 155 |
| avis | suitable |
| etages_indicatifs | 38 |

## Dimensionner solaire

| Grandeur | Valeur |
|---|---|
| Pc_Wc | 5441 |
| modules | 18 |
| champ_Wc | 5760 |
| tension_V | 693 |
| serie_unique_ok | True |
| contrainte | power |

## Dimensionner reservoir

| Grandeur | Valeur |
|---|---|
| volume_theorique_m3 | 12.4 |
| volume_retenu_m3 | 20 |
| suffisant | True |
| hypothese | pumping 13.1 h/day from 05:00 at 5.0 m3/h, profile normalised to 24 h |

## Simuler reseau

| Grandeur | Valeur |
|---|---|
| noeud_critique | BF1 |
| P_min_m | 9.99 |
| P_max_m | 19.63 |
| V_min | 0.16 |
| V_max | 0.66 |
| conforme | True |
| marge_m | -0.01 |
| ecart_max_au_memoire_m | 0.02 |

## Dimensionner groupe

| Grandeur | Valeur |
|---|---|
| moteur_kW | 4.0 |
| S_marche_kVA | 6.7 |
| S_demarrage_direct_kVA | 33.3 |
| S_requise_kVA | 17.5 |
| groupe_kVA | 20 |
| heures_par_jour_pointe | 7.1 |
| gasoil_L_jour_pointe | 14.0 |
| autonomie_cuve_1000L_jours | 71 |
| remarque | direct-on-line start; a soft starter or the pump inverter would allow a smaller set: ask the manufacturer |

## Comparer variantes energie

| Grandeur | Valeur |
|---|---|
| P_electrique_kW | 4.19 |
| heures_pointe | 13.1 |
| energie_jour_pointe_kWh | 54.9 |

## Dimensionner hybride

| Grandeur | Valeur |
|---|---|
| couverture_demandee_pct | 90.0 |
| modules | 45 |
| champ_kWc | 14.4 |
| chaines | 5 |
| modules_par_chaine | 9 |
| tension_chaine_V | 346 |
| batteries | 4 |
| stockage_kWh | 20.5 |
| stockage_utile_kWh | 16.4 |
| autonomie_batteries_h | 3.6 |
| onduleurs | 1 |
| onduleur_kW | 12 |
| P_electrique_kW | 4.19 |
| couverture_pointe_pct | 98 |
| couverture_annuelle_pct | 96 |
| debut_pompage_h | 5.5 |
| fin_pompage_h | 18.5 |
| volume_reservoir_requis_m3 | 12.4 |
| reservoir_suffisant | True |
| groupe_kVA | 8 |
| groupe_charge_pct | 65 |
| groupe_direct_kVA | 20 |
| gasoil_L_an | 209 |
| heures_groupe_an | 142 |
| gasoil_L_jour_couvert | 9.8 |
| heures_groupe_jour_couvert | 6.7 |
| vie_batterie_ans | 12 |
| investissement | 19476000 |
| exploitation_an | 227786 |
| global_actualise | 22475137 |
| irradiation_prudente | 4.9 |
| couverture_irradiation_prudente_pct | 86 |
| global_gasoil_sans_subvention | 23125365 |
| global_batteries_plus_50 | 25072535 |

## Estimer cout

| Grandeur | Valeur |
|---|---|
| HT | 155015500 |
| TTC | 182918290 |
| TTC_sans_batterie | 165883810 |
| energie_HT | 19476000 |
| par_personne | 62708 |
| reserve | unit prices of the initial study, not updated; pump, cable and generator lines also unchanged |

## Verifier chateau

| Grandeur | Valeur |
|---|---|
| poids_acier_kN | 41.1 |
| eau_kN | 211.1 |
| volume_utile_m3 | 21.42 |
| vent_total_kN | 12.1 |
| moment_base_kNm | 107.8 |
| poteau | 320 x 5.0 mm |
| A_cm2 | 49.5 |
| elancement_reduit | 1.05 |
| chi | 0.51 |
| classe3 | True |
| verifications | [('1.35G+1.35Q+1.5W', 185.3, 4.2, 0.37), ('1.35G+1.35Q', 113.5, 0.0, 0.19), ('0.9G+1.5W, cuve vide', 84.2, 4.2, 0.19)] |
| taux_max | 0.37 |
| virole_requise_mm | 1.34 |
| virole_prevue_mm | 5 |
| conforme | True |
| epaisseur_mini_mm | 4 |

## Dimensionner fondations

| Grandeur | Valeur |
|---|---|
| semelle_2m_conforme | True |
| motif_2m | None |
| B_retenu_m | 2.0 |
| h_m | 0.4 |
| sol_ELU_kPa | 200.0 |
| contrainte_sol_kPa | 75 |
| beton_m3_total | 5.56 |
| acier_cm2_m | 4.42 |
| ferraillage | HA12, e = 20 cm, 2 sens |

## Produire plans

| Grandeur | Valeur |
|---|---|
| dossier | plans |
| fichiers | ['01_chateau.dxf', '02_semelle.dxf', '03_reseau.dxf', '04_synoptique.dxf', 'plans_provisoires.pdf'] |
| statut | provisional, not for construction |

## Points relevés dans le dossier

- CONTRADICTION debit_forage_m3h : 5.0 (p. 26, 28, 30) / 5.17 (p. 11, 33, 34, 48 et devis p. 54)
- CONTRADICTION cote_forage_m : 267.75 (p. 29 (tableau 8), 30, 40) / 199.75 (p. 11, 26, 29)
- CONTRADICTION longueur_refoul_m : 1200 (p. 28, 39 (tableaux)) / 5000 (p. 11, 30, 48 et devis p. 57)
- CONTRADICTION poteau_ep_mm : 4 (annexe 3, PDF p. 91 et 93, calcul) / 5 (annexe 3, PDF p. 88, fiche de données)
- CONTRADICTION contreventement : oui (supposé par le coefficient de flambement 0,7, PDF p. 94, mais aucun contreventement n'est décrit) / non (supposé par les moments en console, PDF p. 90)
- CONTRADICTION vent_q_daN_m2 : 50.69 (annexe 3, PDF p. 90, valeur utilisée dans le calcul) / 70 (annexe 3, PDF p. 90, valeur annoncée dans le texte)
- NŒUD N0 : charge 290,1 - altitude 267,75 = 22,35 m, mais le tableau donne 13,21 m (altitude cohérente avec le tableau : 276,89 m)
- REFOULEMENT DE 63 à 5 m³/h : le recalcul donne V = 0,62 m/s et J = 7,9 m/km ; le document donne V = 0,45, J = 3,5 (texte) et 1,074 (tableau)
- PROFIL DE CONSOMMATION : la somme des coefficients vaut 24,6 h au lieu de 24
- TABLEAU DU RÉSERVOIR : il suppose 6,5 m³/h pendant 10 h, plus que le débit du forage et que les 8,5 h de pompage admises ailleurs
- DEVIS : il garde 15 modules et une HMT de 110 m ; le calcul du document donne 18 modules et 139 m
- RENDEMENT DE LA CHAÎNE SOLAIRE : 0,8 x 0,9 x 0,85 x 0,55 = 0,337, et non 0,37 ; le champ du mémoire est sous-estimé de 10 %
- IRRADIATION : 5,6 kWh/m²/j annoncés pour le mois le plus défavorable ; les heures de soleil de Gaoua en août donnent environ 4,9 (formule d'Ångström, plan horizontal)
- POTEAUX DU CHÂTEAU : section annoncée 158,84 cm², valeur exacte 39,71 cm², soit une surestimation de 4 fois (π au lieu de π/4)
- POTEAUX DU CHÂTEAU : flambement calculé avec K = 0,7 (têtes tenues) mais flexion en console libre ; flexion et compression ne sont jamais combinées
- VOLUME DE LA CUVE : 22,83 m³ compte le cône du toit comme de l'eau ; le volume jusqu'au trop-plein est de 21,42 m³
- VENT : le coefficient de site 1,30 est annoncé mais pas appliqué (55,78 daN/m² = 50,69 x 1,10)
- RELECTURE HUMAINE : Annexe 3 : les trois dernières captures Robot portent le titre « AEPS DE BOUSSOUKOULA », un autre projet
- RELECTURE HUMAINE : Annexe 3 : la note du château annonce de l'acier S355 mais calcule avec 235 MPa, et cite le fuel comme liquide stocké

## Hors périmètre

Jonction cône-virole, plateforme, boulons et ancrages, contreventement lui-même, armatures supérieures des semelles, poinçonnement, séisme, fatigue, tassements, réseau électrique, qualité de l'eau, profils en long.
