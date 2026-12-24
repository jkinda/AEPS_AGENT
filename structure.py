"""Tank and foundation checks. Preliminary design, to be verified by a structural engineer.
Basis: EN 1990 factors (water taken as 1.35, level limited by the overflow), EN 1993-1-1 buckling curve c,
elastic section, gamma_M1 = 1.0. Wind follows the note's pressure x kh x ks x delta, with shape factor 1.0 (conservative assumption)."""
import math
import dossier_kpuere as D
C = D.CHATEAU

def section(ep, d=None):
    d = (d or C["d_poteau"])/10; di = d - ep/5                         # cm
    A = math.pi/4*(d*d-di*di); I = math.pi/64*(d**4-di**4)
    return dict(A=A, I=I, W=2*I/d, i=math.sqrt(I/A), dt=d*10/ep)

def charges(ep):
    r, h, hc = C["D"]/2, C["H"], C["h_cone"]; s = section(ep)
    cuve = (2*math.pi*r*math.hypot(r,hc) + 2*math.pi*r*h)*C["e_tole"]/1000*7850
    G = (cuve + C["n"]*s["A"]/1e4*7850*(C["sous_cuve"]+h+hc*2) + C["plateforme_kg"] + C["equip_kg"])*9.81/1000
    vol = math.pi*r*r*(h+hc/3)
    return G, (vol*1000+C["exploit_kg"])*9.81/1000, vol

def vent(q):
    p = q*C["kh"]*C["ks"]*C["delta"]/100                               # kPa
    Fc = p*(C["D"]*C["H"]+C["D"]*C["h_cone"]); Fp = p*C["n"]*C["d_poteau"]/1000*C["sous_cuve"]
    return p, Fc+Fp, Fc*(C["sous_cuve"]+C["H"]/2) + Fp*C["sous_cuve"]/2

COMBOS = [("1.35G+1.35Q+1.5W",1.35,1.35,1.5), ("1.35G+1.35Q",1.35,1.35,0), ("0.9G+1.5W, cuve vide",.9,0,1.5)]

def chateau(ep, contreventement, q):
    s, (G, Q, vol), (p, H, M) = section(ep), charges(ep), vent(q); n, fy, L = C["n"], C["fy"], C["sous_cuve"]
    lib = contreventement == "non"; K = 2.0 if lib else 1.0
    Ncr = math.pi**2*C["E"]*s["I"]*1e4/(K*L*1000)**2/1000; Npl = s["A"]*fy/10; lam = math.sqrt(Npl/Ncr)
    phi = .5*(1+.49*(lam-.2)+lam**2); chi = min(1, 1/(phi+math.sqrt(phi**2-lam**2)))
    lignes, reac = [], []
    for nom, g, qw, w in COMBOS:
        N0 = (g*G+qw*Q)/n
        axial = 0 if lib else w*M/(1.5*C["R"])                         # one column alone on its side: worst case
        mp = w*M/n if lib else w*p*C["d_poteau"]/1000*L**2/8           # sway cantilever, or local wind on a pinned column
        N = N0+axial; amp = 1/(1-N/Ncr) if N < Ncr else float("inf")
        u = N/(chi*Npl) + mp*amp/(s["W"]*fy/1000)
        lignes.append((nom, round(N,1), round(mp,1), round(u,2) if u < 99 else "unstable"))
        reac += [dict(cas=nom, N=N0+sg*axial, H=w*H/n, M=mp if lib else 0) for sg in ((1,-1) if axial else (1,))]
    us = [l[3] for l in lignes]; umax = "unstable" if "unstable" in us else max(us)
    Sd = min(2/3*C["fy"], 2/5*C["fu"]); t = 4.9*C["D"]*(C["H"]+C["h_cone"]-.3)/Sd + 1
    return dict(poids_acier_kN=round(G,1), eau_kN=round(Q,1), volume_utile_m3=round(vol,2), vent_total_kN=round(H,1), moment_base_kNm=round(M,1),
        poteau=f"{C['d_poteau']} x {ep} mm", A_cm2=round(s["A"],1), elancement_reduit=round(lam,2), chi=round(chi,2), classe3=s["dt"] <= 90,
        verifications=lignes, taux_max=umax, virole_requise_mm=round(t,2), virole_prevue_mm=C["e_tole"],
        conforme=umax != "unstable" and umax <= 1 and s["dt"] <= 90 and t <= C["e_tole"], reactions=reac)

