"""Spatial/frequency scientific figures from immutable saved native outputs.

Only diagnostic FFTs/masks are computed. No restoration, quality metric or
benchmark is rerun. Native before/after images come from the run's archive.
"""
from pathlib import Path
import json
import math
import numpy as np
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from experiments.formal.inputs import Catalog,read_csv,file_hash
from experiments.formal.design import Case
from experiments.formal.checkpoint import write_csv
from experiments.formal.numerics import pixels
from experiments.formal_exp1_figures import save_figure,reduced
from experiments.analyze_formal_experiment_3 import ORDER,LABELS,METHODS,check

NOISES=('gaussian_noise','salt_and_pepper')
TITLES={'gaussian_noise':'Gaussian noise','salt_and_pepper':'Salt-and-pepper noise'}
LEVELS=('mild','moderate','severe')
COLORS=('#2166ac','#f0a202','#b2182b')
SHORT={'baseline':'Input',**{f'{m}_{k}':f'{prefix}{k}' for m,prefix in [('mean','M'),('median','Md'),('gaussian','G')] for k in (3,5,7)},
       **{f'{m}_{c}':f'{prefix}{c}' for m,prefix in [('ideal_lowpass','IL'),('gaussian_lowpass','GL')] for c in (40,80,160)}}

def comparison(tables,folder,captions,metrics,name,gains=False):
    lookup={(r['degradation_type'],r['severity'],r['config_id']):r for r in tables['configuration_summary']}
    configs=ORDER[1:] if gains else ORDER
    fig,axes=plt.subplots(2,2,figsize=(16,9),layout='constrained')
    for i,noise in enumerate(NOISES):
        for j,(metric,title) in enumerate(metrics):
            ax=axes[i,j]
            for level,color in zip(LEVELS,COLORS):
                values=[lookup[noise,level,c][metric+'_mean'] for c in configs]
                ax.plot(range(len(configs)),values,'o-',color=color,label=level,markersize=3)
            ax.set_xticks(range(len(configs)),[SHORT[c] for c in configs],rotation=60,ha='right')
            ax.set_title(TITLES[noise]+' — '+title); ax.set_ylabel(title); ax.grid(alpha=.2); ax.legend(fontsize=8)
            if gains: ax.axhline(0,color='black',linewidth=.8)
            elif 'ssim' in metric or 'edge' in metric: ax.set_ylim(0,1.03)
    save_figure(fig,folder,name,
        'Equal-document means, n=16 per severity/configuration. M=mean, Md=median, G=spatial Gaussian, IL=ideal low-pass, GL=Gaussian low-pass. LP labels show relative c, not absolute D0. All baselines retained; gains are processed minus paired baseline.',captions)

def parameter_plot(tables,folder,captions):
    lookup={(r['degradation_type'],r['severity'],r['config_id']):r for r in tables['configuration_summary']}
    fig,axes=plt.subplots(2,5,figsize=(16,7),layout='constrained')
    for i,noise in enumerate(NOISES):
        for j,method in enumerate(METHODS):
            x=(40,80,160) if method.endswith('lowpass') else (3,5,7)
            ax=axes[i,j]
            for level,color in zip(LEVELS,COLORS):
                ax.plot(x,[lookup[noise,level,f'{method}_{p}']['ssim_mean'] for p in x],'o-',label=level,color=color)
            ax.set_ylim(0,1.03); ax.set_xticks(x); ax.grid(alpha=.2)
            ax.set_title(method.replace('_',' '),fontsize=9)
            ax.set_xlabel('Relative cutoff c' if len(str(x[0]))>1 else 'Kernel side, pixels')
            if j==0: ax.set_ylabel(TITLES[noise]+'\nMean document SSIM')
            if i==0 and j==0: ax.legend(fontsize=7)
    save_figure(fig,folder,'kernel_cutoff_effects',
        'Within-family parameter effects at fixed severity; n=16. D0=(c/700)*min(H,W) varies with native page shape. Equal c across LP types does not imply equal attenuation; kernels and FFT bins are different quantities.',captions)

