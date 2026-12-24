"""Dimensionnement hybride : champ solaire + batteries + groupe électrogène, pour une pompe à débit constant.
Bilan toutes les 10 minutes. Le débit du forage est un plafond : le soleil de midi ne peut pas pomper plus vite,
c'est pourquoi un pompage long demande des batteries ou un groupe.

Seul, pour un autre projet :  python energie.py --volume 65.5 --debit 5 --hmt 138 --irradiation 5.6 --couverture 90
"""
import math
import dossier_kpuere as D
PAS = 1/6                                                                    # heure

def soleil(t, H, lever=6., duree=12.):
    """Éclairement (kW/m²) : demi-sinusoïde dont l'intégrale vaut H kWh/m²/j."""
    x = (t-lever)/duree
    return H*math.pi/(2*duree)*math.sin(math.pi*x) if 0 < x < 1 else 0.

def angstrom(h_insolation, latitude, jour=228):
    """Irradiation horizontale estimée par les heures d'insolation (Ångström-Prescott, a = 0,25, b = 0,50)."""
    f, d = math.radians(latitude), math.radians(23.45*math.sin(math.radians(360*(284+jour)/365)))
    w = math.acos(-math.tan(f)*math.tan(d)); N = 24*w/math.pi
    H0 = 24/math.pi*1.367*(1+.033*math.cos(2*math.pi*jour/365))*(math.cos(f)*math.cos(d)*math.sin(w)+w*math.sin(f)*math.sin(d))
    return H0*(.25+.5*h_insolation/N)

def fenetre_pompage(T, milieu=12.):
    a = min(max(0, milieu-T/2), 24-T); return a, a+T

def simuler(P, kWc, kWh, T, jours, h=D.HYBRIDE, debut=None, trace=False):
    """P : puissance électrique appelée (kW) ; jours : irradiations successives (kWh/m²/j), répétées jusqu'au régime établi.
    Règle : solaire, puis batteries, puis groupe. Quand le groupe tourne, il porte toute la pompe et le soleil charge les batteries."""
    a, b = (debut, debut+T) if debut is not None else fenetre_pompage(T)
    bas, haut = kWh*(1-h["profondeur"]), kWh; e = haut; eta, rb = h["rend_onduleur"], math.sqrt(h["rend_batterie"]); n = round(24/PAS)
    cumul, tours = None, 0
    for tour in range(24):                                                   # 12 passages de mise en régime, puis moyenne
        r = dict(charge=0., groupe=0., heures_groupe=0., perdu=0., pv=0., decharge=0., demarrages=0); courbe = []; marche = False; e0 = e
        for H in jours:
            for i in range(n):
                t = i*PAS; pv = kWc*soleil(t+PAS/2, H)*h["rend_champ"]*PAS       # kWh continu
                part = max(0., min(t+PAS, b)-max(t, a))/PAS; dem = P*part*PAS; g = dec = ch = 0.; besoin = dem/eta
                if part > 0:
                    manque = max(0., besoin-pv); dispo = max(0., e-bas)*rb
                    if marche and (pv >= besoin or e >= bas+h["reprise"]*(haut-bas) > bas): marche = False
                    if not marche and manque > dispo+1e-9: marche = True; r["demarrages"] += 1
                    if marche: g = dem; besoin = 0.; r["heures_groupe"] += part*PAS
                else: marche = False
                if pv >= besoin: ch = min((pv-besoin)*rb, haut-e, h["regime_max"]*kWh*PAS); e += ch; r["perdu"] += pv-besoin-ch/rb
                else: dec = besoin-pv; e -= dec/rb
                r["charge"] += dem; r["groupe"] += g; r["pv"] += pv; r["decharge"] += dec
                if trace: courbe.append((t, dem/PAS, pv*eta/PAS, g/PAS, 100*e/haut if haut else 0))
        if abs(e-e0) < 1e-6: cumul, tours = dict(r), 1; break                # cycle parfaitement répété
        if tour >= 12: cumul = {k: v+(cumul or {}).get(k, 0) for k, v in r.items()}; tours += 1; fin = e; debut_e = e0 if tours == 1 else debut_e
    r = {k: v/tours for k, v in cumul.items()}; r["ecart_stock"] = 0. if abs(e-e0) < 1e-6 else (fin-debut_e)/tours; r["part_solaire"] = 1-r["groupe"]/r["charge"]
    if trace: r["courbe"] = courbe
    return r

