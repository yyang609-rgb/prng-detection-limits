import numpy as np, subprocess, os, math, time
BETA_C=0.5*math.log(1+math.sqrt(2))
os.makedirs('verify',exist_ok=True)
def run(L,gen,BG,R=200,therm=2000,meas=10000):
    means=[]
    ch=np.random.SeedSequence(20260508).spawn(R)
    for r in range(R):
        out=f'verify/{gen}_L{L}_{r:03d}.bin'
        if not os.path.exists(out):
            rng=np.random.Generator(BG(ch[r]))
            p=subprocess.Popen(['./wolff',str(L),str(therm),str(meas),out,f'{BETA_C:.12f}'],stdin=subprocess.PIPE)
            try:
                while p.poll() is None:
                    p.stdin.write(rng.integers(0,2**32,size=1<<20,dtype=np.uint32).tobytes())
            except BrokenPipeError: pass
            try: p.stdin.close()
            except Exception: pass
            p.wait()
        means.append(np.fromfile(out).mean())
    m=np.array(means); return m.mean(), m.std(ddof=1)/math.sqrt(R)
EXACT={8:-1.49158911, 10:-1.47624291}
t0=time.time()
for L in (8,10):
    mu,se=run(L,'pcg64',np.random.PCG64)
    z=(mu-EXACT[L])/se
    print(f"L={L:2d}  simulation {mu:.6f} +/- {se:.6f}   exact {EXACT[L]:.6f}   "
          f"difference {mu-EXACT[L]:+.6f} = {z:+.2f} sigma")
print(f"({time.time()-t0:.0f}s)")
