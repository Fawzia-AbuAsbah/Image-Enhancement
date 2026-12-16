"""Saved-image scientific figures; never restores an image or benchmarks a call."""
import json
from pathlib import Path

import cv2
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from experiments.formal.inputs import ROOT,Catalog,read_csv,file_hash
from experiments.formal.design import Case
from experiments.formal.numerics import pixels
from experiments.formal.checkpoint import write_csv,atomic_json
from src.histogram import calculate_histogram,calculate_pdf,calculate_cdf
from experiments.analyze_formal_experiment_1 import ORDER,LABELS,check

NOISES=('low_contrast','uneven_illumination')
TITLES={'low_contrast':'Low contrast','uneven_illumination':'Uneven illumination'}
LEVELS=('mild','moderate','severe')
COLORS=('#2166ac','#f0a202','#b2182b')

def save_figure(fig,folder,name,caption,captions):
    fig.savefig(folder/(name+'.png'),dpi=160,bbox_inches='tight')
    fig.savefig(folder/(name+'.pdf'),bbox_inches='tight')
    plt.close(fig)
    captions.append(dict(figure=name,caption=caption))

def comparison_panels(tables,folder,captions,metrics,name,gain=False):
    data={(r['degradation_type'],r['severity'],r['config_id']):r for r in tables['configuration_summary']}
    configs=ORDER[1:] if gain else ORDER
    fig,axes=plt.subplots(2,2,figsize=(13,9),layout='constrained')
    for i,noise in enumerate(NOISES):
        for j,(metric,title) in enumerate(metrics):
            ax=axes[i,j]
            for severity,color in zip(LEVELS,COLORS):
                cell=[data[noise,severity,c] for c in configs]
                y=[r[metric+'_mean'] for r in cell]
                err=[r[metric+'_sd'] for r in cell] if gain else None
                ax.errorbar(range(len(configs)),y,yerr=err,marker='o',markersize=4,capsize=2,label=severity,color=color)
            ax.set_xticks(range(len(configs)),[LABELS[c] for c in configs],rotation=40,ha='right')
            ax.set_title(TITLES[noise]+' — '+title); ax.set_ylabel(title)
            ax.grid(alpha=.2); ax.legend(fontsize=8)
            if gain: ax.axhline(0,color='black',linewidth=.8)
            elif 'ssim' in metric or 'edge' in metric: ax.set_ylim(0,1.035)
    caption='Equal source-document means, n=16 per cell. All severity/configuration cells retained.'
    if gain: caption+=' Error bars are ± one population SD across documents, not confidence intervals; gains are processed minus paired input.'
    save_figure(fig,folder,name,caption,captions)

def runtime_plot(rows,run,folder,captions):
    samples=read_csv(run/'runtime_samples.csv')
    by_id={r['case_id']:r for r in rows}
    configs=ORDER[1:]
    fig,axes=plt.subplots(1,2,figsize=(13,5),layout='constrained')
    case_medians=[[r['runtime_median_ms'] for r in rows if r['config_id']==c] for c in configs]
    raw=[[float(s['runtime_ms']) for s in samples if by_id[s['case_id']]['config_id']==c] for c in configs]
    for ax,data,title in zip(axes,[case_medians,raw],['Per-case five-sample medians','All original timing samples']):
        ax.boxplot(data,tick_labels=[LABELS[c] for c in configs],showfliers=True)
        ax.set_yscale('log'); ax.set_ylabel('Algorithm-only runtime (ms, log scale)')
        ax.tick_params(axis='x',labelrotation=45); ax.set_title(title); ax.grid(axis='y',alpha=.2)
    save_figure(fig,folder,'runtime_distributions',
        'Left: all 672 case medians. Right: all 3,360 original samples, including the long outlier. Boxes show quartiles; points are not exclusions. Shapes, severity and gamma values remain distinct in the numerical tables.',captions)

def document_plot(tables,folder,captions):
    data=tables['document_summary']
    fig,axes=plt.subplots(1,2,figsize=(13,5),layout='constrained')
    for ax,noise in zip(axes,NOISES):
        docs=sorted({r['source_image_id'] for r in data})
        for config in ('contrast_stretching','gamma_0.5','gamma_0.8','histogram_equalization'):
            y=[next(r['delta_ssim_mean'] for r in data if r['source_image_id']==d and r['degradation_type']==noise and r['config_id']==config) for d in docs]
            ax.plot(range(16),y,'o-',label=LABELS[config],markersize=3)
        ax.axhline(0,color='black',linewidth=.8); ax.set_xticks(range(16),[d[-3:] for d in docs],rotation=60)
        ax.set_title(TITLES[noise]); ax.set_xlabel('Independent development source ID suffix')
        ax.set_ylabel('Mean paired SSIM gain over three severities'); ax.grid(alpha=.2); ax.legend(fontsize=8)
    save_figure(fig,folder,'document_ssim_gains',
        'Each point is one document after averaging its three severity observations; n=16 sources, not n=48 independent documents. The complete table contains all seven configurations and baseline.',captions)

def reduced(image):
    scale=min(1,900/max(image.shape))
    return cv2.resize(image,(round(image.shape[1]*scale),round(image.shape[0]*scale)),interpolation=cv2.INTER_AREA)

def endpoints(image):
    h=calculate_histogram(image)
    return {'zero_fraction':float(h[0]/image.size),'white_fraction':float(h[255]/image.size),
            'minimum':int(np.min(image)),'maximum':int(np.max(image))}

