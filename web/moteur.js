// Fil de travail : Python (Pyodide) et EPANET dans le navigateur. Aucune donnée n'est envoyée à un serveur de calcul.
const CDN = "https://cdn.jsdelivr.net/", q = self.location.search;
const FICHIERS = ["moteur_web","agent","altitudes","bornes","conformite","dimensionner","dossier_kpuere","energie","fenetre","lancer","nouveau","outils","plans","rapport","releve","structure"];
const dis = t => postMessage({ etape: t });
let py, web, recu; const envoi = new Promise(ok => recu = ok);
const pret = (async () => {
  dis("Chargement de Python…");
  const [{ loadPyodide }, { Workspace, Project, NodeProperty, LinkProperty }] = await Promise.all([import(CDN + "pyodide/v314.0.8/full/pyodide.mjs"), import(CDN + "npm/epanet-js@0.9.0/dist/index.mjs")]);
  const ws = new Workspace(); let n = 0;
  self.epanet = (inp, noms) => { const m = new Project(ws), k = "r" + n++; try {
      const [N, T] = JSON.parse(noms); ws.writeFile(k + ".inp", inp); m.open(k + ".inp", k + ".rpt", k + ".out"); m.solveH();
      const lit = (L, i, v) => Object.fromEntries(L.map(x => [x, v(i(x))]));
      const r = { pression: lit(N, x => m.getNodeIndex(x), i => m.getNodeValue(i, NodeProperty.Pressure)), vitesse: lit(T, x => m.getLinkIndex(x), i => m.getLinkValue(i, LinkProperty.Velocity)) };
      m.close(); return JSON.stringify(r) } catch (e) { try { m.close() } catch (_) {} return JSON.stringify({ erreur: String(e.message || e) }) } };
  [py] = await Promise.all([loadPyodide({ indexURL: CDN + "pyodide/v314.0.8/full/" }), ws.loadModule()]);
  dis("Chargement des bibliothèques de calcul…");
  await py.loadPackage(["numpy", "matplotlib", "pillow", "lxml", "fonttools", "pyparsing", "typing-extensions", "charset-normalizer", "micropip"], { messageCallback: () => {} });
  await py.runPythonAsync(`import micropip; await micropip.install(["ezdxf==1.4.5","python-docx==1.2.0","reportlab==5.0.1"])`);
  dis("Chargement de l'agent…"); py.FS.mkdirTree("/app/maisons"); const paquet = await envoi;
  await Promise.all(FICHIERS.map(async f => { if (paquet) { if (!paquet[f + ".py"]) throw Error(`fichier ${f}.py absent du moteur publié`); return py.FS.writeFile("/app/" + f + ".py", paquet[f + ".py"]) } const r = await fetch(new URL(f + ".py" + q, self.location)); if (!r.ok) throw Error(`fichier ${f}.py introuvable (${r.status})`); py.FS.writeFile("/app/" + f + ".py", await r.text()) }));
  py.runPython("import sys; sys.path.insert(0, '/app')"); web = py.pyimport("moteur_web"); dis("");
})();
pret.catch(e => postMessage({ panne: String(e.message || e) }));
onmessage = async ({ data: { id, type, adresse, corps, nom, octets, paquet } }) => {
  if (type === "demarrer") return recu(paquet);
  try {
    await pret; let r;
    if (type === "api") r = web.demande(adresse, corps);
    else if (type === "fichier") r = py.FS.readFile("/projets/" + nom);
    else if (type === "maisons") { for (const f of py.FS.readdir("/app/maisons")) if (f[0] !== ".") py.FS.unlink("/app/maisons/" + f); if (octets) py.FS.writeFile("/app/maisons/" + nom, new Uint8Array(octets)); r = true }
    postMessage({ id, r });
  } catch (e) { postMessage({ id, erreur: String(e.message || e) }) }
};