def semelle(B, r, q_adm, S=D.SEMELLE):
    """One footing, one load case. Loads at the top of the plinth. Self-weight unfavourable 1.35, favourable 0.9."""
    beton = B*B*S["h"]+S["fut"]**2*S["h_fut"]; terre = (B*B-S["fut"]**2)*S["sol_sur"]; W = beton*S["gamma_c"]+terre*S["gamma_s"]
    M = r["M"] + r["H"]*(S["h"]+S["h_fut"]); out = {"ok": True, "sigma": 0, "beton": beton}
    for f in (1.35, .9):
        N = r["N"]+f*W
        if N <= 0: return {**out, "ok": False, "motif": "uplift"}
        e = M/N
        if e > B/3: return {**out, "ok": False, "motif": "overturning"}
        sig = N/((B-2*e)*B)
        if sig > q_adm: return {**out, "ok": False, "motif": "soil pressure", "sigma": sig}
        if N*S["tan_delta"] < r["H"]: return {**out, "ok": False, "motif": "sliding"}
        out["sigma"] = max(out["sigma"], sig)
    return out

def fondations(reactions, q_adm):
    S = D.SEMELLE; bon = lambda B: all(semelle(B, r, q_adm)["ok"] for r in reactions)
    B = next((b/10 for b in range(15, 51) if bon(b/10)), None)
    deux = [semelle(2.0, r, q_adm) for r in reactions]
    res = dict(semelle_2m_conforme=bon(2.0), motif_2m=next((x["motif"] for x in deux if not x["ok"]), None), B_retenu_m=B, h_m=S["h"], sol_ELU_kPa=q_adm)
    if B:
        x = [semelle(B, r, q_adm) for r in reactions]; sig = max(i["sigma"] for i in x); d = S["h"]-S["enrobage"]-.01
        bras = (B-S["fut"])/2+.15*S["fut"]; As = max(sig*bras**2/2/(.9*d*S["fe"]/1.15/10), 13*d)       # cm2/m, minimum 0.13 %
        esp = next((e for e in (20,15,12,10,8) if 1.131*100/e >= As), None)
        res.update(contrainte_sol_kPa=round(sig), beton_m3_total=round(3*x[0]["beton"],2), acier_cm2_m=round(As,2), ferraillage=f"HA12, e = {esp} cm, 2 sens" if esp else "HA12 insufficient")
    return res

def auditer_note():
    n = D.NOTE_ORIGINALE; A = math.pi/4*(n["d"]**2-n["di"]**2); vol = charges(4)[2]; F = lambda x: f"{x:.2f}".replace(".", ",")
    a = [] if abs(A/n["A_cm2"]-1) < .02 else [f"POTEAUX DU CHÂTEAU : section annoncée {F(n['A_cm2'])} cm², valeur exacte {F(A)} cm², soit une surestimation de {n['A_cm2']/A:.0f} fois (π au lieu de π/4)"]
    a.append("POTEAUX DU CHÂTEAU : flambement calculé avec K = 0,7 (têtes tenues) mais flexion en console libre ; flexion et compression ne sont jamais combinées")
    if abs(vol-n["volume"]) > .2: a.append(f"VOLUME DE LA CUVE : {F(n['volume'])} m³ compte le cône du toit comme de l'eau ; le volume jusqu'au trop-plein est de {F(vol)} m³")
    q = 50.69*C["kh"]
    if abs(q-n["qdyn"]) < .5: a.append(f"VENT : le coefficient de site {F(C['ks'])} est annoncé mais pas appliqué ({F(n['qdyn'])} daN/m² = 50,69 x {F(C['kh'])})")
    return a
