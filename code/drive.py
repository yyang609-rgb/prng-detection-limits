import numpy as np, subprocess, os, time, json, sys
BETA_C = 0.5*np.log(1+np.sqrt(2))
GENS = {'mt19937':np.random.MT19937,'pcg64':np.random.PCG64,
        'philox':np.random.Philox,'sfc64':np.random.SFC64}
L, THERM, MEAS, REPS = 24, 2000, 10000, 200
MASTER = 20260508
os.makedirs('series', exist_ok=True)
t0=time.time()
for g,BG in GENS.items():
    children = np.random.SeedSequence(MASTER).spawn(REPS)
    for r in range(REPS):
        out=f'series/{g}_{r:03d}.bin'
        if os.path.exists(out): continue
        rng = np.random.Generator(BG(children[r]))
        p = subprocess.Popen(['./wolff',str(L),str(THERM),str(MEAS),out,f'{BETA_C:.12f}'],
                             stdin=subprocess.PIPE)
        try:
            while p.poll() is None:
                p.stdin.write(rng.integers(0,2**32,size=1<<20,dtype=np.uint32).tobytes())
        except BrokenPipeError:
            pass
        try: p.stdin.close()
        except Exception: pass
        p.wait()
    print(f'{g}: done  ({time.time()-t0:.0f}s)', flush=True)
print('total', round(time.time()-t0,1),'s')
