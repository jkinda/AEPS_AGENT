"""Decision window for the engineer. The checks are plain functions, so they can be tested without a window."""
import dossier_kpuere as D
SAISIE = "valeur saisie par l'ingénieur"

def valider(cle, texte, preuve, choix):
    """Return (value, justification) or raise ValueError with a message the engineer can act on."""
    t = str(texte).strip().replace(",", "."); preuve = " ".join(preuve.split())
    if not t: raise ValueError("Choisissez une valeur du document ou saisissez la vôtre.")
    source = next((s for v, s in choix if str(v) == t), None)
    if isinstance(choix[0][0], str):
        if source is None: raise ValueError("Choisissez : " + ", ".join(v for v, _ in choix))
        val = t
    else:
        try: val = float(t)
        except ValueError: raise ValueError("Saisissez seulement un nombre, par exemple 5,0") from None
        source = source or next((s for v, s in choix if v == val), None)
        lo, hi = D.PLAGES[cle]
        if not lo <= val <= hi: raise ValueError(f"{val:g} sort de la plage plausible de {lo:g} à {hi:g} {D.UNITES.get(cle,'')}. Vérifiez l'unité.")
    if len(preuve) < 5: raise ValueError("Écrivez votre preuve : une mesure, un rapport, une date ou un nom.")
    return val, f"{preuve} [{('' if source.startswith('option') else 'document : ') + source if source else SAISIE}]"

def demander(cle, choix, pourquoi):
    import tkinter as tk
    from tkinter import ttk
    rep = {"r": None}; w = tk.Tk(); w.title("Décision de l'ingénieur"); w.resizable(False, False); w.attributes("-topmost", True)
    f = ttk.Frame(w, padding=22); f.grid(); u = D.UNITES.get(cle, ""); P = "Segoe UI"
    ttk.Label(f, text=D.LIBELLES.get(cle, cle), font=(P, 16, "bold"), wraplength=560).grid(sticky="w")
    ttk.Label(f, text=(D.IMPACT[cle] + "\n\n" + pourquoi.replace("Variantes calculées : ", "").replace(" ; ", "\n") if cle in D.CHOIX else "Le document donne des valeurs contradictoires. " + D.IMPACT.get(cle, pourquoi)), font=(P, 11), wraplength=560).grid(sticky="w", pady=(4, 12))
    v = tk.StringVar(value=""); autre = tk.StringVar(); err = tk.StringVar()
    for val, src in choix:
        ttk.Radiobutton(f, text=f"{val} {u}", value=str(val), variable=v).grid(sticky="w")
        ttk.Label(f, text=src, font=(P, 9), foreground="#555", wraplength=520).grid(sticky="w", padx=24, pady=(0, 6))
    if not isinstance(choix[0][0], str):
        l = ttk.Frame(f); l.grid(sticky="w", pady=(4, 0))
        ttk.Radiobutton(l, text="Autre valeur :", value="__autre__", variable=v).grid(row=0, column=0)
        e = ttk.Entry(l, textvariable=autre, width=12, font=(P, 11)); e.grid(row=0, column=1, padx=8); ttk.Label(l, text=u).grid(row=0, column=2)
        autre.trace_add("write", lambda *_: v.set("__autre__"))
    ttk.Label(f, text="Votre preuve (obligatoire)", font=(P, 11, "bold")).grid(sticky="w", pady=(14, 2))
    tx = tk.Text(f, width=66, height=3, font=(P, 10), wrap="word"); tx.grid(sticky="w")
    ttk.Label(f, textvariable=err, foreground="#b00020", font=(P, 10), wraplength=560).grid(sticky="w", pady=(8, 0))
    def ok(*_):
        try: rep["r"] = valider(cle, autre.get() if v.get() == "__autre__" else v.get(), tx.get("1.0", "end"), choix)
        except ValueError as x: err.set(str(x)); return
        w.destroy()
    b = ttk.Frame(f); b.grid(sticky="e", pady=(12, 0))
    ttk.Button(b, text="Laisser ouvert et arrêter", command=w.destroy).grid(row=0, column=0, padx=8)
    ttk.Button(b, text="Confirmer la décision", command=ok).grid(row=0, column=1)
    w.bind("<Escape>", lambda *_: w.destroy()); w.bind("<Control-Return>", ok)
    w.update_idletasks(); w.geometry(f"+{(w.winfo_screenwidth()-w.winfo_width())//2}+{(w.winfo_screenheight()-w.winfo_height())//3}")
    w._test = dict(v=v, autre=autre, tx=tx, ok=ok, err=err)          # used by the automatic test
    if demander.essai: w.after(300, lambda: demander.essai(w))
    w.mainloop(); return rep["r"]
demander.essai = None
