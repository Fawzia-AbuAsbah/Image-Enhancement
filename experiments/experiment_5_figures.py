"""Scientific figures from saved numerical rows and already verified visual sheets."""
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from experiments.formal.checkpoint import write_csv

LABELS={'mse':'MSE (lower better)','psnr_db':'PSNR (dB)','ssim':'SSIM','edge_f1_t0':'Exact Edge F1','edge_f1_t1':'Tolerant Edge F1'}
COLORS=('#78869a','#00786f')


def save(fig,folder,name,caption,captions):
    fig.savefig(folder/(name+'.png'),dpi=300,bbox_inches='tight')
    fig.savefig(folder/(name+'.pdf'),bbox_inches='tight')
    plt.close(fig);captions.append(dict(figure=name,caption=caption))


def render(data,run,out):
    plt.rcParams.update({'font.size':9,'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
    folder=out/'figures';folder.mkdir();captions=[]
    for stratum in ('single','mixed'):
        fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained')
        for ax,(metric,label) in zip(axes.flat,LABELS.items()):
            group=[r for r in data['family_quality'] if r['stratum']==stratum and r['metric']==metric]
            y=np.arange(len(group))
            for j,role in enumerate(('baseline','restored')):
                ax.barh(y+(j-.5)*.35,[r[role+'_mean'] for r in group],height=.32,color=COLORS[j],
                    xerr=[r[role+'_sd'] for r in group],label=('Untreated','Frozen MG')[j],capsize=2)
            ax.set_yticks(y,[r['degradation_type'].replace('+',' + ').replace('_',' ') for r in group]);ax.set_xlabel(label);ax.grid(axis='x',alpha=.2)
        axes.flat[-1].axis('off');axes.flat[-1].legend(*axes.flat[0].get_legend_handles_labels(),loc='center')
        fig.suptitle(stratum.title()+' degradations: untreated versus frozen MG')
        save(fig,folder,stratum+'_before_after','Equal-document means, n=8; error bars are population SD of document means, not confidence intervals. Severity cells averaged within document. No stratum pooling.',captions)
        fig,axes=plt.subplots(1,3,figsize=(13,5),layout='constrained')
        for ax,metric in zip(axes,('ssim','psnr_db','edge_f1_t0')):
            group=[r for r in data['cell_quality'] if r['stratum']==stratum and r['metric']==metric]
            families=sorted({r['degradation_type'] for r in group});levels=['mild','moderate','severe'] if stratum=='single' else ['moderate','severe']
            matrix=np.array([[next(r['delta_mean'] for r in group if r['degradation_type']==f and r['severity']==s) for s in levels] for f in families])
            bound=max(abs(matrix.min()),abs(matrix.max()),1e-9)
            im=ax.imshow(matrix,cmap='RdBu',vmin=-bound,vmax=bound,aspect='auto')
            for (i,j),value in np.ndenumerate(matrix):ax.text(j,i,f'{value:+.3f}',ha='center',va='center',fontsize=8)
            ax.set_xticks(range(len(levels)),levels);ax.set_yticks(range(len(families)),[f.replace('+',' + ').replace('_',' ') for f in families]);ax.set_title('MG − baseline: '+LABELS[metric]);fig.colorbar(im,ax=ax,shrink=.65)
        save(fig,folder,stratum+'_severity_changes','Signed changes at exact method/severity cells, equally weighted across eight documents; positive helps these three metrics. Mixed levels are joint profiles.',captions)
    fig,axes=plt.subplots(2,3,figsize=(12,8),layout='constrained')
    for ax,(metric,label) in zip(axes.flat,LABELS.items()):
        groups=[[r['delta_'+metric] for r in data['paired_cases'] if r['stratum']==s] for s in ('single','mixed')]
        ax.boxplot(groups,tick_labels=['Single (120)','Mixed (64)'],showfliers=True)
        for i,s in enumerate(('single','mixed'),1):
            docs=[r['delta_mean'] for r in data['document_quality'] if r['stratum']==s and r['metric']==metric]
            ax.scatter(np.full(len(docs),i),docs,marker='D',s=14,color='#00786f',zorder=3)
        ax.axhline(0,color='black',lw=.8);ax.set_ylabel('MG − baseline '+label);ax.grid(axis='y',alpha=.2)
    axes.flat[-1].axis('off')
    save(fig,folder,'paired_change_distributions','Boxes show correlated input-case distributions; diamonds show eight source-document mean changes. Cases are not independent documents. Negative MSE change helps.',captions)
    fig,axes=plt.subplots(2,3,figsize=(12,7),layout='constrained')
    for ax,(metric,label) in zip(axes.flat,LABELS.items()):
        r=next(r for r in data['development_heldout'] if r['scope']=='pooled' and r['metric']==metric)
        ax.bar(['Development n=16','Held-out n=8'],[r['development_restored'],r['heldout_restored']],color=COLORS)
        ax.set_ylabel(label);ax.grid(axis='y',alpha=.2)
    axes.flat[-1].axis('off')
    save(fig,folder,'development_heldout_mixed','Frozen MG on the same eight mixed profiles; equal document weights within distinct cohorts. No paired-document test, significance claim or reselection.',captions)
    fig,ax=plt.subplots(figsize=(10,6),layout='constrained')
    group=[r for r in data['development_heldout'] if r['scope']=='cells' and r['metric']=='ssim'];x=np.arange(len(group))
    ax.plot(x,[r['development_restored'] for r in group],'o-',label='Development n=16',color=COLORS[0]);ax.plot(x,[r['heldout_restored'] for r in group],'s-',label='Held-out n=8',color=COLORS[1])
    ax.set_xticks(x,[r['degradation_type'].replace('_',' ')+'\n'+r['severity'] for r in group],rotation=50,ha='right');ax.set_ylabel('Restored SSIM');ax.legend();ax.grid(alpha=.2)
    save(fig,folder,'development_heldout_cells','Cell-specific descriptive cohort comparison; acquisition order and presets match, source content and source-derived noise fields differ.',captions)
    fig,axes=plt.subplots(2,3,figsize=(13,8),layout='constrained')
    for ax,(metric,label) in zip(axes.flat,LABELS.items()):
        group=[r for r in data['clean_controls']];x=np.arange(len(group))
        if metric=='psnr_db':
            ax.plot(x,[r['restored_'+metric] for r in group],'s-',color=COLORS[1]);ax.text(.03,.97,'Untreated PSNR = +∞ for all controls',transform=ax.transAxes,va='top',fontsize=8)
        else:
            for j,role in enumerate(('baseline','restored')):ax.plot(x,[r[role+'_'+metric] for r in group],'o-',color=COLORS[j],label=('Untreated','MG')[j])
        ax.set_xticks(x,[r['source_image_id'].replace('test_clean_','') for r in group]);ax.set_ylabel(label);ax.set_xlabel('Clean source');ax.grid(alpha=.2)
    axes.flat[-1].axis('off');axes.flat[-1].legend(*axes.flat[0].get_legend_handles_labels(),loc='center')
    save(fig,folder,'clean_control_damage','Eight originally clean controls; baseline PSNR infinity is stated explicitly, never replaced with a finite height. Native numerical records only.',captions)
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    values=[r['runtime_ms'] for r in data['runtime_samples']]
    axes[0,0].hist(values,bins=40,color=COLORS[1]);axes[0,0].set_xlabel('Algorithm-only runtime (ms)');axes[0,0].set_ylabel('All 970 measured calls')
    strata=('single','mixed','clean','real');cases=data['runtime_cases']
    axes[0,1].boxplot([[r['median'] for r in cases if r['stratum']==s] for s in strata],tick_labels=strata,showfliers=True);axes[0,1].set_ylabel('Case median of five calls (ms)')
    for s in strata:
        group=[r for r in cases if r['stratum']==s];axes[1,0].scatter([r['pixels']/1e6 for r in group],[r['median'] for r in group],label=s,alpha=.55,s=15)
    axes[1,0].set_xlabel('Native megapixels');axes[1,0].set_ylabel('Case median (ms)');axes[1,0].legend()
    docs=[r for r in data['runtime_summary'] if r['scope']=='document']
    axes[1,1].barh([r['stratum']+'/'+r['source_image_id'].replace('test_','') for r in docs],[r['protocol_latency_ms'] for r in docs],color=COLORS[1]);axes[1,1].set_xlabel('Median case latency per source/stratum (ms)');axes[1,1].tick_params(axis='y',labelsize=6)
    save(fig,folder,'runtime_analysis','Every original sample retained; one warmup and five measured complete sequences. Case/document summaries are descriptive; image-size and scheduling effects are not isolated causes.',captions)
    # Existing scientific sheets supply the only before/after pixels; no source reads.
    index=data['visual_index'];selected={}
    def choose(group,reason,largest=False,field='delta_ssim'):
        if group:
            r=min(group,key=lambda r:((-r[field] if largest else r[field]),r['case_id']));selected.setdefault(r['case_id'],[]).append(reason)
    choose([r for r in index if r['stratum']=='single' and r['degradation_type']=='salt_and_pepper'],'single_impulse_success',True)
    choose([r for r in index if r['stratum']=='single' and r['degradation_type']=='gaussian_blur'],'blur_limitation')
    choose([r for r in index if r['stratum']=='single' and r['degradation_type']=='gaussian_noise'],'single_gaussian_tradeoff')
    choose([r for r in index if r['stratum']=='mixed' and r['noise_type']=='salt_and_pepper'] if index and 'noise_type' in index[0] else
           [r for r in index if r['stratum']=='mixed' and r['degradation_type'].startswith('salt_and_pepper')],'mixed_impulse_success',True)
    choose([r for r in index if r['stratum']=='mixed' and r['degradation_type']=='gaussian_noise+low_contrast' and r['severity']=='severe'],'severe_gaussian_contrast')
    choose([r for r in index if r['stratum']=='clean'],'clean_control_damage')
    choose([r for r in index if r['stratum']=='clean'],'clean_exact_edge_failure',field='delta_edge_f1_t0')
    for r in index:
        if r['source_image_id']=='test_clean_003' and r['degradation_type']=='gaussian_blur' and r['severity']=='severe':
            selected.setdefault(r['case_id'],[]).append('existing_severe_blur_text_example')
    for r in index:
        if r['stratum']=='real':selected[r['case_id']]=['unpaired_real_document']
    visual=[]
    for cid,reasons in sorted(selected.items()):
        r=next(r for r in index if r['case_id']==cid);name='visual_'+r['visual_id']
        shutil.copyfile(run/r['page'],folder/(name+'.png'))
        image=plt.imread(run/r['page']);fig,ax=plt.subplots(figsize=(14,5),layout='constrained');ax.imshow(image);ax.axis('off')
        fig.savefig(folder/(name+'.pdf'),bbox_inches='tight');plt.close(fig)
        captions.append(dict(figure=name,caption='Existing verified export sheet; '+', '.join(reasons)+'. Input/reference/Median/Gamma panels originate in the original run, not new processing.'))
        visual.append(dict(r,selection_reason=reasons,figure=name))
    write_csv(out/'visual_figure_index.csv',visual);write_csv(out/'figure_captions.csv',captions)
