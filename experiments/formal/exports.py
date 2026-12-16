"""Deterministic selection and replay of representative outputs, not all arrays."""
from collections import defaultdict
import math
from pathlib import Path
import time

import cv2
import numpy as np
from .checkpoint import atomic_json, write_csv
from .inputs import digest
from .numerics import FUNCTIONS, pixels, number

def select(rows,mode):
    restorations=[r for r in rows if r['record_type']=='restoration']
    chosen=defaultdict(list)
    def add(r,why): chosen[r['case_id']].append(why)
    def pick(data,key,why,reverse=False):
        eligible=[r for r in data if key(r) is not None and math.isfinite(key(r))]
        if eligible:
            r=sorted(eligible,key=lambda r:((-key(r) if reverse else key(r)),r['case_id']))[0]
            add(r,why)
            return r
    if mode=='pilot':
        for r in restorations:
            if r['source_image_id']=='dev_clean_002' and ((r['study']=='exp1' and r['degradation_type']=='low_contrast' and r['severity']=='moderate') or
                (r['study']=='exp3' and r['degradation_type']=='gaussian_noise' and r['severity']=='moderate')):
                add(r,'prespecified_pilot_storage_calibration')
        if len(chosen)!=22: raise ValueError('Pilot representative inventory mismatch')
        return dict(chosen)
    groups=defaultdict(list)
    for r in restorations:
        groups[(r['source_image_id'],r['degradation_type'],r['severity'])].append(r)
        if r['source_image_id']=='dev_clean_002' and r['severity']=='moderate': add(r,'method_coverage')
    for (sid,d,s),data in groups.items():
        if sid in ('dev_clean_002','dev_clean_008','dev_clean_012'):
            pick(data,lambda r:r['delta_ssim'],'anchor_best_ssim_gain',True)
            pick(data,lambda r:r['delta_ssim'],'anchor_worst_ssim_gain')
    for d in sorted({r['degradation_type'] for r in restorations}):
        data=[r for r in restorations if r['degradation_type']==d]
        pick(data,lambda r:r['delta_ssim'],'success_max_ssim_gain',True)
        for metric in ('ssim','psnr_db','edge_f1_t0'):
            pick(data,lambda r:number(r['delta_'+metric]),'failure_min_'+metric+'_gain')
        pick([r for r in data if r['delta_ssim'] is not None and r['delta_ssim']>0 and number(r['delta_psnr_db']) is not None and number(r['delta_psnr_db'])<0],
             lambda r:number(r['delta_psnr_db']),'psnr_loss_despite_ssim_gain')
        pick([r for r in data if r['edge_f1_t1'] is not None and r['edge_f1_t0'] is not None and r['edge_f1_t1']>=.90],
             lambda r:r['edge_f1_t1']-r['edge_f1_t0'],'tolerance_warning',True)
        pairs=[]
        lookup={(r['input_variant_id'],r['processing_method'],r['config_id']):r for r in data}
        for r in data:
            if r['processing_method'] not in ('mean','median','gaussian') or not r['config_id'].endswith('_7'): continue
            other=lookup.get((r['input_variant_id'],r['processing_method'],r['processing_method']+'_3'))
            if other and r['edge_f1_t0'] is not None and other['edge_f1_t0'] is not None and number(r['psnr_db'])>number(other['psnr_db']):
                pairs.append((r['edge_f1_t0']-other['edge_f1_t0'],r,other))
        if pairs:
            loss,r,other=min(pairs,key=lambda p:(p[0],p[1]['case_id']))
            if loss<0:
                add(r,'kernel_loss_k7'); add(other,'kernel_loss_paired_k3')
        for method in ('ideal_lowpass','gaussian_lowpass'):
            for c in (40,160):
                pick([r for r in data if r['processing_method']==method and r['c']==c],
                     lambda r:r['delta_edge_f1_t0'],f'cutoff_extreme_{method}_{c}')
    return dict(chosen)

def preview(image,max_side=900):
    factor=min(1,max_side/max(image.shape))
    return cv2.resize(image,(max(1,round(image.shape[1]*factor)),max(1,round(image.shape[0]*factor))),interpolation=cv2.INTER_AREA)

