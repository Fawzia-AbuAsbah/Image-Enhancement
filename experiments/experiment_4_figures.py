"""Essential saved-score figures and saved-pixel visual evidence; no restoration."""
import math
import json
from pathlib import Path
import numpy as np
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from experiments.formal.inputs import read_csv,file_hash
from experiments.formal.checkpoint import write_csv
from experiments.formal.numerics import pixels
from experiments.formal_exp1_figures import save_figure
from experiments.controlled4.design import CONFIGS,ORDERS,CELLS

ORDER=('baseline',)+CONFIGS
LABELS={'baseline':'B',**{k:k for k in CONFIGS}}

def render(rows,tables,run,out):
    folder=out/'figures'; folder.mkdir(); captions=[]
    summary=tables['configuration_summary']
    for noise in ('gaussian_noise','salt_and_pepper'):
        for intensity in ('low_contrast','uneven_illumination'):
            fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained')
            for ax,(metric,label) in zip(axes.flat,[('mse','MSE'),('psnr_db','PSNR (dB)'),('ssim','SSIM'),
                ('edge_f1_t0','Exact Edge F1'),('edge_f1_t1','Tolerant Edge F1'),('runtime_median_ms','Fresh latency (ms)')]):
                for level,color in [('moderate','#00786f'),('severe','#bb5b28')]:
                    field=metric+('_median' if metric.startswith('runtime') else '_mean')
                    data={r['config_id']:r for r in summary if r['degradation_type']==noise+'+'+intensity and r['severity']==level}
                    values=[data[k][field] for k in ORDER]
                    ax.plot(range(len(ORDER)),values,'o-',label=level,color=color,markersize=3)
                ax.set_xticks(range(len(ORDER)),[LABELS[k] for k in ORDER],rotation=50); ax.set_ylabel(label); ax.grid(alpha=.2)
                if metric.startswith('runtime'): ax.set_yscale('log')
            axes[0,0].legend(); fig.suptitle(noise.replace('_',' ')+' + '+intensity.replace('_',' '))
            save_figure(fig,folder,'quality_'+noise+'_'+intensity,'Equal-document means, n=16, by joint severity. B is the unprocessed baseline. Latency is the protocol median, in log ms; baselines are untimed. M=median3, G=gamma .5, S=stretch. No confidence intervals or significance claims.',captions)
    pairs=tables['paired_summary']; comparisons=[('MGS','MSG'),('MGS','SMG'),('MSG','SMG')]
    heatmaps(pairs,comparisons,folder,captions,'paired_orders')
    heatmaps(pairs,[(k,a) for k in ORDERS for a in sorted({k[:i]+k[i+1:] for i in range(3)})],folder,captions,'paired_ablations')
    gates=tables['eligibility_cells']; fig,ax=plt.subplots(figsize=(13,7),layout='constrained')
    fail=np.zeros((len(CONFIGS),8)); annotations={}
    for i,k in enumerate(CONFIGS):
        for j,c in enumerate(CELLS):
            r=next(r for r in gates if r['config_id']==k and (r['noise_type'],r['intensity_type'],r['severity'])==c)
            letters=''.join(label for label,key in [('S','cell_ssim_pass'),('E','cell_exact_pass'),('P','cell_psnr_pass')] if not r[key])
            fail[i,j]=len(letters); annotations[i,j]=letters or 'pass'
    ax.imshow(fail,cmap='RdYlGn_r',vmin=0,vmax=3,aspect='auto')
    for (i,j),value in annotations.items(): ax.text(j,i,value,ha='center',va='center',fontsize=8)
    ax.set_yticks(range(len(CONFIGS)),CONFIGS); ax.set_xticks(range(8),[cell_label(c) for c in CELLS],rotation=45,ha='right')
    ax.set_title('Per-cell harm gates vs baseline (pooled improvement is a separate gate)')
    save_figure(fig,folder,'harm_gates','Letters show failed cell SSIM/exact-edge/PSNR gates; pass does not imply pooled gain or added-stage justification. Full literal inequalities are in eligibility_cells.csv.',captions)
    fig,axes=plt.subplots(1,2,figsize=(13,5),layout='constrained')
    for ax,(metric,label) in zip(axes,[('ssim','Mean SSIM'),('psnr_db','Mean PSNR (dB)')]):
        pooled={r['config_id']:r for r in tables['pooled_summary']}
        for k in CONFIGS:
            ax.scatter(pooled[k]['runtime_median_ms_median'],pooled[k][metric+'_mean'],color='#00786f' if k=='MG' else '#647789',marker='s' if k in ORDERS else 'o')
            ax.annotate(k,(pooled[k]['runtime_median_ms_median'],pooled[k][metric+'_mean']),xytext=(3,3),textcoords='offset points',fontsize=8)
        ax.axhline(pooled['baseline'][metric+'_mean'],color='#bb5b28',linestyle='--',label='Untimed baseline quality')
        ax.set_xscale('log'); ax.set_xlabel('Fresh protocol latency (ms, log scale)'); ax.set_ylabel(label); ax.grid(alpha=.2)
    axes[0].legend(fontsize=8)
    save_figure(fig,folder,'quality_runtime','Development descriptive tradeoffs; plot position does not override approved gates, ablation tests or visual veto. Baseline has no timed zero-cost point.',captions)
    fig,ax=plt.subplots(figsize=(12,5),layout='constrained')
    ax.boxplot([[r['runtime_median_ms'] for r in rows if r['config_id']==k] for k in CONFIGS],tick_labels=CONFIGS,showfliers=True)
    ax.set_yscale('log'); ax.set_ylabel('Case median of five fresh samples (ms)'); ax.grid(alpha=.2)
    save_figure(fig,folder,'runtime_distribution','128 paired inputs/configuration, not 128 independent source documents. All 7,040 original samples remain in runtime summaries; no timing outlier is excluded.',captions)
    visual_evidence(rows,run,out,folder,captions)
    write_csv(out/'figure_captions.csv',captions)

