# Note de calcul provisoire : AEPS de Kpuéré

**Projet de note à vérifier et à signer par un ingénieur.** Les chiffres viennent des outils de calcul, pas du modèle de langage.

## Alertes

- RESSOURCE : le forage couvre 65 % de la pointe ; il faudrait 13,1 h de pompage par jour.
- REFOULEMENT : vitesse 0,43 m/s, risque de dépôts.
- POMPE : Grundfos SP 5A-38 inadaptée à une HMT de 54,8 m.
- RÉSEAU : pression de 9,99 m au nœud BF1, aucune marge.
- FONDATIONS : la semelle de 2,00 m du dossier ne convient pas ; 2,4 m requis.
- GROUPE : 8 kVA en démarrage direct, 5 kVA si la pompe démarre toujours par variateur ; le devis garde 15 kVA.
- SOLEIL : la couverture tombe de 100 à 96 % si l'irradiation vaut 4,9 et non 5,6 kWh/m²/j.
- BATTERIES : prix, durée de vie et rendement sont des hypothèses ; un local ventilé et ombragé est nécessaire.
- CONFORMITÉ : au moins 25 l par jour et par personne à la borne-fontaine ; projet : 17 l/j/personne (Décret n° 2019-0204).
- CONFORMITÉ : au plus 50 ménages par point de livraison ; projet : 87 ménages par borne (6 bornes, 5,6 personnes par ménage) (Décret n° 2019-0204).
- SOL : contrainte admissible supposée, aucune étude géotechnique.

## Décisions de l'ingénieur

- **debit_forage_m3h** = 5.0 (SCÉNARIO B, hypothèse de comparaison, non vérifiée)
- **cote_forage_m** = 267.75 (SCÉNARIO B, hypothèse de comparaison, non vérifiée)
- **longueur_refoul_m** = 1200 (SCÉNARIO B, hypothèse de comparaison, non vérifiée)
- **poteau_ep_mm** = 4 (SCÉNARIO B, hypothèse de comparaison, non vérifiée)
- **contreventement** = oui (SCÉNARIO B, hypothèse de comparaison, non vérifiée)
- **vent_q_daN_m2** = 70 (SCÉNARIO B, hypothèse de comparaison, non vérifiée)
- **couverture_solaire_pct** = 90 (SCÉNARIO B, hypothèse de comparaison, non vérifiée)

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
| choix | DE = 75, V_ms = 0.43, J_m_km = 3.32, pertes_m = 4.8, surpression_m = 18.1, P_max_bar = 4.2, cout_FCFA = 8400000 |
| regle | smallest DE with J <= 5 m/km and P <= PN16 |
| alerte | V below 0.5 m/s: risk of deposits, engineer to accept or change DE |
| cout_total_FCFA | 8400000 |

## Dimensionner pompe

| Grandeur | Valeur |
|---|---|
| H_geo_m | 49.98 |
| HMT_m | 54.8 |
| P_arbre_kW | 1.36 |
| pompe_verifiee | Grundfos SP 5A-38 |
| H_pompe_m | 155 |
| avis | heavily oversized: pick a smaller model in the catalogue |
| etages_indicatifs | 15 |
| P_totale_kW | 1.36 |

## Dimensionner solaire

| Grandeur | Valeur |
|---|---|
| Pc_Wc | 2162 |
| modules | 14 |
| champ_Wc | 4480 |
| tension_V | 539 |
| serie_unique_ok | True |
| contrainte | inverter voltage |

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
| moteur_kW | 1.5 |
| moteurs_kW | [1.5] |
| S_marche_kVA | 2.5 |
| S_demarrage_direct_kVA | 12.5 |
| S_requise_kVA | 6.6 |
| groupe_kVA | 8 |
| heures_par_jour_pointe | 7.1 |
| gasoil_L_jour_pointe | 5.3 |
| autonomie_cuve_1000L_jours | 190 |
| remarque | direct-on-line start; a soft starter or the pump inverter would allow a smaller set: ask the manufacturer |

