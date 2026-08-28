"""Regenerate all six thesis figures in one consistent style."""
import csv, json, collections, math
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# ---------------- shared style ----------------
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif"],
    "font.size": 9,
    "axes.titlesize": 9.5,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "axes.linewidth": 0.7,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linewidth": 0.5,
    "figure.dpi": 150,
})
FIGSIZE = (6.2, 3.0)          # every figure, same footprint
INK   = "#1a1a1a"
GREY  = "#8c8c8c"
ACC   = "#3b5a80"             # single accent, print-safe
GENS  = ['randu','lcg32','mt19937','pcg64','pcg64dxsm','philox','sfc64',
         'xoshiro256p','xoshiro256p_rev']
MOD   = ['mt19937','pcg64','pcg64dxsm','philox','sfc64']
R = '/home/claude/usc_thesis/results'
OUT = '/home/claude/usc_thesis/figures'

def finish(fig, ax, name, ylabel=None, title=None):
    if ylabel: ax.set_ylabel(ylabel)
    if title:  ax.set_title(title, pad=6)
    fig.tight_layout(pad=0.5)
    fig.savefig(f"{OUT}/{name}.pdf")
    plt.close(fig)
    print("wrote", name)

# ---------------- 1. dieharder verdicts ----------------
rows=list(csv.DictReader(open(f'{R}/dieharder_summary.csv')))
c=collections.defaultdict(collections.Counter)
for r in rows: c[r['generator']][r['verdict']]+=1
P=[c[g]['PASSED'] for g in GENS]; W=[c[g]['WEAK'] for g in GENS]; F=[c[g]['FAILED'] for g in GENS]
x=np.arange(len(GENS))
fig,ax=plt.subplots(figsize=FIGSIZE)
ax.bar(x,P,color='white',edgecolor=INK,linewidth=0.7,label='PASSED')
ax.bar(x,W,bottom=P,color=GREY,edgecolor=INK,linewidth=0.7,hatch='//',label='WEAK')
ax.bar(x,F,bottom=np.array(P)+np.array(W),color=INK,edgecolor=INK,linewidth=0.7,label='FAILED')
ax.set_xticks(x); ax.set_xticklabels(GENS,rotation=35,ha='right')
ax.set_ylim(0,44)
ax.legend(frameon=False,ncol=3,loc='upper center',bbox_to_anchor=(0.5,1.16))
ax.grid(axis='x',visible=False)
finish(fig,ax,'fig_dieharder_verdicts','Dieharder outcomes (of 39)')

# ---------------- 2. speed, both instances ----------------
A={'mt19937':3.75,'pcg64':2.79,'pcg64dxsm':3.08,'philox':3.86,'sfc64':2.69}
B={r['generator']:float(r['ns_per_sample']) for r in csv.DictReader(open(f'{R}/speed.csv'))}
order=sorted(MOD,key=lambda g:A[g])
x=np.arange(len(order)); w=0.36
fig,ax=plt.subplots(figsize=FIGSIZE)
ax.bar(x-w/2,[A[g] for g in order],w,color='white',edgecolor=INK,linewidth=0.7,label='Instance A')
ax.bar(x+w/2,[B[g] for g in order],w,color=GREY,edgecolor=INK,linewidth=0.7,hatch='//',label='Instance B')
ax.set_xticks(x); ax.set_xticklabels(order,rotation=35,ha='right')
ax.legend(frameon=False,ncol=2,loc='upper center',bbox_to_anchor=(0.5,1.15))
ax.grid(axis='x',visible=False)
finish(fig,ax,'fig_speed','ns per uint32 sample')

# ---------------- 3. speed vs quality Pareto ----------------
score={g:c[g]['WEAK']+5*c[g]['FAILED'] for g in GENS}
fig,ax=plt.subplots(figsize=FIGSIZE)
for g in MOD:
    ax.scatter(A[g],score[g],s=34,color=ACC,zorder=3)
    ax.annotate(g,(A[g],score[g]),textcoords='offset points',xytext=(5,4),fontsize=7.5)
ax.set_xlim(2.5,4.1); ax.set_ylim(-0.4,3.0)
ax.set_xlabel('ns per sample (instance A)')
finish(fig,ax,'fig_pareto','Weighted failure score')

# ---------------- 4. NIST SP 800-22 false-positive ----------------
Ns=['1e5','1e6','1e7','1e8']
tests=['monobit','block_frequency','runs']
mark={'monobit':'o','block_frequency':'s','runs':'^'}
fig,ax=plt.subplots(figsize=FIGSIZE)
for t in tests:
    ys=[]
    for n in Ns:
        for r in csv.DictReader(open(f'{R}/nist_fp_N{n}.csv')):
            if r['test']==t: ys.append(float(r['fp_rate_empirical']))
    ax.plot(range(len(Ns)),ys,marker=mark[t],ms=4.5,lw=1.0,color=INK if t=='monobit' else GREY,
            ls={'monobit':'-','block_frequency':'--','runs':':'}[t],label=t.replace('_',' '))
ax.axhline(0.01,color=ACC,lw=0.9,ls='-.',label=r'nominal $\alpha=0.01$')
ax.set_xticks(range(len(Ns))); ax.set_xticklabels([f'$10^{n[-1]}$' for n in Ns])
ax.set_xlabel('bits per stream')
ax.legend(frameon=False,ncol=4,loc='upper center',bbox_to_anchor=(0.5,1.17))
ax.grid(axis='x',visible=False)
finish(fig,ax,'fig_nist_fp','empirical false-positive rate')

# ---------------- 5. Monte Carlo pi bias ----------------
mc={r['generator']:(float(r['bias']),float(r['sem'])) for r in csv.DictReader(open(f'{R}/mc_pi.csv'))}
order=MOD; x=np.arange(len(order))
fig,ax=plt.subplots(figsize=FIGSIZE)
ax.errorbar(x,[mc[g][0] for g in order],yerr=[2*mc[g][1] for g in order],
            fmt='o',ms=4.5,capsize=3,lw=1.0,color=INK,label=r'bias $\pm\,2$ SE')
ax.axhline(0,color=ACC,lw=0.9,ls='-.',label='zero bias')
ax.set_xticks(x); ax.set_xticklabels(order,rotation=35,ha='right')
ax.legend(frameon=False,ncol=2,loc='upper center',bbox_to_anchor=(0.5,1.15))
ax.grid(axis='x',visible=False)
finish(fig,ax,'fig_mc_pi',r'$\hat\pi - \pi$')

# ---------------- 6. Ising energy ----------------
d=json.load(open('/home/claude/ising/ising_R200.json'))['res']
order=['mt19937','pcg64','philox','sfc64']; x=np.arange(len(order))
E=[d[g]['E'] for g in order]; SE=[d[g]['E_sem'] for g in order]
fig,ax=plt.subplots(figsize=FIGSIZE)
ax.errorbar(x,E,yerr=[2*s for s in SE],fmt='o',ms=4.5,capsize=3,lw=1.0,color=INK,
            label=r'mean $\pm\,2$ SE, $R=200$')
ax.axhline(-1.440104,color=ACC,lw=0.9,ls='-.',label='exact, extrapolated')
ax.set_xticks(x); ax.set_xticklabels(order,rotation=35,ha='right')
ax.legend(frameon=False,ncol=2,loc='upper center',bbox_to_anchor=(0.5,1.15))
ax.grid(axis='x',visible=False)
finish(fig,ax,'fig_ising',r'$\langle E\rangle / N$')
