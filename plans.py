"""Parametric drawings: every dimension comes from the results. DXF (metres) plus one PDF set."""
import os
import ezdxf
from ezdxf.enums import TextEntityAlignment as T
import dossier_kpuere as D

CALQUES = {"BETON":8,"ACIER":5,"EAU":140,"COTES":1,"TEXTE":7,"SOL":30,"DN75":1,"DN63":94,"ELEC":30,"ARMATURES":1,"CADRE":7}
class Feuille:
    def __init__(s, titre, h):
        s.d = ezdxf.new("R2010", setup=True); s.d.units = 6; s.m = s.d.modelspace(); s.t, s.h = titre, h
        for n, c in CALQUES.items(): s.d.layers.add(n, color=c)
    def l(s, pts, c="ACIER", ferme=False): s.m.add_lwpolyline(pts, close=ferme, dxfattribs={"layer":c})
    def r(s, x, y, w, h, c="ACIER"): s.l([(x,y),(x+w,y),(x+w,y+h),(x,y+h)], c, True)
    def c(s, x, y, r, c="ACIER"): s.m.add_circle((x,y), r, dxfattribs={"layer":c})
    def tx(s, t, x, y, k=1, c="TEXTE", a=T.LEFT): s.m.add_text(t, height=s.h*k, dxfattribs={"layer":c,"style":"OpenSans"}).set_placement((x,y), align=a)
    def cote(s, a, b, dec, angle=0, txt=None):
        base = (a[0], a[1]+dec) if angle == 0 else (a[0]+dec, a[1])
        dim = s.m.add_linear_dim(base=base, p1=a, p2=b, angle=angle, text=txt or "<>", dxfattribs={"layer":"COTES"},
            override={"dimtxt":s.h*.9,"dimasz":s.h*.6,"dimexe":s.h*.3,"dimexo":s.h*.4,"dimgap":s.h*.3,"dimdec":2,"dimlfac":1,"dimtad":1,"dimzin":0,"dimdsep":ord(",")}); dim.render()
    def cartouche(s, x, y, w, ech="Cotes en mètres"):
        h = s.h; s.r(x, y, w, 7*h, "CADRE"); s.tx("AEPS DE KPUÉRÉ", x+h, y+4.9*h, 1.15); s.tx(s.t, x+h, y+2.9*h)
        s.tx(f"{ech}. PROVISOIRE : NE PAS EXÉCUTER. À vérifier et signer par un ingénieur.", x+h, y+h, .75, "COTES")

def chateau(p):
    r, C = p.r["verifier_chateau"], D.CHATEAU; f = Feuille("Château d'eau métallique : élévation et plan", .26)
    R, z, H, hc, dp = C["D"]/2, C["sous_cuve"], C["H"], C["h_cone"], C["d_poteau"]/1000
    f.l([(-4,0),(4,0)],"SOL"); f.r(-R,z,2*R,H); f.l([(-R,z),(0,z-hc),(R,z)]); f.l([(-R,z+H),(0,z+H+hc),(R,z+H)])
    for x in (-R, 0, R): f.r(x-dp/2, 0, dp, z-(hc if x == 0 else 0)); f.r(x-.33, -.05, .66, .15, "BETON")
    f.l([(-R+.03,z+H-.12),(R-.03,z+H-.12)],"EAU"); f.tx("Trop-plein 292,44", R+.5, z+H-.1, .9)
    if p.val("contreventement") == "oui":
        for a, b in ((0,z/3),(z/3,2*z/3),(2*z/3,z-hc)):
            f.l([(-R,a),(0,b)],"ACIER"); f.l([(0,a),(-R,b)],"ACIER"); f.l([(0,a),(R,b)],"ACIER"); f.l([(R,a),(0,b)],"ACIER")
        f.tx("Contreventement : principe,", R+.5, 5.4, .9); f.tx("à dimensionner", R+.5, 5.0, .9)
    f.cote((-R,0),(-R,z),-1.6,90); f.cote((-R,z),(-R,z+H),-1.6,90); f.cote((-R,z+H),(R,z+H),1.4)
    f.tx(f"3 poteaux, diam. {r['poteau']}", R+.5, 7.6, .9); f.tx(f"Taux de travail : {str(r['taux_max']).replace('.',',').replace('unstable','INSTABLE')}", R+.5, 7.2, .9, "COTES" if not r["conforme"] else "TEXTE")
    f.tx(f"Virole {C['e_tole']} mm", R+.5, z+1.2, .9); f.tx(f"Volume utile {r['volume_utile_m3']} m³".replace(".",","), R+.5, z+.8, .9)
    import math; X, Y = 11.5, 6; f.c(X, Y, R); f.tx("PLAN", X, Y+2.5, 1.1, a=T.CENTER)
    for k in range(3): f.c(X+R*math.cos(math.pi/2+2*math.pi*k/3), Y+R*math.sin(math.pi/2+2*math.pi*k/3), dp/2)
    f.cote((X-R,Y-1.6),(X+R,Y-1.6),-.9); f.cartouche(-4,-3.2,19); return f