def visual_figures(rows,tables,run,folder,captions):
    catalog=Catalog()
    native={a['case_id']:a for a in read_csv(run/'artifact_manifest.csv') if a['role']=='native_restoration'}
    by_id={r['case_id']:r for r in rows}
    selected=sorted({r['case_id'] for r in tables['objective_cases'] if r.get('case_id')})
    # Fixed input/reference coordinates; do not search candidate outputs for a flattering crop.
    diagnostics=[]; selection=[]
    for index,cid in enumerate(sorted(native),1):
        row=by_id[cid]; case=Case(**{k:v for k,v in row['case'].items() if k!='case_id'})
        a=native[cid]; path=run/a['path']
        check(file_hash(path)==a['byte_sha256'],'Selected image changed')
        output=cv2.imdecode(np.frombuffer(path.read_bytes(),np.uint8),-1)
        check(pixels(output)==row['output_pixel_sha256'],'Selected image pixel mismatch')
        reference=catalog.load(case,reference=True); image=catalog.load(case)
        line=dict(case_id=cid,source_image_id=case.source_id,degradation_type=case.degradation,
                  severity=case.severity,config_id=case.config_id)
        for prefix,array in [('reference',reference),('input',image),('output',output)]:
            line.update({prefix+'_'+k:v for k,v in endpoints(array).items()})
        diagnostics.append(line)
        if cid not in selected:
            del output,reference,image; continue
        tag=f'case_{selected.index(cid)+1:02}'
        reasons=[r['reason'] for r in tables['objective_cases'] if r.get('case_id')==cid]
        x,y=case.width//3,case.height//3
        width,height=min(256,case.width-x),min(256,case.height-y)
        short=f'{case.source_id} | {case.degradation} {case.severity} | {LABELS[case.config_id]}'
        residual=np.abs(output.astype(np.int16)-reference.astype(np.int16)).astype(np.uint8)
        for crop,name in [(False,'page'),(True,'detail')]:
            fig,axes=plt.subplots(1,4,figsize=(13,5),layout='constrained')
            for ax,array,title in zip(axes,[reference,image,output,residual],['Reference','Degraded input','Saved restoration','Absolute error']):
                display=array[y:y+height,x:x+width] if crop else reduced(array)
                ax.imshow(display,cmap='gray',vmin=0,vmax=255); ax.set_title(title); ax.axis('off')
            fig.suptitle(short,fontsize=10)
            save_figure(fig,folder,tag+'_'+name,
                short+'. '+', '.join(reasons)+'. Fixed gray scale 0–255; residual is absolute output/reference error. '+
                (f'Native-pixel crop x={x}, y={y}, width={width}, height={height}.' if crop else 'Display downsampling only; all scores are native-resolution.'),captions)
        del residual
        fig,axes=plt.subplots(1,2,figsize=(10,3.7),layout='constrained')
        vectors=[]
        for array,label,color in zip([reference,image,output],['Reference','Input','Restoration'],['black','gray','#2166ac']):
            hist=calculate_histogram(array); pdf=calculate_pdf(hist); cdf=calculate_cdf(pdf)
            axes[0].plot(np.arange(256),np.where(pdf>0,pdf,np.nan),label=label,color=color)
            axes[1].plot(np.arange(256),cdf,label=label,color=color)
            vectors.extend(dict(series=label,gray_level=i,count=int(hist[i]),probability=float(pdf[i]),cdf=float(cdf[i])) for i in range(256))
        axes[0].set_yscale('log'); axes[0].set_ylabel('Fraction of pixels (log scale)')
        axes[1].set_ylabel('Cumulative fraction'); axes[1].set_ylim(0,1.02)
        for ax in axes: ax.set_xlabel('Gray level (0–255)'); ax.legend(); ax.grid(alpha=.2)
        fig.suptitle(short,fontsize=9)
        save_figure(fig,folder,tag+'_histogram_cdf',
            short+'. Histograms/CDFs from saved native pixels; absent histogram bins are gaps on the log plot. Endpoint mass alone does not prove harmful clipping.',captions)
        write_csv(folder/(tag+'_histogram_cdf.csv'),vectors)
        selection.append(dict(visual_id=tag,case_id=cid,reasons=reasons,input_path=row['input_path'],reference_path=row['source_path'],
                              original_artifact=a['path'],crop_x=x,crop_y=y,crop_width=width,crop_height=height))
        del output,reference,image
    write_csv(folder.parent/'visual_case_index.csv',selection)
    write_csv(folder.parent/'selected_pixel_diagnostics.csv',diagnostics)
    check(len(selection)==len(selected),'An objective case is missing from saved representative artifacts')

def render(rows,tables,run,destination):
    folder=destination/'figures'; folder.mkdir()
    captions=[]
    comparison_panels(tables,folder,captions,[('psnr_db','PSNR (dB)'),('ssim','SSIM')],'psnr_ssim_comparison')
    comparison_panels(tables,folder,captions,[('edge_f1_t0','Exact Edge F1'),('edge_f1_t1','Tolerant Edge F1')],'edge_comparison')
    comparison_panels(tables,folder,captions,[('delta_psnr_db','PSNR gain (dB)'),('delta_ssim','SSIM gain')],'paired_gains',gain=True)
    document_plot(tables,folder,captions); runtime_plot(rows,run,folder,captions)
    visual_figures(rows,tables,run,folder,captions)
    write_csv(destination/'figure_captions.csv',captions)
