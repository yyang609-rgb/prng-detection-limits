import numpy as np, math, json
GENS=['mt19937','pcg64','philox','sfc64']; R=200; MEAS=10000
def tau_int(x):
    x=x-x.mean(); n=len(x)
    f=np.fft.rfft(x,2*n); acf=np.fft.irfft(f*np.conj(f))[:n].real; acf/=acf[0]
    tau=0.5
    for W in range(1,n):
        tau+=acf[W]
        if W>=6*tau: break
    return max(tau,0.5)
print("Cross-check: between-replication SE vs autocorrelation-corrected within-run SE\n")
for g in GENS:
    means=[];  corr=[]
    for r in range(R):
        E=np.fromfile(f'series/{g}_{r:03d}.bin'); means.append(E.mean())
        if r<40:
            t=tau_int(E)
            corr.append(E.std(ddof=1)/math.sqrt(MEAS)*math.sqrt(2*t))
    means=np.array(means)
    between=means.std(ddof=1)/math.sqrt(R)
    within=np.mean(corr)/math.sqrt(R)
    naive=np.mean([np.fromfile(f'series/{g}_{r:03d}.bin').std(ddof=1)/math.sqrt(MEAS) for r in range(40)])/math.sqrt(R)
    print(f"{g:9s} between-rep SE={between:.6f}   autocorr-corrected within-run SE={within:.6f}   "
          f"naive(uncorrected)={naive:.6f}   ratio between/corrected={between/within:.2f}")
