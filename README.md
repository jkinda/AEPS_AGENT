# Agent de conception AEPS, version 10

Il dimensionne une petite adduction d'eau potable à partir d'un dossier, puis rédige un rapport d'avant-projet en Word et en PDF.
Le modèle de langage choisit l'étape suivante. Python fait tous les calculs. L'ingénieur tranche chaque contradiction.

## Installer et lancer
```
python -m pip install -r requirements.txt
python test_agent.py                    # 82 tests, sans clé API
python agent.py --demo                  # une fenêtre s'ouvre pour chaque décision
python agent.py --demo --clavier        # mêmes questions dans le terminal
python agent.py --demo --scenario A     # réponses automatiques, pour comparer
python agent.py --demo --scenario A --sans-contreventement   # un cas dangereux : lisez les alertes
python agent.py                         # Claude décide (clé API dans ANTHROPIC_API_KEY, facturée à part)
```
Ne mettez jamais la clé API dans un fichier ou une conversation.

## Nouveau village : formulaire dans le navigateur
Double-cliquez sur `Ouvrir_formulaire.bat`, ou lancez `python app.py`. La page s'ouvre sur http://127.0.0.1:8765.
- Tout reste sur votre ordinateur, sauf si vous cochez « Faire rédiger l'avis par Claude » ou si vous ouvrez la carte.
- À l'ouverture, le formulaire contient les données de Kpuéré. « Exemple Kpuéré » les recharge.
- « Nouveau projet » demande un nom, puis part d'un formulaire vide ou d'une copie du projet ouvert, pour une variante.
- « Enregistrer » crée un fichier `projet-nom.json`. « Ouvrir un fichier » le relit, sur un autre ordinateur ou dans la version en ligne.
- Les nœuds et les conduites se collent depuis Excel.
- Deux valeurs séparées par un point-virgule deviennent une contradiction à trancher.
- Chaque étude est enregistrée dans `projets/nom-du-village` : `projet.json` et le dossier `resultats`.
- Sans navigateur : `python lancer.py projet.json dossier_de_sortie`

## Guide et comparaison
- « Guide de 5 minutes » : dix étapes sur Kpuéré, jusqu'à corriger la dotation et ajouter un forage. « Échap » le ferme.
- Onglet 3 : deux projets calculés côte à côte, données modifiées, coût, énergie, service, conformité. Un calcul fait avant la version 10 doit être relancé.

## Comptes et autorisations
Voir `comptes/INSTALLER.md`.

## Onglet 1, Dimensionnement
Vous entrez les données de base : population, forage, altitudes, positions des bornes. L'outil calcule bornes, réservoir, réseau, hauteur de la cuve, pompe, structure, semelles et énergie, avec chaque formule.
« Continuer dans l'étude complète » remplit l'onglet 2, qui vérifie avec EPANET et produit le rapport.
Règles de choix : perte d'au plus 5 m/km, 0,5 m de marge de pression, poteaux à 90 % au plus, 50 ménages par borne. Elles sont dans `dimensionner.py`.
Le tracé proposé est le réseau ramifié le plus court : à adapter au terrain. Les coûts sont ramenés du devis de Kpuéré : à remplacer.

### Plusieurs forages
Jusqu'à six. Ils pompent en même temps, chacun avec sa pompe et sa conduite jusqu'à la cuve. Un forage dont la source contient « HYPOTHÈSE » est signalé comme non confirmé.

### Carte et altitudes
- « Placer sur la carte » demande Internet. Les positions sont envoyées à OpenStreetMap (fond de carte, recherche) et à Open Topo Data (altitudes SRTM).
- Limites du service gratuit d'altitude : 1 appel par seconde, 1 000 par jour.
- Sans Internet : posez des dalles SRTM (`N09W003.hgt`) dans le dossier `altitudes`.
- **Une altitude de satellite peut se tromper de plusieurs mètres. Elle est marquée « MNT » et signalée partout. Remplacez-la par un levé, et changez son origine.**
- Coordonnées : UTM Nord, WGS84, zone 30 ou 31. Bibliothèque Leaflet 1.9.4, licence dans `carte/LICENSE`.

### Importer un levé GPS
- Fichier CSV (`nom;latitude;longitude;altitude`, ou `nom;X;Y;altitude` en UTM WGS84) ou GPX, 4 Mo au plus. Modèle : `exemples/leve_modele.csv` (points fictifs).
- Noms reconnus : `CE` ou Château ; `BF1`, Borne 1 ; `F1`, Forage 1, Puits 1. Le forage 1 est celui des données de base.
- Points déjà placés : l'outil prend le point du même nom à moins de 100 m, sinon le plus proche à moins de 15 m. Un tableau montre avant, levé et écart.
- Un GPS de poche reste signalé comme imprécis, au même titre que le satellite.
- Un décalage médian de plus de 10 m avec le satellite est signalé : altitudes ellipsoïdales probables.
- Ne mélangez pas les sources : levez aussi le forage et le château d'eau.

