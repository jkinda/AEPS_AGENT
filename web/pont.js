// Relie le formulaire au moteur de calcul du navigateur, à la place du serveur local.
(() => {
  const w = new Worker(new URL("moteur.js" + location.search, document.baseURI), { type: "module" }), att = new Map(); let n = 0, panne = "", paquet = null, qui = "", pretPour; const dispo = new Promise(ok => pretPour = ok);
  const appel = (m, tr) => panne ? Promise.reject(Error(panne)) : new Promise((ok, ko) => { att.set(++n, [ok, ko]); w.postMessage({ ...m, id: n }, tr || []) });
  const barre = t => { const b = document.getElementById("moteur"); if (b) { b.hidden = !t; b.textContent = t } };
  const casse = t => { panne = "Le moteur de calcul n'a pas démarré : " + t; barre(panne + ". Vérifiez la connexion, puis rechargez la page."); att.forEach(a => a[1](Error(panne))); att.clear() };
  w.onmessage = ({ data: d }) => { if (d.etape !== undefined) return barre(d.etape && d.etape + " Première ouverture : une à deux minutes selon la connexion. Vous pouvez déjà remplir le formulaire."); if (d.panne) return casse(d.panne); const a = att.get(d.id); if (!a) return; att.delete(d.id); d.erreur ? a[1](Error(d.erreur)) : a[0](d.r) };
  w.onerror = e => casse(e.message || "fichier illisible");
  let mem = {}; const lis = () => { try { return JSON.parse(localStorage.getItem("aeps.projets" + qui) || "{}") } catch (e) { return mem } };
  const ecris = p => { mem = p; try { localStorage.setItem("aeps.projets" + qui, JSON.stringify(p)); return true } catch (e) { return false } };
  let memR = {}; const res = () => { try { return JSON.parse(localStorage.getItem("aeps.resultats" + qui) || "{}") } catch (e) { return memR } }, ecrisRes = p => { memR = p; try { localStorage.setItem("aeps.resultats" + qui, JSON.stringify(p)) } catch (e) {} };
  const slug = s => String(s).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 50) || "projet";
  const net = window.fetch.bind(window), rep = o => new Response(typeof o === "string" ? o : JSON.stringify(o), { headers: { "Content-Type": "application/json" } });
  window.fetch = async (u, o) => {
    const a = String(u); if (a.startsWith("/api/") || a.startsWith("/projets/")) await dispo;
    if (a === "/api/projets") return rep(Object.keys(lis()).sort());
    if (a === "/api/exemple") return paquet ? rep(paquet["exemple.json"]) : net(new URL("exemple.json" + location.search, document.baseURI));
    if (a.startsWith("/projets/")) { const p = (a.endsWith("/resultat.json") ? res() : lis())[decodeURIComponent(a.split("/")[2])]; return p ? rep(p) : new Response("{}", { status: 404 }) }
    if (!a.startsWith("/api/")) return net(u, o);
    let c = o.body, s = ""; if (!a.startsWith("/api/carte/inverse") && !await WEB.verifier()) return rep({ etat: "erreur", message: "Accès non vérifié." });
    if (a === "/api/calculer") { const j = JSON.parse(c); delete j._claude; s = slug(j.nom); const p = lis(), q = res(); p[s] = j; ecris(p); delete q[s]; ecrisRes(q); c = JSON.stringify({ ...j, _slug: s }) }
    try { const r = await appel({ type: "api", adresse: a, corps: c }); if (s && JSON.parse(r).etat === "fini") { const q = res(); q[s] = JSON.parse(r); ecrisRes(q) } return rep(r) } catch (e) { return rep({ etat: "erreur", message: e.message }) }
  };
  const T = { pdf: "application/pdf", docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document", md: "text/plain;charset=utf-8", dxf: "application/dxf" };
  window.WEB = {
    verifier: async () => true,
    demarrer(p, u) { paquet = p; qui = u ? "." + u : ""; w.postMessage({ type: "demarrer", paquet: p }); pretPour() },
    arreter(t) { w.terminate(); casse(t); barre("") },
    async fichier(projet, x) { const o = await appel({ type: "fichier", nom: `${projet}/resultats/${x}` }), l = document.createElement("a"); l.href = URL.createObjectURL(new Blob([o], { type: T[x.split(".").pop()] || "application/octet-stream" })); l.download = projet + "-" + x.split("/").pop(); l.click(); setTimeout(() => URL.revokeObjectURL(l.href), 60000) },
    async maisons(f) { const b = await f.arrayBuffer(); return appel({ type: "maisons", nom: f.name.replace(/[^\w.-]/g, "_"), octets: b }, [b]) },
    oublier(s) { const p = lis(); delete p[s]; ecris(p) }
  };
})();