def runtime_figures(rows,run,folder,captions):
    configs=ORDER[1:]; lookup={r['case_id']:r for r in rows}
    samples=read_csv(run/'runtime_samples.csv')
    fig,axes=plt.subplots(1,2,figsize=(16,5),layout='constrained')
    for ax,data,title in zip(axes,
        [[[r['runtime_median_ms'] for r in rows if r['config_id']==c] for c in configs],
         [[float(s['runtime_ms']) for s in samples if lookup[s['case_id']]['config_id']==c] for c in configs]],
        ['All per-case five-sample medians','All 7,200 fresh timing samples']):
        ax.boxplot(data,tick_labels=[SHORT[c] for c in configs],showfliers=True)
        ax.set_yscale('log'); ax.set_ylabel('Algorithm-only milliseconds (log scale)'); ax.set_title(title)
        ax.tick_params(axis='x',labelrotation=60); ax.grid(axis='y',alpha=.2)
    save_figure(fig,folder,'fresh_runtime_distributions',
        'Only fresh matched Exp3 timing; each configuration has 96 cases and 480 measured samples. No CE2 historical latency is included. Fliers remain in all records and summaries.',captions)
    fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
    for ax,domain in zip(axes,['spatial','frequency']):
        for method in (METHODS[:3] if domain=='spatial' else METHODS[3:]):
            data=[r for r in rows if r['processing_method']==method]
            ax.scatter([r['width']*r['height']/1e6 for r in data],[r['runtime_median_ms'] for r in data],s=9,alpha=.35,label=method)
        ax.set_yscale('log'); ax.set_xlabel('Native megapixels'); ax.set_ylabel('Per-case median runtime, ms (log scale)')
        ax.set_title(domain.title()); ax.legend(fontsize=8); ax.grid(alpha=.2)
    save_figure(fig,folder,'runtime_dimensions',
        'Each point is a case, not an independent source document. Runtime depends on shape, parameters and implementation; N alone does not determine FFT factorization or spatial dispatch.',captions)

def tradeoff(tables,folder,captions):
    data=tables['degradation_config_summary']; fronts=tables['quality_runtime_pareto']
    colors=dict(zip(METHODS,['#1b9e77','#d95f02','#7570b3','#e7298a','#66a61e']))
    fig,axes=plt.subplots(2,2,figsize=(14,10),layout='constrained')
    for i,noise in enumerate(NOISES):
        for j,(metric,title) in enumerate([('ssim','SSIM'),('psnr_db','PSNR (dB)')]):
            ax=axes[i,j]
            frontier=[]
            for idx,r in enumerate([r for r in data if r['degradation_type']==noise and r['config_id']!='baseline']):
                cid=r['config_id']; method=cid.rsplit('_',1)[0]
                p=next(p for p in fronts if p['degradation_type']==noise and p['severity']=='all' and p['config_id']==cid and p['objective']==metric)
                x=r['runtime_median_ms_median']; y=r[metric+'_mean']
                ax.scatter(x,y,c=colors[method],marker='s' if 'lowpass' in method else 'o',s=55,
                    edgecolors='black' if p['nondominated'] else 'none',linewidths=1.2)
                ax.annotate(SHORT[cid],(x,y),xytext=(3,5 if idx%2 else -10),textcoords='offset points',fontsize=7)
                if p['nondominated']: frontier.append((x,y))
            if frontier:
                frontier.sort(); ax.plot(*zip(*frontier),'k--',linewidth=.8,alpha=.6)
            base=next(r for r in data if r['degradation_type']==noise and r['config_id']=='baseline')
            ax.axhline(base[metric+'_mean'],color='gray',linestyle=':',label='Untimed input quality')
            ax.set_xscale('log'); ax.set_xlabel('Median document runtime, ms (log scale)'); ax.set_ylabel('Mean document '+title)
            ax.set_title(TITLES[noise]); ax.grid(alpha=.2); ax.legend(fontsize=7)
    save_figure(fig,folder,'quality_runtime_tradeoffs',
        'Pooled equal-document quality means versus document-median fresh latency. Outlined points/dashed connections are descriptively nondominated on the plotted metric, not statistically proven optimal. Baselines are quality-only horizontal references, not zero-latency Pareto candidates.',captions)

def saved_image(run,artifact,row):
    path=run/artifact['path']; check(file_hash(path)==artifact['byte_sha256'],'Saved image changed')
    image=cv2.imdecode(np.frombuffer(path.read_bytes(),np.uint8),-1)
    check(pixels(image)==row['output_pixel_sha256'],'Saved image pixel mismatch')
    return image

def visual_selection(rows,tables,native):
    """Existing prespecified objectives plus fixed 002/moderate method coverage."""
    reasons={}
    for r in tables['objective_cases']:
        if any(s.startswith(('success_','failure_','psnr_loss','tolerance_warning','kernel_loss')) for s in r['reasons']):
            reasons[r['case_id']]=r['reasons']
    for r in rows:
        if r['source_image_id']=='dev_clean_002' and r['severity']=='moderate' and r['config_id'] in (
            'median_3','median_7','gaussian_5','ideal_lowpass_40','ideal_lowpass_160','gaussian_lowpass_40','gaussian_lowpass_160'):
            reasons.setdefault(r['case_id'],[]).append('fixed_002_moderate_method_parameter_comparison')
    check(set(reasons)<=set(native),'A visual selection lacks a saved representative; no restoration replay permitted')
    return reasons