def sans_batterie(P, kWc, T, H, h=D.HYBRIDE):
    """Pompe à vitesse variable au fil du soleil, puis groupe à plein débit pour le volume restant."""
    vol = pv = 0.
    for i in range(round(24/PAS)):
        x = min(1., kWc*soleil((i+.5)*PAS, H)*h["rend_champ"]*h["rend_onduleur"]/P); s = h["seuil_pompe"]
        vol += max(0., (x-s)/(1-s))*PAS
    vol = min(vol, T); return dict(charge=P*T, groupe=P*(T-vol), heures_groupe=T-vol, part_solaire=vol/T, decharge=0., demarrages=int(vol < T))

def jours_types(H, h=D.HYBRIDE):
    """Suite de 5 jours de moyenne H, dont un jour couvert."""
    c = h["jour_couvert"]; return [H*(5-c)/4]*2 + [H*c] + [H*(5-c)/4]*2

def chaines(n):
    """Répartit n modules en chaînes égales compatibles avec l'onduleur hybride ; None si impossible."""
    lo, hi = D.HYBRIDE["modules_serie"]
    return next(((s, n//s) for s in range(hi, lo-1, -1) if n % s == 0), None)

def onduleur(P, kWc, h=D.HYBRIDE):
    """Plus petit modèle, ou plusieurs unités du plus gros en parallèle. Marge de 25 % sur la pompe."""
    besoin = max(1.25*P, kWc/h["ratio_pv"]); g = h["onduleurs_kW"]
    x = next((o for o in g if o >= besoin), None)
    return (1, x) if x else (math.ceil(besoin/g[-1]), g[-1])

def cout(P, n, nb, Tm, H, h=D.HYBRIDE, gasoil=None, prix_bat=None):
    """Investissement énergie (hors groupe, commun à toutes les variantes) et coût actualisé sur la durée d'étude."""
    kWc = n*D.MODULE["Wc"]/1000; u = (1+h["actualisation"]); L = h["duree_ans"]; pb = h["prix_batterie"] if prix_bat is None else prix_bat; gz = h["prix_gasoil"] if gasoil is None else gasoil
    if nb: m = simuler(P, kWc, nb*h["batterie_kWh"], Tm, jours_types(H), h); nj = 5
    else:
        l = [sans_batterie(P, kWc, Tm, x, h) for x in jours_types(H)]; m = {k: sum(x[k] for x in l) for k in ("groupe","heures_groupe","charge","decharge")}; nj = 5
    an = 365/nj; litres = m["groupe"]*h["gasoil_l_kWh"]*an; heures = m["heures_groupe"]*an
    cyc = m["decharge"]*an/(nb*h["batterie_kWh"]*h["profondeur"]) if nb else 0
    vie = min(h["vie_batterie_ans"], h["cycles_batterie"]/cyc) if cyc else h["vie_batterie_ans"]
    k, cond = onduleur(P, kWc); inv = n*D.MODULE["prix"] + (nb*pb + k*cond*h["prix_onduleur_kW"] if nb else 0)
    ann = litres*gz + heures*h["entretien_groupe_h"]; va = ann*sum(u**-i for i in range(1, L+1)); t = vie
    while nb and t < L: va += nb*pb/u**t*(1 if L-t >= vie else (L-t)/vie); t += vie     # dernier remplacement au prorata
    return dict(investissement=round(inv), gasoil_L_an=round(litres), heures_groupe_an=round(heures), exploitation_an=round(ann), global_actualise=round(inv+va), vie_batterie_ans=round(vie, 1), part_solaire_annuelle=1-m["groupe"]/m["charge"])

def grille(P, T, Tm, H, nmax=90, bmax=24, **k):
    """Toutes les combinaisons modules x batteries, avec couverture du jour de pointe et coût global."""
    h = k.pop("h", D.HYBRIDE); out = []; besoin = P*T/(H*h["rend_champ"])/(D.MODULE["Wc"]/1000)
    nmax, pn = max(nmax, math.ceil(2.6*besoin)), max(1, round(besoin/45)); bmin = math.ceil(P/h["rend_onduleur"]/(h["regime_max"]*h["batterie_kWh"])); pb = max(1, round(P/5)); bmax = max(bmax, bmin+20*pb)
    for n in range(D.HYBRIDE["modules_serie"][0], nmax+1, pn):
        if not chaines(n): continue
        kWc = n*D.MODULE["Wc"]/1000
        if kWc > 3*P*T/(H*h["rend_champ"]): break
        for nb in [0]+list(range(bmin, bmax+1, pb)):
            s = simuler(P, kWc, nb*h["batterie_kWh"], T, [H], h) if nb else sans_batterie(P, kWc, T, H, h)
            out.append(dict(modules=n, batteries=nb, part=s["part_solaire"]))
            if s["part_solaire"] > .9999: break
    return out

def meilleur(g, cible, P, Tm, H, cache, **k):
    """La moins chère des combinaisons qui atteignent la couverture demandée (en %) le jour de pointe."""
    ok = []
    for x in g:
        if 100*x["part"] >= cible-.05:
            c = (x["modules"], x["batteries"])
            if c not in cache: cache[c] = cout(P, *c, Tm, H, **k)
            ok.append({**x, **cache[c]})
    return min(ok, key=lambda x: x["global_actualise"]) if ok else None

def groupe(P, h=D.HYBRIDE, declassement=.95):
    S = P/h["cosphi_groupe"]/declassement; std = next((g for g in D.GROUPES_kVA if g >= 1.1*S), None)
    return dict(S_requise_kVA=round(S, 1), groupe_kVA=std, taux_charge_pct=round(100*P/(std*h["cosphi_groupe"])) if std else None)

if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser(description="Champ solaire, batteries et groupe pour un pompage")
    for n, d, t in (("volume",65.5,"volume du jour de pointe, m³/j"),("volume-moyen",None,"volume du jour moyen, m³/j"),("debit",5.,"débit d'exploitation, m³/h"),("hmt",138.,"hauteur manométrique totale, m"),("irradiation",5.6,"kWh/m²/j, mois défavorable"),("couverture",90.,"part solaire minimale du jour de pointe, %"),("rendement-pompe",.55,"")): a.add_argument("--"+n, type=float, default=d, help=t)
    a = a.parse_args(); P = 2.725e-3*a.debit*a.hmt/a.rendement_pompe/D.HYBRIDE["rend_moteur"]/D.HYBRIDE["rend_variateur"]; T = a.volume/a.debit; Tm = (a.volume_moyen or a.volume/1.2)/a.debit
    if T > 24: raise SystemExit("Plus de 24 h de pompage par jour : il faut une autre ressource en eau.")
    g, cache = grille(P, T, Tm, a.irradiation), {}
    print(f"Pompe : {P:.2f} kW pendant {T:.1f} h, soit {P*T:.1f} kWh par jour de pointe. Groupe : {groupe(P)['groupe_kVA']} kVA avec variateur.")
    for c in sorted({0, 50, 70, 80, 90, 100, a.couverture}):
        x = meilleur(g, c, P, Tm, a.irradiation, cache)
        print(f"{'>' if c == a.couverture else ' '} couverture >= {c:3.0f} % : " + (f"{x['modules']} modules ({x['modules']*D.MODULE['Wc']/1000:.2f} kWc), {x['batteries']} batteries ({x['batteries']*D.HYBRIDE['batterie_kWh']:.1f} kWh), {x['gasoil_L_an']} l/an, investissement {x['investissement']/1e6:.1f} M, coût global {x['global_actualise']/1e6:.1f} M FCFA" if x else "impossible dans la grille"))