## Comparer variantes energie

| Grandeur | Valeur |
|---|---|
| P_electrique_kW | 1.67 |
| heures_pointe | 13.1 |
| energie_jour_pointe_kWh | 21.8 |

## Dimensionner hybride

| Grandeur | Valeur |
|---|---|
| couverture_demandee_pct | 90 |
| modules | 20 |
| champ_kWc | 6.4 |
| chaines | 2 |
| modules_par_chaine | 10 |
| tension_chaine_V | 385 |
| batteries | 2 |
| stockage_kWh | 10.2 |
| stockage_utile_kWh | 8.2 |
| autonomie_batteries_h | 4.5 |
| onduleurs | 1 |
| onduleur_kW | 5 |
| P_electrique_kW | 1.67 |
| couverture_pointe_pct | 100 |
| couverture_annuelle_pct | 100 |
| debut_pompage_h | 5.5 |
| fin_pompage_h | 18.5 |
| volume_reservoir_requis_m3 | 12.4 |
| reservoir_suffisant | True |
| groupe_kVA | 5 |
| groupe_charge_pct | 42 |
| groupe_direct_kVA | 8 |
| gasoil_L_an | 0 |
| heures_groupe_an | 0 |
| gasoil_L_jour_couvert | 3.4 |
| heures_groupe_jour_couvert | 5.9 |
| vie_batterie_ans | 12 |
| investissement | 8845000 |
| exploitation_an | 0 |
| global_actualise | 9162397 |
| irradiation_prudente | 4.9 |
| couverture_irradiation_prudente_pct | 96 |
| global_gasoil_sans_subvention | 9162397 |
| global_batteries_plus_50 | 10461096 |

## Estimer cout

| Grandeur | Valeur |
|---|---|
| HT | 117784500 |
| TTC | 138985710 |
| TTC_sans_batterie | 133174210 |
| energie_HT | 8845000 |
| par_personne | 47647 |
| reserve | unit prices of the initial study, not updated; pump, cable and generator lines also unchanged |

## Verifier chateau

| Grandeur | Valeur |
|---|---|
| poids_acier_kN | 37.7 |
| eau_kN | 211.1 |
| volume_utile_m3 | 21.42 |
| vent_total_kN | 16.7 |
| moment_base_kNm | 148.8 |
| poteau | 320 x 4 mm |
| A_cm2 | 39.7 |
| elancement_reduit | 1.05 |
| chi | 0.51 |
| classe3 | True |
| verifications | [('1.35G+1.35Q+1.5W', 211.2, 5.8, 0.55), ('1.35G+1.35Q', 111.9, 0.0, 0.23), ('0.9G+1.5W, cuve vide', 110.5, 5.8, 0.32)] |
| taux_max | 0.55 |
| virole_requise_mm | 1.34 |
| virole_prevue_mm | 5 |
| conforme | True |
| epaisseur_mini_mm | 4 |

## Dimensionner fondations

| Grandeur | Valeur |
|---|---|
| semelle_2m_conforme | False |
| motif_2m | uplift |
| B_retenu_m | 2.4 |
| h_m | 0.4 |
| sol_ELU_kPa | 200.0 |
| contrainte_sol_kPa | 65 |
| beton_m3_total | 7.67 |
| acier_cm2_m | 4.42 |
| ferraillage | HA12, e = 20 cm, 2 sens |

## Verifier conformite

| Grandeur | Valeur |
|---|---|
| non_conformes | 2 |
| limites | 2 |
| a_verifier | 9 |
| conformes | 0 |
| besoin_dotation_reglementaire_m3j | 96.3 |
| heures_dotation_reglementaire | 19.3 |
| avertissement | Contrôle d'aide, sans valeur d'avis officiel |

## Produire plans

