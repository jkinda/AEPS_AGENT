# Agent de conception AEPS, version 3

Il dimensionne une petite adduction d'eau potable à partir d'un dossier, puis rédige un rapport d'avant-projet en Word et en PDF.
Le modèle de langage choisit l'étape suivante. Python fait tous les calculs. L'ingénieur tranche chaque contradiction.

## Installer et lancer
```
python -m pip install -r requirements.txt
python test_agent.py                    # 34 tests, sans clé API
python agent.py --demo                  # une fenêtre s'ouvre pour chaque décision
python agent.py --demo --clavier        # mêmes questions dans le terminal
python agent.py --demo --scenario A     # réponses automatiques, pour comparer
python agent.py --demo --scenario A --sans-contreventement   # un cas dangereux : lisez les alertes
python agent.py                         # Claude décide (clé API dans ANTHROPIC_API_KEY, facturée à part)
```
Ne mettez jamais la clé API dans un fichier ou une conversation.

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
| Actions, 20 outils | `OUTILS` dans `agent.py` |
| Mémoire | `memoire` dans `boucle()` |
| Environnement | `outils.py`, `structure.py`, `plans.py`, `rapport.py`, `fenetre.py`, données dans `dossier_kpuere.py` |

## Garde-fous du rapport
- Tableaux, figures et alertes sont écrits par le code, jamais par le modèle.
- Le modèle ne rédige que l'avis technique. Tout nombre qui ne figure dans aucun résultat est refusé.
  Limite : le contrôle vérifie qu'un nombre existe, pas qu'il est employé dans la bonne phrase.

## Limites
Prédimensionnement seulement. Ne sont pas traités : contreventement, jonction cône-virole, boulons, ancrages, armatures supérieures, poinçonnement,
tassements, séisme, étude de sol, réseau électrique, qualité de l'eau, profils en long, lecture automatique du PDF.
Les scénarios A et B sont des hypothèses. Tout résultat doit être vérifié et signé par un ingénieur qualifié.
