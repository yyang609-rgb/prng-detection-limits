import subprocess, numpy as np, re, collections, json, os
GENS={'pcg64':np.random.PCG64}
TESTS=[0,2,8,9,15,100,101,102,203]
SEEDS=[20260508,1,42,987654321,555555]
BYTES=200*1024*1024
counts=collections.defaultdict(list); detail=collections.defaultdict(collections.Counter)
for g,BG in GENS.items():
    for si,seed in enumerate(SEEDS):
        f=f'/tmp/{g}_{si}.bin'
        if not os.path.exists(f):
            rng=np.random.Generator(BG(np.random.SeedSequence(seed)))
            with open(f,'wb') as fh:
                left=BYTES
                while left>0:
                    n=min(left, 1<<24)
                    fh.write(rng.integers(0,2**32,size=n//4,dtype=np.uint32).tobytes()); left-=n
        log=""
        for d in TESTS:
            log+=subprocess.run(['dieharder','-g','201','-f',f,'-d',str(d)],
                                capture_output=True,text=True).stdout
        os.remove(f)
        w=[l.split('|')[0].strip() for l in log.splitlines() if 'WEAK' in l]
        fail=[l.split('|')[0].strip() for l in log.splitlines() if 'FAILED' in l]
        counts[g].append((len(w),len(fail)))
        for t in w: detail[g][t]+=1
        print(f"{g:9s} seed {si}: WEAK={len(w):2d} FAILED={len(fail):2d}  weak on {sorted(set(w))}", flush=True)
print()
for g in GENS:
    print(f"{g:9s} WEAK counts across 5 seeds: {[c[0] for c in counts[g]]}   recurrence: {dict(detail[g])}")
json.dump({g:{'counts':counts[g],'detail':dict(detail[g])} for g in GENS}, open('seed_pcg64.json','w'), indent=1)