| Grandeur | Valeur |
|---|---|
| dossier | plans |
| fichiers | ['01_chateau.dxf', '02_semelle.dxf', '03_reseau.dxf', '04_synoptique.dxf', 'plans_provisoires.pdf'] |
| statut | provisional, not for construction |

## Conformité

| Exigence | Projet | Statut | Texte |
|---|---|---|---|
| Au moins 25 l par jour et par personne à la borne-fontaine | 17 l/j/personne | NON CONFORME | Décret n° 2019-0204/PRES/PM/MEA/MINEFID/MATDC/MS du 13 mars 2019, art. 6 et annexe 2, niveau 2 |
| Au plus 50 ménages par point de livraison | 87 ménages par borne (6 bornes, 5,6 personnes par ménage) | NON CONFORME | Décret n° 2019-0204/PRES/PM/MEA/MINEFID/MATDC/MS du 13 mars 2019, art. 6 et annexe 2, niveau 2 |
| Borne à 500 m au plus de l'habitation | non renseignée | À VÉRIFIER | Décret n° 2019-0204/PRES/PM/MEA/MINEFID/MATDC/MS du 13 mars 2019, art. 6 et annexe 2, niveau 2 |
| Collecte de l'eau en moins de 30 minutes, attente comprise | à mesurer sur le terrain | À VÉRIFIER | Décret n° 2019-0204/PRES/PM/MEA/MINEFID/MATDC/MS du 13 mars 2019, art. 6 et annexe 2, niveau 2 |
| Pression de service d'au moins 10 m d'eau | 9,99 m au nœud BF1 | LIMITE | Décret n° 2019-0204/PRES/PM/MEA/MINEFID/MATDC/MS du 13 mars 2019, art. 4 et annexe 1, AEPS |
| Forage d'au moins 5 m³/h, « en général » | 5 m³/h | LIMITE | Décret n° 2019-0204/PRES/PM/MEA/MINEFID/MATDC/MS du 13 mars 2019, art. 4 et annexe 1, AEPS |
| Arsenic : 0,01 mg/l au plus | analyse absente | À VÉRIFIER | Arrêté conjoint n° 0019/MAHRH/MS du 5 avril 2005, art. 2 et annexe OMS ; décret 2019-0204, art. 3 |
| Fluorures : 1,5 mg/l au plus | analyse absente | À VÉRIFIER | Arrêté conjoint n° 0019/MAHRH/MS du 5 avril 2005, art. 2 et annexe OMS ; décret 2019-0204, art. 3 |
| Nitrates : 50 mg/l au plus | analyse absente | À VÉRIFIER | Arrêté conjoint n° 0019/MAHRH/MS du 5 avril 2005, art. 2 et annexe OMS ; décret 2019-0204, art. 3 |
| Nitrites : 3 mg/l au plus | analyse absente | À VÉRIFIER | Arrêté conjoint n° 0019/MAHRH/MS du 5 avril 2005, art. 2 et annexe OMS ; décret 2019-0204, art. 3 |
| E. coli : absence pour 100 ml | analyse absente | À VÉRIFIER | Arrêté conjoint n° 0019/MAHRH/MS du 5 avril 2005, art. 2 et annexe OMS ; décret 2019-0204, art. 3 |
| Périmètre de protection immédiate, clôturé et acquis par le maître d'ouvrage | non renseigné | À VÉRIFIER | Décret n° 2004-582/PRES/PM/MAHRH/MFB, art. 2, 3 et 5 |
| Déclaration ou autorisation du prélèvement | 5 m³/h, en zone de socle | À VÉRIFIER | Décret adopté en Conseil des ministres le 22 octobre 2026 (numéro à compléter), rubriques à lire dans le nouveau texte |
| Repère de planification : 500 personnes par borne-fontaine | 486 personnes | INFORMATION | Programme national d'AEP 2016-2030, milieu rural, planification |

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