def export_representatives(store,catalog,cases,mode):
    start=time.perf_counter()
    rows=[p['row'] for p in store.rows.values()]
    selected=select(rows,mode)
    folder=store.path/'representatives'; folder.mkdir(exist_ok=True)
    selection=[dict(case_id=k,reasons=v) for k,v in sorted(selected.items())]
    write_csv(store.path/'visual_selection.csv',selection)
    artifacts=[]; replay_calls=0
    by_id={c.case_id:c for c in cases}
    example=None; hist_done=spectrum_done=False
    def record(path,case,role,**details):
        artifacts.append(dict(case_id=case.case_id,role=role,path=path.relative_to(store.path).as_posix(),
            byte_sha256=digest(path.read_bytes()),bytes=path.stat().st_size,**details))
    for cid in sorted(selected):
        case=by_id[cid]; image=catalog.load(case)
        output=FUNCTIONS[case.method](image,**case.parameters); replay_calls+=1
        expected=store.rows[cid]['row']['output_pixel_sha256']
        if pixels(output)!=expected: raise ValueError('Representative replay pixel mismatch')
        path=folder/(store.filename(cid)[:-5]+'.png')
        ok,buffer=cv2.imencode('.png',output,[cv2.IMWRITE_PNG_COMPRESSION,2])
        if not ok: raise OSError('PNG encoding failed')
        if path.exists() and path.read_bytes()!=buffer.tobytes(): raise ValueError('Existing representative artifact differs')
        temp=path.with_suffix('.png.part'); temp.write_bytes(buffer.tobytes()); temp.replace(path)
        # Decode verification proves the file, not just the pre-encoding array.
        restored=cv2.imdecode(np.frombuffer(path.read_bytes(),np.uint8),cv2.IMREAD_UNCHANGED)
        if pixels(restored)!=expected: raise ValueError('Representative PNG reproduction failed')
        record(path,case,'native_restoration',width=case.width,height=case.height,output_pixel_sha256=expected)
        del restored,buffer
        if example is None:
            # Save one matched page/crop set without duplicating native baselines.
            ref=catalog.load(case,reference=True)
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            fig,axes=plt.subplots(1,3,figsize=(12,5))
            for ax,a,title in zip(axes,[ref,image,output],['Reference','Input','Output']):
                ax.imshow(preview(a),cmap='gray',vmin=0,vmax=255); ax.set_title(title); ax.axis('off')
            path2=folder/'page_comparison.png'; fig.savefig(path2,dpi=120,bbox_inches='tight'); plt.close(fig)
            record(path2,case,'page_comparison',display_only=True)
            y,x=case.height//3,case.width//3
            crops=[a[y:y+256,x:x+256] for a in (ref,image,output)]
            path3=folder/'native_crop_comparison.png'; cv2.imwrite(str(path3),np.concatenate(crops,axis=1))
            record(path3,case,'native_crop_comparison',crop=[x,y,256,256],panel_order=['reference','input','output'])
            example=cid; del ref,crops
        if not hist_done and case.method=='histogram_equalization':
            from src.histogram import calculate_histogram,calculate_pdf,calculate_cdf,build_mapping
            hist=calculate_histogram(image)
            path2=folder/'histogram_cdf_mapping.json'
            atomic_json(path2,dict(case_id=cid,input_histogram=hist.tolist(),output_histogram=calculate_histogram(output).tolist(),
                cdf=calculate_cdf(calculate_pdf(hist)).tolist(),mapping=build_mapping(hist).tolist()))
            record(path2,case,'histogram_cdf_mapping'); hist_done=True
        if not spectrum_done and case.c is not None:
            from src import frequency_filters as ff
            # Stream diagnostic intermediates after scoring; no full complex array retained on disk.
            spectrum=ff.forward_fft(image); magnitude=ff.magnitude_spectrum(spectrum); del spectrum
            scaled=cv2.normalize(magnitude,None,0,255,cv2.NORM_MINMAX).astype(np.uint8); del magnitude
            path2=folder/'centered_log_spectrum.png'; cv2.imwrite(str(path2),preview(scaled)); del scaled
            record(path2,case,'centered_log_spectrum',display_only=True,normalization='log1p magnitude, independent min/max')
            mask=ff.create_filter_mask(image.shape,case.resolved_cutoff,case.method)
            path2=folder/'filter_mask.png'; cv2.imwrite(str(path2),preview(np.rint(mask*255).astype(np.uint8))); del mask
            record(path2,case,'filter_mask',cutoff=case.resolved_cutoff,units='FFT-bin distance',display_only=True)
            spectrum_done=True
        del image,output
    write_csv(store.path/'artifact_manifest.csv',artifacts)
    atomic_json(store.path/'export_summary.json',dict(selected_outputs=len(selected),replay_algorithm_calls=replay_calls,
        diagnostic_forward_ffts=int(spectrum_done),seconds=time.perf_counter()-start,
        artifact_bytes=sum(a['bytes'] for a in artifacts),artifacts=len(artifacts),pixel_reproduction='passed'))
