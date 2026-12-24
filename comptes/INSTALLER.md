# Ouvrir l'application à des comptes autorisés

L'espace Hugging Face public ne contient que la page. Le code de calcul et les données de Kpuéré sont dans votre base Supabase, lisible seulement par un compte autorisé.

1. **Supabase** : créez un projet, puis exécutez `installer.sql` dans « SQL Editor ».
2. **Courriels** : dans « Authentication », configurez votre propre serveur d'envoi (SMTP). Sans lui, Supabase n'écrit qu'aux membres de votre équipe : les autres ne pourront ni confirmer leur adresse ni changer de mot de passe. Laissez la confirmation d'adresse activée, sinon n'importe qui peut s'inscrire avec l'adresse d'un autre.
3. **Mot de passe** : réglez la longueur minimale à 10 caractères.
4. **Page publique** : `python construire_web.py --public` crée `espace_web_public` et `moteur.json`. Dans `espace_web_public/acces.js`, mettez l'adresse du projet et la clé **publishable**. Jamais la clé secrète.
5. Déposez le contenu de `espace_web_public` dans un **nouvel** espace « Static » public. Ne rendez pas public l'ancien espace : son historique contient le code et l'exemple.
6. Dans « Authentication », « URL Configuration », mettez l'adresse directe de l'application, en `.static.hf.space`.
7. Ouvrez l'application et demandez un accès avec votre adresse. Puis exécutez `nommer_administrateur.sql` avec cette adresse.
8. Rechargez : bouton « Comptes », puis publiez `moteur.json`. Republiez-le à chaque nouvelle version.

## Ce que le blocage fait, et ne fait pas
- La base refuse aussitôt le code et les données au compte bloqué. Une page déjà ouverte se ferme au calcul suivant, ou en une minute environ. Sans connexion, elle garde dix minutes de tolérance.
- Le calcul tourne dans le navigateur. Une personne autorisée et compétente en informatique peut donc copier le code avant d'être bloquée, ou contourner la fermeture d'une page déjà ouverte. Pour l'empêcher, il faudrait calculer sur un serveur.
- Les projets restent dans le navigateur de chaque utilisateur : l'administrateur ne les voit pas.
- Vous détenez des noms et des adresses : dites aux personnes pourquoi, et supprimez un compte sur demande (« Authentication », « Users »).
- Un projet Supabase gratuit peut être mis en pause après une semaine presque sans activité.
