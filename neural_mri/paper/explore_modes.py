"""Exploratory (not registered): how reliable is each scan mode, and what does it see?
usage: explore_modes.py CONFIRM_RUNS STAGE2_RUNS CONFIRM_PROMPTS OUT.json"""
import glob, itertools, json, sys
import numpy as np
from scipy.stats import spearmanr
cr, sr, cp, out = sys.argv[1:]
PAIRS=[('gemma-2-2b','gemma-2-2b-it'),('Llama-3.2-3B','Llama-3.2-3B-Instruct'),('Qwen2.5-3B','Qwen2.5-3B-Instruct'),
 ('OLMo-2-0425-1B','OLMo-2-0425-1B-Instruct'),('Qwen3-1.7B-Base','Qwen3-1.7B'),('SmolLM3-3B-Base','SmolLM3-3B')]
MODES=['lesion zero','lesion mean_rest','fMRI attention','fMRI MLP','fMRI residual','FLAIR distance','FLAIR entropy']
rest=lambda v: float(np.mean(v[1:]))
def feat(s,mode):
    X=[]
    for p in s['prompts']:
        L,F=p['fmri']['layers'],p['flair']['layers']
        if mode.startswith('lesion'):
            v=[np.log(r['kl']+1e-6) for r in p['dti']['results'] if r['component']!='embed' and r['perturbation']==mode.split()[1]]
        elif mode=='fMRI attention': v=[np.log(rest(l['attn_out'])/rest(l['resid_post'])) for l in L]
        elif mode=='fMRI MLP': v=[np.log(rest(l['mlp_out'])/rest(l['resid_post'])) for l in L]
        elif mode=='fMRI residual': v=[np.log(rest(l['resid_post'])) for l in L]
        elif mode=='FLAIR distance': v=[np.log(l['kl'][-1]+1e-6) for l in F][:-1]
        else: v=[l['entropy'][-1] for l in F]
        X.append(v)
    X=np.array(X); assert np.isfinite(X).all(),(s['model'],mode); return X
g=np.linspace(0,1,20); ip=lambda v: np.interp(g,np.linspace(0,1,len(v)),v)
grid=lambda v,mode: np.r_[ip(v[0::2]),ip(v[1::2])] if mode.startswith('lesion') else ip(v)
def load(d): return {(lambda s:(s['model'].split('/')[1],s))(json.load(open(f)))[0]:json.load(open(f)) for f in sorted(glob.glob(d+'/*/*/scan.json'))}
P=json.load(open(cp)); csets={x:[i for i,p in enumerate(P) if p['set']==x] for x in 'ABCD'}
rep={}
for name,runs in(('confirm',cr),('stage2',sr)):
    S=load(runs)
    if name=='confirm': sets=csets; item=list(range(40)); rng_n=[1,2,5,10]
    else:
        q=next(iter(S.values()))['prompts']; items=list(dict.fromkeys(p['item'] for p in q)); item=[items.index(p['item']) for p in q]
        sets={x:[i for i,p in enumerate(q) if items.index(p['item'])%5%4==k and items.index(p['item'])%5<4 or (items.index(p['item'])%5==4 and items.index(p['item'])//5==k)] for k,x in enumerate('ABCD')}
        rng_n=[1,2,5,10]
    pairs=[p for p in PAIRS if p[0] in S]; rep[name]={'n_models':len(S),'set_sizes':{k:len(v) for k,v in sets.items()},'modes':{}}
    for mode in MODES:
        X={m:feat(S[m],mode) for m in S}; rng=np.random.default_rng(20261231)
        A={m:{x:X[m][sets[x]].mean(0) for x in sets} for m in S}; c=list(itertools.combinations(sets,2))
        # agreement by number of prompts, disjoint items
        n_it=max(item)+1; curve={}
        for n in rng_n:
            r={m:[] for m in S}
            for _ in range(200):
                pick=rng.permutation(n_it)[:2*n]; idx=[int(rng.choice([i for i in range(len(item)) if item[i]==t])) for t in pick]
                for m in S: r[m].append(spearmanr(X[m][idx[:n]].mean(0),X[m][idx[n:]].mean(0))[0])
            v=[float(np.mean(r[m])) for m in S]; curve[n]=[round(min(v),3),round(float(np.mean(v)),3),round(max(v),3)]
        low={m:round(float(min(spearmanr(A[m][a],A[m][b])[0] for a,b in c)),3) for m in S}
        fam=lambda m: next(i for i,p in enumerate(pairs) if m in p)
        G={m:{x:grid(A[m][x],mode) for x in sets} for m in S}
        # agreement left after removing the depth curve shared by the OTHER families
        own={}
        for m in S:
            o=[k for k in S if fam(k)!=fam(m)]; cen={x:np.mean([G[k][x] for k in o],0) for x in sets}
            zz={x:(G[m][x]-G[m][x].mean())-(cen[x]-cen[x].mean()) for x in sets}
            own[m]=round(float(np.mean([np.corrcoef(zz[a],zz[b])[0,1] for a,b in c])),3)
        kinds={'same':[],'sibling':[],'other':[]}
        for m,n in itertools.combinations_with_replacement(S,2):
            for a,b in c: kinds['same' if m==n else 'sibling' if fam(m)==fam(n) else 'other'].append(np.corrcoef(G[m][a],G[n][b])[0,1])
        told={}
        for p in pairs:
            k=0
            for h in sets:
                ce={m:np.mean([A[m][x] for x in sets if x!=h],0) for m in p}
                for m,z in(p,p[::-1]): k+=int(np.linalg.norm(A[m][h]-ce[m])<np.linalg.norm(A[m][h]-ce[z]))
            told[p[0]]=k
        rep[name]['modes'][mode]={'curve':curve,'lowest_set_agreement':low,'n_reliable':sum(v>=.8 for v in low.values()),
          'beyond_shared_depth_curve':own,'similarity':{k:round(float(np.mean(v)),3) for k,v in kinds.items()},'told_apart':told,'n_told':sum(v>=7 for v in told.values())}
        d=rep[name]['modes'][mode]; print(name,mode,'|',curve,'|rel',d['n_reliable'],'min',min(low.values()),'|own',min(own.values()),round(np.mean(list(own.values())),2),'|',d['similarity'],'|',list(told.values()),d['n_told'])
    print(rep[name]['set_sizes'])
json.dump(rep,open(out,'w'),indent=1,sort_keys=True)