def visual_figures(rows,tables,run,folder,captions):
    native={a['case_id']:a for a in read_csv(run/'artifact_manifest.csv') if a['role']=='native_restoration'}
    by_id={r['case_id']:r for r in rows}; selected=visual_selection(rows,tables,native)
    catalog=Catalog(); index=[]; work=dict(saved_outputs_loaded=0,diagnostic_forward_ffts=0,masks_built=0,restoration_calls=0,quality_evaluations=0)
    for number,cid in enumerate(sorted(selected),1):
        row=by_id[cid]; case=Case(**{k:v for k,v in row['case'].items() if k!='case_id'})
        output=saved_image(run,native[cid],row); work['saved_outputs_loaded']+=1
        reference=catalog.load(case,reference=True); image=catalog.load(case)
        x,y=case.width//3,case.height//3; width,height=min(256,case.width-x),min(256,case.height-y)
        tag=f'case_{number:02}'; short=f'{case.source_id} | {case.degradation} {case.severity} | {LABELS[case.config_id]}'
        residual=np.abs(output.astype(np.int16)-reference.astype(np.int16)).astype(np.uint8)
        for cropped,suffix in [(False,'page'),(True,'detail')]:
            fig,axes=plt.subplots(1,4,figsize=(13,5),layout='constrained')
            for ax,array,title in zip(axes,[reference,image,output,residual],['Reference','Noisy input','Saved restoration','Absolute error']):
                show=array[y:y+height,x:x+width] if cropped else reduced(array)
                ax.imshow(show,cmap='gray',vmin=0,vmax=255); ax.set_title(title); ax.axis('off')
            fig.suptitle(short,fontsize=10)
            save_figure(fig,folder,tag+'_'+suffix,
                short+'. Reasons: '+', '.join(selected[cid])+'. Fixed 0–255 scale. '+
                (f'Native crop x={x}, y={y}, w={width}, h={height}.' if cropped else 'Display downsampling only; scores remain native-resolution.'),captions)
        index.append(dict(visual_id=tag,case_id=cid,reasons=selected[cid],source_artifact=native[cid]['path'],
            crop_x=x,crop_y=y,crop_width=width,crop_height=height))
        del output,reference,image,residual
    write_csv(folder.parent/'visual_case_index.csv',index)
    # One noisy native page per family; all six saved low-pass outputs available
    # from frozen method coverage. Spectra are of saved quantized images only.
    from src import frequency_filters as ff
    for noise in NOISES:
        candidates=[r for r in rows if r['source_image_id']=='dev_clean_002' and r['degradation_type']==noise and r['severity']=='moderate' and r['c'] is not None]
        candidates.sort(key=lambda r:(METHODS.index(r['processing_method']),r['c']))
        case=Case(**{k:v for k,v in candidates[0]['case'].items() if k!='case_id'}); image=catalog.load(case)
        spectrum=ff.forward_fft(image); log=ff.magnitude_spectrum(spectrum); del spectrum
        vmax=float(log.max()); shown=reduced(log); del log
        fig,axes=plt.subplots(3,6,figsize=(16,8),layout='constrained')
        for j,row in enumerate(candidates):
            cid=row['case_id']; output=saved_image(run,native[cid],row); work['saved_outputs_loaded']+=1
            mask=ff.create_filter_mask(output.shape,row['resolved_cutoff'],row['processing_method']); work['masks_built']+=1
            axes[0,j].imshow(reduced(mask),cmap='gray',vmin=0,vmax=1); del mask
            axes[0,j].set_title(SHORT[row['config_id']]+f'\nD0={row["resolved_cutoff"]:.2f}',fontsize=8)
            axes[1,j].imshow(shown,cmap='gray',vmin=0,vmax=vmax)
            spectrum=ff.forward_fft(output); log=ff.magnitude_spectrum(spectrum); del spectrum
            axes[2,j].imshow(reduced(log),cmap='gray',vmin=0,vmax=vmax); del log,output
            work['diagnostic_forward_ffts']+=1
            for i in range(3): axes[i,j].set_xticks([]); axes[i,j].set_yticks([])
        for i,label in enumerate(['Filter gain (0–1)','Input log1p magnitude','Saved-output log1p magnitude']): axes[i,0].set_ylabel(label)
        fig.suptitle('002 moderate '+TITLES[noise]+' — centered FFT-bin masks and spectra')
        save_figure(fig,folder,'spectra_masks_'+noise,
            'Display-only centered FFTs. Input/output log1p magnitude share the input maximum; mask range 0–1. Output spectra are from saved uint8 results after clipping/rounding, not raw pre-quantization filtered spectra. No restored image or metric was recomputed.',captions)
        work['diagnostic_forward_ffts']+=1
        del image,shown
    return work

def render(rows,tables,run,out):
    folder=out/'figures'; folder.mkdir(); captions=[]
    comparison(tables,folder,captions,[('psnr_db','PSNR (dB)'),('ssim','SSIM')],'psnr_ssim_comparison')
    comparison(tables,folder,captions,[('edge_f1_t0','Exact Edge F1'),('edge_f1_t1','Tolerant Edge F1')],'edge_comparison')
    comparison(tables,folder,captions,[('delta_psnr_db','PSNR gain (dB)'),('delta_ssim','SSIM gain')],'paired_gains',gains=True)
    parameter_plot(tables,folder,captions); runtime_figures(rows,run,folder,captions); tradeoff(tables,folder,captions)
    work=visual_figures(rows,tables,run,folder,captions)
    write_csv(out/'figure_captions.csv',captions)
    return work
