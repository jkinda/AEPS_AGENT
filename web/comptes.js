// Connexion, demande d'accès et administration. Les droits sont vérifiés par la base de données (comptes/installer.sql).
(async () => {
  const A = window.ACCES || {}; if (!A.url) return WEB.demarrer(null);
  const mk = (t, a = {}, ...c) => { const e = document.createElement(t); for (const k in a) k in e ? e[k] = a[k] : e.setAttribute(k, a[k]); e.append(...c); return e };
  const voile = mk("div", { id: "acces" }), carte = mk("section", { role: "dialog", "aria-modal": "true", "aria-label": "Accès à l'application" }); voile.append(carte);
  const poser = () => { document.body.append(voile); document.querySelectorAll("header,nav,main").forEach(x => x.inert = true) }, lever = () => { voile.remove(); document.querySelectorAll("header,nav,main").forEach(x => x.inert = false) };
  document.body ? poser() : await new Promise(ok => document.addEventListener("DOMContentLoaded", () => { poser(); ok() }));
  const titre = t => mk("h2", { textContent: t }), par = t => mk("p", { textContent: t }), msg = (t, k = "err") => mk("div", { className: "msg " + k, role: "status", textContent: t });
  const FR = [[/invalid login/i, "Adresse ou mot de passe incorrect."], [/not confirmed/i, "Confirmez d'abord votre adresse avec le lien reçu par courriel."], [/already registered/i, "Cette adresse a déjà un compte."], [/not authorized/i, "L'envoi de courriels n'est pas encore configuré : prévenez l'administrateur."], [/rate limit|security purposes/i, "Trop d'essais. Attendez un peu, puis réessayez."], [/password should|weak/i, "Mot de passe trop faible : allongez-le."], [/failed to fetch|network/i, "Connexion impossible. Vérifiez Internet."]];
  const fr = e => (FR.find(x => x[0].test(e.message)) || [0, e.message])[1];
  carte.replaceChildren(titre("Ouverture…"));
  try { await new Promise((ok, ko) => document.head.append(mk("script", { src: "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0/dist/umd/supabase.js", integrity: "sha256-TsO36HseQcOxHmL/OloGa7jzXMGKnwbql+A+1YlSt4I=", crossOrigin: "anonymous", onload: ok, onerror: ko }))) }
  catch (e) { return carte.replaceChildren(titre("Connexion impossible"), par("Vérifiez Internet, puis rechargez la page.")) }
  const sb = window.supabase.createClient(A.url, A.cle), champ = (id, t, type, auto, plus = {}) => [mk("label", { htmlFor: id, textContent: t }), mk("input", { id, type, autocomplete: auto, required: true, ...plus })];
  let ouvert = false, moi = null, dernier = 0, recup = /type=recovery/.test(location.hash);
  const deconnexion = async () => { await sb.auth.signOut({ scope: "local" }).catch(() => {}); location.hash = ""; location.reload() };
  function formulaire(f, bouton, champs, action, ...bas) {
    const er = mk("div"), b = mk("button", { className: "p", type: "submit", textContent: bouton }), fo = mk("form", {}, ...champs.flat(), er, b);
    fo.onsubmit = async e => { e.preventDefault(); b.disabled = true; er.replaceChildren(); const v = Object.fromEntries([...fo.querySelectorAll("input,textarea")].map(i => [i.id, i.value])); try { const r = await action(v); if (r) er.replaceChildren(msg(r, "info")) } catch (x) { er.replaceChildren(msg(fr(x))) } b.disabled = false };
    carte.replaceChildren(titre(f), fo, ...bas); fo.querySelector("input").focus()
  }
  const lien = (t, f) => mk("button", { type: "button", className: "s", textContent: t, onclick: f }), ok = r => { if (r.error) throw r.error; return r.data }, ici = location.origin + location.pathname;
  const connexion = () => formulaire("Agent AEPS : connexion", "Se connecter", [champ("a-email", "Adresse électronique", "email", "username"), champ("a-mdp", "Mot de passe", "password", "current-password")],
    async v => { ok(await sb.auth.signInWithPassword({ email: v["a-email"].trim(), password: v["a-mdp"] })); await entrer() }, lien("Demander un accès", inscription), lien("Mot de passe oublié", oubli));
  const inscription = () => formulaire("Demander un accès", "Envoyer la demande", [champ("a-nom", "Nom et prénom", "text", "name", { maxLength: 80 }), champ("a-org", "Organisme", "text", "organization", { maxLength: 120 }), [mk("label", { htmlFor: "a-motif", textContent: "Pourquoi souhaitez-vous utiliser l'outil ?" }), mk("textarea", { id: "a-motif", rows: 2, maxLength: 400, required: true })], champ("a-email", "Adresse électronique", "email", "username"), champ("a-mdp", "Mot de passe, 10 caractères au moins", "password", "new-password", { minLength: 10 })],
    async v => { const d = ok(await sb.auth.signUp({ email: v["a-email"].trim(), password: v["a-mdp"], options: { emailRedirectTo: ici, data: { nom: v["a-nom"].trim(), organisme: v["a-org"].trim(), motif: v["a-motif"].trim() } } })); if (d.session) { await entrer(); return } return "Demande reçue. Ouvrez le lien envoyé à votre adresse, puis attendez la décision de l'administrateur." },
    par("L'administrateur voit votre nom, votre organisme, votre adresse et votre motif, pour décider de l'accès."), lien("J'ai déjà un compte", connexion));
  const oubli = () => formulaire("Mot de passe oublié", "Recevoir un lien", [champ("a-email", "Adresse électronique", "email", "username")], async v => { ok(await sb.auth.resetPasswordForEmail(v["a-email"].trim(), { redirectTo: ici })); return "Si un compte existe, un lien vient d'être envoyé." }, lien("Retour", connexion));
  const nouveauMdp = () => formulaire("Nouveau mot de passe", "Enregistrer", [champ("a-mdp", "Mot de passe, 10 caractères au moins", "password", "new-password", { minLength: 10 })], async v => { ok(await sb.auth.updateUser({ password: v["a-mdp"] })); recup = false; await entrer() });
  const lire = async () => { const u = (await sb.auth.getSession()).data.session?.user; if (!u) return null; const d = ok(await sb.from("comptes").select("id,email,nom,statut,admin").eq("id", u.id).maybeSingle()); dernier = Date.now(); return d };
  function refuse(c) {
    if (ouvert) { WEB.arreter("Accès retiré."); ouvert = false } clearInterval(minuteur); document.querySelectorAll("dialog[open]").forEach(d => d.close()); poser();
    carte.replaceChildren(titre(!c ? "Session terminée" : c.statut === "bloque" ? "Accès bloqué" : "Demande en attente"), par(!c ? "Reconnectez-vous." : c.statut === "bloque" ? "L'administrateur a retiré votre accès. Contactez-le si c'est une erreur." : `La demande de ${c.email} attend la décision de l'administrateur.`), ...(c && c.statut !== "bloque" ? [lien("Vérifier maintenant", () => entrer().catch(e => carte.append(msg(fr(e)))))] : []), lien(c ? "Se déconnecter" : "Se connecter", deconnexion))
  }
  let minuteur = 0;
  // Avant chaque calcul et chaque minute. Hors connexion : dix minutes de tolérance.
  async function verifier() { try { const c = await lire(); if (!c || c.statut !== "autorise") { refuse(c); return false } moi = c; return true } catch (e) { return Date.now() - dernier < 6e5 } }
  async function entrer() {
    const c = moi = await lire(); if (!c) return connexion(); if (c.statut !== "autorise") return refuse(c);
    const m = ok(await sb.from("moteur").select("version,contenu").maybeSingle());
    lever(); ouvert = true; clearInterval(minuteur); minuteur = setInterval(verifier, 6e4); WEB.verifier = verifier; barre();
    if (m) WEB.demarrer(m.contenu, c.id); else if (c.admin) { await admin(); document.querySelector("#dlg h2").after(msg("Le moteur de calcul n'est pas encore publié : choisissez le fichier moteur.json, en bas.")) } else { poser(); carte.replaceChildren(titre("Application en préparation"), par("L'administrateur n'a pas encore publié le moteur de calcul."), lien("Se déconnecter", deconnexion)) }
  }
  async function barre() {
    const h = document.querySelector("header"); h.querySelectorAll(".compte").forEach(x => x.remove());
    if (moi.admin) { const { count } = await sb.from("comptes").select("id", { count: "exact", head: true }).eq("statut", "attente"); h.querySelectorAll(".compte").forEach(x => x.remove()); h.append(mk("button", { type: "button", className: "compte", id: "b-comptes", textContent: count ? `Comptes (${count} en attente)` : "Comptes", onclick: () => admin() })) }
    h.append(mk("button", { type: "button", className: "compte", textContent: "Se déconnecter", title: moi.email, onclick: deconnexion }))
  }
  async function admin(info) {
    const d = document.getElementById("dlg"), L = ok(await sb.from("comptes").select("*").order("cree_le", { ascending: false }).limit(1000)), J = ok(await sb.from("journal").select("*").order("le", { ascending: false }).limit(30)), O = { attente: 0, autorise: 1, bloque: 2 }, N = { attente: "En attente", autorise: "Autorisé", bloque: "Bloqué" }, K = { attente: "LIM", autorise: "OK", bloque: "NON" }, date = x => new Date(x).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" }), er = mk("div");
    const agir = (c, s, t) => mk("button", { type: "button", className: "s", textContent: t, "aria-label": `${t} ${c.email}`, onclick: async e => { e.target.disabled = true; const { error } = await sb.rpc("decider", { cible: c.id, nouveau: s }); if (error) { er.replaceChildren(msg(fr(error))); e.target.disabled = false } else { await admin(`${c.email} : ${N[s].toLowerCase()}.`); barre() } } });
    L.sort((a, b) => O[a.statut] - O[b.statut]);
    const f = mk("input", { type: "file", accept: ".json", "aria-label": "Fichier moteur.json", onchange: async () => { const x = f.files[0]; if (!x) return; try { const j = JSON.parse(await x.text()); if (!j["moteur_web.py"] || !j["exemple.json"]) throw Error("Ce fichier n'est pas un moteur.json."); ok(await sb.from("moteur").upsert({ id: 1, version: j.version || "", contenu: j, maj_le: new Date().toISOString() })); location.reload() } catch (e) { er.replaceChildren(msg(fr(e))) } } });
    d.classList.add("large"); d.addEventListener("close", () => d.classList.remove("large"), { once: true });
    d.replaceChildren(titre("Comptes"), er, ...(info ? [msg(info, "info")] : []), mk("div", { className: "def" }, mk("table", {}, mk("tbody", {}, ...L.map(c => mk("tr", {}, mk("td", {}, mk("b", { textContent: c.nom || c.email }), mk("br"), `${c.email}${c.organisme ? ", " + c.organisme : ""}`, mk("br"), mk("span", { className: "u", textContent: `${date(c.cree_le)}. ${c.motif}` })), mk("td", {}, mk("span", { className: "st " + K[c.statut], textContent: c.admin ? "Administrateur" : N[c.statut] })), mk("td", {}, ...(c.admin ? [] : [c.statut !== "autorise" && agir(c, "autorise", c.statut === "bloque" ? "Débloquer" : "Autoriser"), c.statut !== "bloque" && agir(c, "bloque", c.statut === "attente" ? "Refuser" : "Bloquer")].filter(Boolean)))))))),
      mk("h3", { textContent: "Dernières décisions" }), ...(J.length ? [mk("ul", {}, ...J.map(j => mk("li", { textContent: `${date(j.le)} : ${j.compte}, ${N[j.avant].toLowerCase()} → ${N[j.apres].toLowerCase()} (${j.par})` })))] : [par("Aucune.")]), mk("h3", { textContent: "Moteur de calcul" }), par("Publiez ici le fichier moteur.json. Seuls les comptes autorisés peuvent le télécharger."), f, mk("div", { style: "margin-top:16px" }, mk("button", { className: "p", type: "button", textContent: "Fermer", onclick: () => d.close() })));
    if (!d.open) d.showModal()
  }
  sb.auth.onAuthStateChange(ev => { if (ev === "PASSWORD_RECOVERY") { recup = true; poser(); nouveauMdp() } else if (ev === "SIGNED_OUT" && ouvert) refuse(null) });
  try { const s = (await sb.auth.getSession()).data.session; if (recup) { if (s) nouveauMdp() } else s ? await entrer() : connexion() } catch (e) { carte.replaceChildren(titre("Connexion impossible"), par(fr(e)), lien("Réessayer", () => location.reload()), lien("Se déconnecter", deconnexion)) }
})();
