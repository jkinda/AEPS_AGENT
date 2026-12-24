-- Après avoir créé VOTRE compte dans l'application : remplacez l'adresse, puis exécutez. Vérifiez que la réponse montre une seule ligne, la vôtre.
update public.comptes set admin = true, statut = 'autorise', decide_le = now() where email = 'votre.adresse@exemple.org' returning email, statut, admin;