### Proposer les bornes d'après les maisons
- L'outil lit d'abord les fichiers du dossier `maisons`, sinon OpenStreetMap par le service public Overpass, qui reçoit la position et le rayon.
- Il cherche le plus petit nombre de bornes : 50 ménages au plus par borne, 95 % des ménages à moins de 500 m en marchant (vol d'oiseau × coefficient de détour).
- Les ménages à l'horizon sont répartis également entre les maisons repérées. Avec OpenStreetMap, une borne est ramenée au bord d'une voie à moins de 60 m si la desserte reste bonne.
- C'est une heuristique : un point de départ, pas un optimum prouvé. Terrain, propriété du sol et accord des habitants restent à vérifier.
- Tant que la distance vient de maisons repérées à distance, la règle C3 reste « à vérifier ».
- Beaucoup de villages n'ont aucune maison sur OpenStreetMap. Voir `maisons/LISEZMOI.txt` pour Google Open Buildings.
- Données OpenStreetMap : © les contributeurs d'OpenStreetMap, licence ODbL.

## Conformité réglementaire
Les règles sont dans `conformite.py`. Chacune cite un texte, un article, un lien et l'état de lecture du texte.
**À faire : obtenir le décret de nomenclature adopté le 22 octobre 2026, puis compléter la règle C9.** Elle reste « à vérifier » d'ici là.
Ce contrôle aide l'ingénieur ; il ne vaut pas avis de l'administration.

## Version en ligne (Hugging Face)
`python construire_web.py` prépare le dossier `espace_web`, à déposer dans un espace « Static ». Les calculs y tournent dans le navigateur (Pyodide et EPANET en WebAssembly), sans serveur ni clé API.
Différences : altitudes de Terrain Tiles (AWS) au lieu d'Open Topo Data ; projets gardés dans le navigateur ; pas d'avis rédigé par Claude ; calcul plus lent.

## Énergie : soleil, batteries et groupe
L'agent compare toutes les combinaisons de modules et de batteries, puis vous demande la part solaire voulue. Il retient la moins chère sur 15 ans.
Calcul toutes les 10 minutes : soleil, puis batteries, puis groupe. Prix et rendements : bloc `HYBRIDE` de `dossier_kpuere.py`.
**Remplacez les prix des batteries et de l'onduleur par vos devis.**

Pour un autre projet, sans lancer l'agent :
```
python energie.py --volume 65.5 --debit 5 --hmt 138 --irradiation 5.6 --couverture 90
```

## Annexe de calcul
Si l'onglet 1 est rempli, le rapport contient l'annexe A : les neuf étapes et un tableau des écarts avec l'étude finale.

## Personnaliser le rapport
Dans `dossier_kpuere.py`, remplissez le bloc `RAPPORT` : maître d'ouvrage, bureau d'études, auteur, vérificateur, référence, indice, logo.
Pour le logo, copiez l'image dans ce dossier et écrivez `logo="logo.png"`.
Fermez le rapport dans Word avant de relancer l'agent.

## Fichiers produits
`rapport_avant_projet.docx`, `rapport_avant_projet.pdf`, `note_de_calcul.md`, dossier `plans` (4 DXF, 1 PDF).

## Où se trouve chaque partie (GAME)
| Partie | Fichier |
|---|---|
| Objectifs et règles | `REGLES` dans `agent.py` |
| Actions, 23 outils | `OUTILS` dans `agent.py` |
| Mémoire | `memoire` dans `boucle()` |
| Environnement | `outils.py`, `structure.py`, `energie.py`, `conformite.py`, `dimensionner.py`, `altitudes.py`, `releve.py`, `bornes.py`, `plans.py`, `rapport.py`, `fenetre.py`, données dans `dossier_kpuere.py` |

## Garde-fous du rapport
- Tableaux, figures et alertes sont écrits par le code, jamais par le modèle.
- Le modèle ne rédige que l'avis technique. Tout nombre qui ne figure dans aucun résultat est refusé.
  Limite : le contrôle vérifie qu'un nombre existe, pas qu'il est employé dans la bonne phrase.

## Limites
Formulaire : un seul château d'eau métallique à trois poteaux, réseau en PVC PN10. Les diamètres intérieurs et les prix par défaut sont à vérifier.
Énergie : jour type et non données horaires réelles ; vieillissement des modules et des batteries, ombrage, câbles, protections et compatibilité onduleur-variateur-groupe non calculés.
Prédimensionnement seulement. Ne sont pas traités : contreventement, jonction cône-virole, boulons, ancrages, armatures supérieures, poinçonnement,
tassements, séisme, étude de sol, réseau électrique, qualité de l'eau, profils en long, lecture automatique du PDF.
Les scénarios A et B sont des hypothèses. Tout résultat doit être vérifié et signé par un ingénieur qualifié.
