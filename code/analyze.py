import numpy as np, itertools, json, math
from scipy import stats
GENS=['mt19937','pcg64','philox','sfc64']
R=200; MEAS=10000
BETA_C=0.5*np.log(1+np.sqrt(2)); N=24*24
ONS=-np.sqrt(2)

def tau_int(x, cut=None):
    """Integrated autocorrelation time, automatic windowing (Sokal)."""
    x = x - x.mean(); n=len(x)
    f = np.fft.rfft(x, 2*n); acf = np.fft.irfft(f*np.conj(f))[:n].real
    acf /= acf[0]
    tau = 0.5; 
    for W in range(1, n):
        tau += acf[W]
        if W >= 6*tau: break
    return max(tau, 0.5)

res={}
for g in GENS:
    means=[]; cvs=[]; taus=[]
    for r in range(R):
        E=np.fromfile(f'series/{g}_{r:03d}.bin')
        means.append(E.mean())
        cvs.append(BETA_C**2 * N * E.var(ddof=1))
        if r < 20: taus.append(tau_int(E))
    means=np.array(means); cvs=np.array(cvs)
    res[g]=dict(E=means.mean(), E_sem=means.std(ddof=1)/math.sqrt(R),
                s_rep=means.std(ddof=1),
                Cv=cvs.mean(), Cv_sem=cvs.std(ddof=1)/math.sqrt(R),
                tau=float(np.mean(taus)), R=R)
    print(f"{g:9s} <E>/N = {res[g]['E']:.6f} +/- {res[g]['E_sem']:.6f}   "
          f"Cv = {res[g]['Cv']:.4f} +/- {res[g]['Cv_sem']:.4f}   tau_int = {res[g]['tau']:.2f}")

print(f"\nOnsager infinite lattice: {ONS:.6f}")
grand=np.mean([res[g]['E'] for g in GENS])
print(f"grand mean = {grand:.6f}, deviation = {abs(grand-ONS)/abs(ONS)*100:.3f}%  (1/L = {100/24:.2f}%)")

print("\n=== pairwise Welch t-tests, R=200 each ===")
rows=[]
for a,b in itertools.combinations(GENS,2):
    d=res[a]['E']-res[b]['E']; se=math.hypot(res[a]['E_sem'],res[b]['E_sem'])
    t=d/se
    num=(res[a]['E_sem']**2+res[b]['E_sem']**2)**2
    den=res[a]['E_sem']**4/(R-1)+res[b]['E_sem']**4/(R-1)
    df=num/den
    p=2*stats.t.sf(abs(t),df)
    rows.append((a,b,abs(d),t,df,p))
    print(f"{a:9s} vs {b:9s} |diff|={abs(d):.5f}  t={t:+.2f}  df={df:.0f}  p={p:.3f}")
bonf=0.05/6
print(f"\nBonferroni threshold: {bonf:.4f}")
print("significant uncorrected:", [(r[0],r[1],round(r[5],4)) for r in rows if r[5]<0.05] or "none")
print("significant corrected:  ", [(r[0],r[1]) for r in rows if r[5]<bonf] or "none")

# one-way ANOVA across all four
allm=[np.array([np.fromfile(f'series/{g}_{r:03d}.bin').mean() for r in range(R)]) for g in GENS]
F,p=stats.f_oneway(*allm)
print(f"\none-way ANOVA across four generators: F={F:.3f}, p={p:.3f}")

# detection floor for a pair
sepair=math.hypot(res['pcg64']['E_sem'],res['sfc64']['E_sem'])
print(f"pairwise detection floor (80% power): {2.80*sepair:.5f}")
json.dump({'res':res,'pairs':[(a,b,d,t,df,p) for a,b,d,t,df,p in rows],
           'anova':[float(F),float(p)]}, open('ising_R200.json','w'), indent=1)
