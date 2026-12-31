import json, matplotlib; matplotlib.use('Agg'); matplotlib.rcParams.update({'pdf.fonttype':42,'font.family':'DejaVu Sans','font.size':9})
import matplotlib.pyplot as plt
from collections import Counter
INK,SUB,GRID,B,O='#191919','#666666','#e4e4e4','#257de0','#f47230'
def clean(ax):
    for s in('top','right','left'): ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_color('#bbbbbb'); ax.tick_params(length=0,colors=SUB)
r=json.load(open('stage2_report.json'))['H3_case4_patterns']
fig,ax=plt.subplots(figsize=(7.2,3.1),dpi=200)
for y,(k,n) in enumerate((('gemma','Gemma-2-2B'),('llama','Llama-3.2-3B'),('qwen','Qwen2.5-3B'))):
    v=sorted(r[k]['per_item'].values()); seen=Counter()
    for x in v:
        key=round(x*2)/2; j=seen[key]; seen[key]+=1; ax.plot(x,y-.12-.085*j,'o',ms=5,color=B,alpha=.55,mec='white',mew=.5,zorder=3)
    lo,hi=r[k]['ci95']; ax.plot([lo,hi],[y+.14]*2,color=INK,lw=2,zorder=4); ax.plot(r[k]['mean_change_in_24'],y+.14,'o',ms=6,color=INK,zorder=5)
    c=r[k]['case4_prompt']; ax.plot(c,y+.14,'D',ms=8,color=O,mec='white',mew=1.2,zorder=6)
    ax.text(-8.3,y,n,ha='right',va='center',color=INK)
ax.axvline(0,color='#999999',lw=1,zorder=1); ax.set_yticks([]); ax.set_ylim(2.45,-.95); ax.set_xlim(-8,9.5); clean(ax); ax.grid(axis='x',color=GRID,lw=.7); ax.set_axisbelow(True)
ax.set_xlabel('Change after instruction tuning (changed predictions of 24)',color=SUB)
from matplotlib.lines import Line2D as L
ax.legend(handles=[L([],[],marker='D',ls='',ms=7,color=O,label='The original prompt'),L([],[],marker='o',ls='',ms=5,color=B,alpha=.55,label='One item (3 phrasings)'),L([],[],marker='o',color=INK,ms=5,lw=2,label='Mean of 20 items, 95% interval')],loc='lower center',bbox_to_anchor=(.45,1.0),ncol=3,frameon=False,fontsize=8.5,labelcolor=INK)
fig.savefig('fig1.pdf',bbox_inches='tight',facecolor='white'); fig.savefig('fig1.png',bbox_inches='tight',facecolor='white')
m=json.load(open('modes_report.json')); N=['1','2','5','10']
T=[('lesion zero','Lesion: switch off'),('lesion mean_rest','Lesion: average'),('fMRI attention','Activity: attention share'),('fMRI MLP','Activity: MLP share'),('FLAIR distance','Lens: distance to answer'),('FLAIR entropy','Lens: uncertainty')]
fig,axs=plt.subplots(2,3,figsize=(7.4,4.5),dpi=200,sharex=True,sharey=True)
for ax,(k,t) in zip(axs.flat,[T[i] for i in(0,2,4,1,3,5)]):
    c=m['confirm']['modes'][k]['curve'];s=m['stage2']['modes'][k]['curve'];x=range(4)
    ax.fill_between(x,[c[n][0] for n in N],[c[n][2] for n in N],color=B,alpha=.16,lw=0)
    ax.plot(x,[c[n][1] for n in N],color=B,lw=2,marker='o',ms=5,mec='white',mew=.8); ax.plot(x,[s[n][1] for n in N],'D',ms=5.5,mfc='white',mec=O,mew=1.5,zorder=5)
    ax.axhline(.8,color='#999999',lw=.9,ls=(0,(4,3)),zorder=1); ax.set_title(t,fontsize=9,color=INK,loc='left',weight='bold'); ax.set_xticks(list(x),N); ax.set_ylim(0,1.03); clean(ax); ax.grid(axis='y',color=GRID,lw=.7); ax.set_axisbelow(True)
for ax in axs[1]: ax.set_xlabel('Prompts averaged',color=SUB)
for ax in axs[:,0]: ax.set_ylabel('Agreement (Spearman)',color=SUB)
from matplotlib.patches import Patch
fig.legend(handles=[L([],[],marker='o',color=B,lw=2,ms=5,label='12 models, 40 prompts: mean'),Patch(color=B,alpha=.16,label='lowest to highest model'),L([],[],marker='D',ls='',mfc='white',mec=O,mew=1.5,ms=5.5,label='6 models, the earlier 60 prompts: mean')],loc='upper center',bbox_to_anchor=(.52,1.05),ncol=3,frameon=False,fontsize=8.3,labelcolor=INK)
fig.tight_layout(); fig.savefig('fig2.pdf',bbox_inches='tight',facecolor='white'); fig.savefig('fig2.png',bbox_inches='tight',facecolor='white')
