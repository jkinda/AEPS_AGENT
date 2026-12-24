---
title: Agent AEPS
emoji: 💧
colorFrom: blue
colorTo: gray
sdk: static
app_file: index.html
pinned: false
short_description: Avant-projet d'adduction d'eau potable
---

# Agent AEPS

Prédimensionnement d'une petite adduction d'eau potable : besoins, forages, réseau, château d'eau, énergie, conformité, rapport Word et PDF, plans DXF.

- **Les calculs se font dans votre navigateur** (Python avec Pyodide, EPANET avec epanet-js). Vos études ne sont pas envoyées à un serveur de calcul.
- Les projets restent dans ce navigateur. Il peut les effacer : enregistrez-les en fichier avec le bouton « Enregistrer ».
- La carte envoie des positions à OpenStreetMap (fond, recherche, maisons) et à Terrain Tiles sur AWS (altitudes).
- Première ouverture : une à deux minutes, puis plus rapide.

**Prédimensionnement seulement.** Tout résultat doit être vérifié et signé par un ingénieur qualifié. Ce contrôle ne vaut pas avis de l'administration.

Données et bibliothèques : © les contributeurs d'OpenStreetMap (ODbL) ; altitudes SRTM et GMTED2010, avec l'aimable autorisation de l'U.S. Geological Survey, et ETOPO1, avec celle de la NOAA ; Leaflet, Pyodide, EPANET, epanet-js, ezdxf, python-docx, ReportLab, Matplotlib.