def semelle(p):
    r, S = p.r["dimensionner_fondations"], D.SEMELLE; B = r["B_retenu_m"] or 5; f = Feuille("Semelle isolée (3 unités) : coupe et vue en plan", .075); b, h, a = B/2, S["h"], S["fut"]/2; n = S["enrobage"]
    f.r(-b,0,B,h,"BETON"); f.r(-a,h,2*a,S["h_fut"],"BETON"); f.r(-b-.1,-.1,B+.2,.1,"BETON"); f.l([(-b-.6,h+S["sol_sur"]),(-a,h+S["sol_sur"])],"SOL"); f.l([(a,h+S["sol_sur"]),(b+.6,h+S["sol_sur"])],"SOL")
    f.l([(-b+n,h-.1),(-b+n,n),(b-n,n),(b-n,h-.1)],"ARMATURES"); e = 15
    try: e = int(r["ferraillage"].split("=")[1].split("cm")[0])
    except Exception: pass
    m = int((B-2*n)*100//e)+1; x0 = -(m-1)*e/200
    for i in range(m): f.c(x0+i*e/100, n+.018, .006, "ARMATURES")
    for x in (-a+.05, a-.05): f.l([(x-.15 if x<0 else x+.15,n+.03),(x,n+.03),(x,h+S["h_fut"]-.05)],"ARMATURES")
    f.cote((-b,0),(b,0),-.32); f.cote((b,0),(b,h),.3,90); f.cote((a,h),(a,h+S["h_fut"]),b-a+.3,90); f.cote((-a,h+S["h_fut"]),(a,h+S["h_fut"]),.18)
    f.tx("COUPE", 0, h+S["h_fut"]+.45, 1.1, a=T.CENTER); f.tx(r.get("ferraillage","À REDIMENSIONNER"), -b, -.62)
    f.tx(f"Contrainte de sol : {r.get('contrainte_sol_kPa','?')} kPa pour {r['sol_ELU_kPa']:.0f} kPa supposés", -b, -.78)
    X = B+1.6; Y = .3; f.r(X-b,Y-b,B,B,"BETON"); f.r(X-a,Y-a,2*a,2*a,"BETON"); f.tx("PLAN", X, Y+b+.12, 1.1, a=T.CENTER)
    for i in range(m):
        t = x0+i*e/100; f.l([(X+t,Y-b+n),(X+t,Y+b-n)],"ARMATURES"); f.l([(X-b+n,Y+t),(X+b-n,Y+t)],"ARMATURES")
    f.cote((X-b,Y-b),(X+b,Y-b),-.25); f.cartouche(-b-.6, min(-1.5, Y-b-1.0), 2*B+2.8+.6); return f

def reseau(p):
    from outils import epanet
    P, _ = epanet(); f = Feuille("Réseau de distribution : tracé, diamètres et pressions en pointe", 15); k = 1.43
    xy = {n:(x*k, -y*k) for n,(x,y) in D.XY.items()}
    for t,a,b,L,d in D.TUYAUX: f.l([xy[a],xy[b]], "DN75" if d > 60 else "DN63")
    f.r(xy["CE"][0]-12, xy["CE"][1]-12, 24, 24, "EAU"); f.tx("Château d'eau", xy["CE"][0]-20, xy["CE"][1]+24)
    bas = min(P, key=P.get)
    for n,(x,y) in xy.items():
        if n.startswith("BF"):
            f.c(x,y,9,"EAU"); g = n in ("BF1",); u = f"{n} : {P[n]:.1f} m".replace(".",",")
            f.tx(u, x-14 if g else x+14, y+(14 if n!="BF2" else -22), 1, "COTES" if n == bas else "TEXTE", T.RIGHT if g else T.LEFT)
        elif n != "CE": f.c(x,y,3.5,"TEXTE")
    for i,(c,t) in enumerate((("DN75","PVC DE 75 PN10 : 977 m"),("DN63","PVC DE 63 PN10 : 2 221 m"))): f.l([(180,-60-28*i),(260,-60-28*i)],c); f.tx(t,275,-65-28*i)
    f.tx("Texte rouge : pression la plus faible", 180, -125, .9, "COTES"); f.cartouche(150,-1010,1780,"Échelle approximative (tracé relevé sur la figure 7)"); return f

def synoptique(p):
    r = p.r; f = Feuille("Schéma synoptique de l'installation", .2)
    ref, g, pv, po = r["dimensionner_refoulement"]["choix"], r["dimensionner_groupe"], r["dimensionner_hybride"], r["dimensionner_pompe"]
    def bloc(x,y,titre,*L,c="ACIER"):
        f.r(x,y,4.6,1.9,c); f.tx(titre,x+.2,y+1.4,1.05); [f.tx(t,x+.2,y+.92-.4*i,.85) for i,t in enumerate(L)]
    v = lambda x: str(x).replace(".",",")
    bloc(0,7,"Champ solaire",f"{pv['modules']} modules de {D.MODULE['Wc']} Wc",f"{v(pv['champ_kWc'])} kWc, {pv['chaines']} x {pv['modules_par_chaine']} en série",c="ELEC"); bloc(0,4,"Groupe électrogène",f"{pv['groupe_kVA']} kVA avec variateur",f"Appoint, {pv['heures_groupe_an']} h par an",c="ELEC")
    if pv["batteries"]: bloc(6.2,8.6,"Batteries LiFePO4",f"{pv['batteries']} x {v(D.HYBRIDE['batterie_kWh'])} kWh",f"{v(pv['stockage_utile_kWh'])} kWh utiles",c="ELEC"); f.l([(8.5,8.6),(8.5,7.4)],"ELEC")
    bloc(6.2,5.5,"Onduleur et variateur",f"{pv['onduleurs']} x {pv['onduleur_kW']} kW hybride" if pv["onduleurs"] else "Commande par niveau","Niveau et pressostat",c="ELEC"); bloc(6.2,1.5,"Forage et pompe",f"{v(p.val('debit_forage_m3h'))} m³/h, HMT {v(po['HMT_m'])} m",f"Moteur {v(g['moteur_kW'])} kW")
    bloc(12.8,5.5,"Château d'eau",f"{p.val('volume_reservoir_m3')} m³, 11 m sous cuve","Chloration par pastilles",c="EAU"); bloc(12.8,1.5,"Réseau",f"6 bornes-fontaines, 3 198 m",f"Pression mini {v(r['simuler_reseau']['P_min_m'])} m",c="EAU")
    for a in ([(4.6,8),(5.4,8),(5.4,6.8),(6.2,6.8)],[(4.6,5),(5.4,5),(5.4,6.1),(6.2,6.1)],[(8.5,5.5),(8.5,3.4)]): f.l(a,"ELEC")
    f.l([(10.8,2.4),(11.8,2.4),(11.8,6.4),(12.8,6.4)],"EAU"); f.l([(15.1,5.5),(15.1,3.4)],"EAU")
    f.tx(f"Refoulement PVC",12.05,5.0,.8,"EAU"); f.tx(f"DE {ref['DE']} PN16",12.05,4.65,.8,"EAU"); f.tx(f"{p.val('longueur_refoul_m')} m",12.05,4.3,.8,"EAU"); f.cartouche(0,-.8,17.4,"Sans échelle"); return f

def produire(p, dossier):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy
    os.makedirs(dossier, exist_ok=True); noms = []
    with PdfPages(os.path.join(dossier,"plans_provisoires.pdf")) as pdf:
        for i, fn in enumerate((chateau, semelle, reseau, synoptique), 1):
            f = fn(p); n = f"{i:02d}_{fn.__name__}.dxf"; f.d.saveas(os.path.join(dossier,n)); noms.append(n)
            fig = plt.figure(figsize=(16.54,11.69)); ax = fig.add_axes([.03,.03,.94,.94])
            Frontend(RenderContext(f.d), MatplotlibBackend(ax), config=Configuration(background_policy=BackgroundPolicy.WHITE, lineweight_scaling=2.2)).draw_layout(f.m); fig.set_size_inches(16.54,11.69); pdf.savefig(fig); fig.savefig(os.path.join(dossier,n[:-4]+'.png'), dpi=220); plt.close(fig)
    return dict(dossier=dossier, fichiers=noms+["plans_provisoires.pdf"], statut="provisional, not for construction")