def cell_label(c):
    return ('GN' if c[0]=='gaussian_noise' else 'SP')+'/'+('LC' if c[1]=='low_contrast' else 'UI')+'/'+('mod' if c[2]=='moderate' else 'sev')

def heatmaps(table,comparisons,folder,captions,name):
    fig,axes=plt.subplots(1,3,figsize=(17,max(4,len(comparisons)*.48+2)),layout='constrained')
    for ax,(metric,label) in zip(axes,[('ssim','SSIM'),('psnr_db','PSNR dB'),('edge_f1_t0','Exact F1')]):
        values=np.array([[next(r[metric+'_mean'] for r in table if r['config_id']==a+'-vs-'+b and r['degradation_type']==c[0]+'+'+c[1] and r['severity']==c[2]) for c in CELLS] for a,b in comparisons],dtype=float)
        vmax=max(abs(values.min()),abs(values.max()),1e-12); ax.imshow(values,cmap='RdBu',vmin=-vmax,vmax=vmax,aspect='auto')
        for i in range(values.shape[0]):
            for j in range(values.shape[1]): ax.text(j,i,f'{values[i,j]:+.3f}',ha='center',va='center',fontsize=7,color='white' if abs(values[i,j])>.55*vmax else 'black')
        ax.set_xticks(range(8),[cell_label(c) for c in CELLS],rotation=65,ha='right'); ax.set_yticks(range(len(comparisons)),[a+' − '+b for a,b in comparisons]); ax.set_title(label)
    save_figure(fig,folder,name,'Paired document-mean differences, left order minus right order. Positive is better for these metrics; n=16 per cell. All primary orders use the same algorithms and parameters.',captions)

def visual_evidence(rows,run,out,folder,captions):
    from experiments.controlled4.inputs import MixedCatalog
    from experiments.controlled4.design import plan
    from experiments.formal.inputs import ROOT
    catalog=MixedCatalog(ROOT/'outputs/formal_experiments/experiment_4/inputs/phase5f_inputs')
    cases={c.case_id:c for c in plan(catalog,'full')}; by_id={r['case_id']:r for r in rows}
    artifacts=read_csv(run/'artifact_manifest.csv')
    candidate=[a for a in artifacts if a['role']=='native_stage' and by_id[a['case_id']]['config_id']=='MG' and int(a['stage'])==2]
    candidate.sort(key=lambda a:a['case_id']); index=[]
    for offset in range(0,len(candidate),5):
        group=candidate[offset:offset+5]
        for kind in ('detail','boundary'):
            fig,axes=plt.subplots(len(group),4,figsize=(12,3*len(group)),layout='constrained',squeeze=False)
            for i,a in enumerate(group):
                cid=a['case_id']; r=by_id[cid]; c=cases[cid]
                path=run/a['path']
                if file_hash(path)!=a['byte_sha256']: raise ValueError('Saved candidate image hash changed')
                image=cv2.imdecode(np.frombuffer(path.read_bytes(),np.uint8),-1)
                if pixels(image)!=r['output_pixel_sha256']: raise ValueError('Saved candidate pixel mismatch')
                reference=catalog.load(c,True); source=catalog.load(c)
                x,y=(0,0) if kind=='boundary' else (c.width//3,c.height//3)
                arrays=[reference,source,image,cv2.absdiff(image,reference)]
                tag=f'MG_{offset+i+1:02}'
                for j,(ax,arr) in enumerate(zip(axes[i],arrays)):
                    ax.imshow(arr[y:y+256,x:x+256],cmap='gray',vmin=0,vmax=255); ax.set_xticks([]); ax.set_yticks([])
                    if i==0: ax.set_title(['Reference','Mixed input','Saved MG','Absolute error'][j])
                axes[i,0].set_ylabel(tag+' '+c.source_id[-3:]+'\n'+cell_label((r['noise_type'],r['intensity_type'],r['severity'])),fontsize=8)
                if kind=='detail': index.append(dict(visual_id=tag,case_id=cid,role='saved_MG_candidate',
                    source_artifact=a['path'],x=x,y=y,width=256,height=256,detail_sheet=f'MG_sheet_{offset//5+1}_{kind}.png',
                    boundary_sheet=f'MG_sheet_{offset//5+1}_boundary.png'))
                del reference,source,image,arrays
            save_figure(fig,folder,f'MG_sheet_{offset//5+1}_{kind}',
                'All retained MG final outputs, sorted by case ID. Matched native 256×256 crops; all panels use 0–255. Interior x=W//3,y=H//3 or top-left boundary. Saved outputs only; no restoration/scoring. Qualitative review does not establish OCR accuracy.',captions)
    # Reuse the original failure and anchor panels rather than regenerate stages.
    import shutil
    selected={r['case_id']:r for r in read_csv(run/'visual_selection.csv')}
    for cid,row in sorted(selected.items()):
        if by_id[cid]['config_id'] not in ORDERS: continue
        reasons=json.loads(row['reasons'])
        if not any(reason.startswith(('anchor','worst_psnr','worst_exact','tolerance_warning')) for reason in reasons): continue
        for role in ('detail','boundary'):
            a=next(a for a in artifacts if a['case_id']==cid and a['role']==role)
            target=folder/('saved_'+Path(a['path']).name)
            shutil.copyfile(run/a['path'],target)
            index.append(dict(visual_id=target.stem,case_id=cid,role='saved_triple_'+role,source_artifact=a['path'],reasons=reasons))
    write_csv(out/'visual_index.csv',index)
