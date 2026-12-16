"""Approved representative selection and bounded streaming intermediate export."""
from pathlib import Path
import math
from experiments.formal.checkpoint import atomic_json,write_csv
from experiments.formal.design import fingerprint
from experiments.formal.inputs import digest
from experiments.formal.numerics import pixels,number
from .design import ORDERS,configuration
from .analysis import cell,finite,proper

def selection(rows):
    triples=[r for r in rows if r['config_id'] in ORDERS]; chosen={}; unavailable=[]
    def add(r,reason): chosen.setdefault(r['case_id'],[]).append(reason)
    def pick(data,field,reason,largest=False):
        eligible=[r for r in data if finite(r.get(field))]
        if not eligible: unavailable.append(reason); return
        add(min(eligible,key=lambda r:((-number(r[field]) if largest else number(r[field])),r['case_id'])),reason)
    anchors=configuration()['retention']['anchor_inputs']
    for sid,noise,intensity,level in anchors:
        group=[r for r in triples if (r['source_image_id'],r['noise_type'],r['intensity_type'],r['severity'])==(sid,noise,intensity,level)]
        for r in group: add(r,'anchor')
        if not group: unavailable.append('anchor:'+sid+':'+noise+':'+intensity+':'+level)
    for c in sorted({cell(r) for r in triples}):
        data=[r for r in triples if cell(r)==c]
        pick(data,'delta_ssim','cell_success:'+str(c),True); pick(data,'delta_ssim','cell_failure:'+str(c))
    for family in sorted({(r['noise_type'],r['intensity_type']) for r in triples}):
        data=[r for r in triples if (r['noise_type'],r['intensity_type'])==family]
        pick(data,'delta_psnr_db','worst_psnr:'+str(family)); pick(data,'delta_edge_f1_t0','worst_exact:'+str(family))
        pick([r for r in data if finite(r['edge_f1_t1']) and number(r['edge_f1_t1'])>=.9],
             'tolerance_gap','tolerance_warning:'+str(family),True)
    if len(chosen)>37: raise ValueError('Representative triple budget mismatch')
    by_input={}
    for r in rows: by_input.setdefault(r['input_variant_id'],{})[r['config_id']]=r
    controls={}
    for cid in chosen:
        row=next(r for r in triples if r['case_id']==cid)
        ablations=[by_input[row['input_variant_id']][k] for k in proper(row['config_id'])]
        eligible=[r for r in ablations if finite(r['ssim'])]
        if not eligible: unavailable.append('ablation:'+cid); continue
        best=min(eligible,key=lambda r:(-number(r['ssim']),r['config_id']))
        controls.setdefault(best['case_id'],[]).append('best_proper_ablation:'+cid)
    for r in rows:
        if r['config_id'] in ('M','G','S') and [r['source_image_id'],r['noise_type'],r['intensity_type'],r['severity']] in anchors:
            controls.setdefault(r['case_id'],[]).append('anchor_single')
    return ({k:sorted(set(v)) for k,v in sorted(chosen.items())},
            {k:sorted(set(v)) for k,v in sorted(controls.items())},sorted(unavailable))

def export(store,catalog,cases):
    from .runner import sequence,resolved_rows
    from generate_degradations import encode
    import cv2,numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows=resolved_rows([p['row'] for p in store.rows.values()]); by_row={r['case_id']:r for r in rows}
    triples,controls,unavailable=selection(rows); selected={**triples,**controls}
    folder=store.path/'representatives'; folder.mkdir(exist_ok=True)
    by_id={c.case_id:c for c in cases}; manifest=[]; index=[]; calls=stages=0
    def persist(path,raw):
        if path.is_symlink(): raise ValueError('Redirected representative')
        temp=path.with_suffix(path.suffix+'.part')
        if temp.is_symlink(): raise ValueError('Redirected representative temporary')
        temp.write_bytes(raw); temp.replace(path)
    def preview(a):
        h,w=a.shape; ratio=min(1,800/max(h,w))
        return cv2.resize(a,(max(1,round(w*ratio)),max(1,round(h*ratio))),interpolation=cv2.INTER_AREA) if ratio<1 else a.copy()
    for cid,reasons in sorted(selected.items()):
        c=by_id[cid]; row=by_row[cid]; image=catalog.load(c); reference=catalog.load(c,True)
        current=image; panels=[preview(reference),preview(image)]; crops=[]; boundary=[]
        x,y=c.width//3,c.height//3
        for a in (reference,image): crops.append(a[y:y+256,x:x+256].copy()); boundary.append(a[:256,:256].copy())
        hashes=[]
        hist=[dict(stage=label,histogram=np.bincount(a.ravel(),minlength=256).tolist()) for label,a in [('reference',reference),('input',image)]]
        for i,output in enumerate(sequence(image,c.config_id,iterate=True),1):
            stages+=1; h=pixels(output); hashes.append(h)
            if h!=row['stage_pixel_sha256'][i-1]: raise ValueError('Intermediate replay hash mismatch')
            if cid in triples or i==len(c.config_id):
                name=f'{fingerprint(cid)}_stage_{i}.png'; raw=encode(output); persist(folder/name,raw)
                manifest.append(dict(case_id=cid,stage=i,role='native_stage',path='representatives/'+name,
                    byte_sha256=digest(raw),pixel_sha256=h,bytes=len(raw),selection_reasons=reasons))
            panels.append(preview(output)); crops.append(output[y:y+256,x:x+256].copy()); boundary.append(output[:256,:256].copy())
            hist.append(dict(stage='stage_'+str(i),histogram=np.bincount(output.ravel(),minlength=256).tolist()))
            current=output
        calls+=1
        if hashes[-1]!=row['output_pixel_sha256']: raise ValueError('Final replay mismatch')
        if cid in triples:
            residual=cv2.absdiff(current,reference); panels.append(preview(residual)); crops.append(residual[y:y+256,x:x+256].copy()); boundary.append(residual[:256,:256].copy())
            hist_path=folder/(fingerprint(cid)+'_histograms.json'); atomic_json(hist_path,hist)
            from experiments.formal.inputs import file_hash
            manifest.append(dict(case_id=cid,role='histograms',path=hist_path.relative_to(store.path).as_posix(),byte_sha256=file_hash(hist_path),bytes=hist_path.stat().st_size))
            for kind,arrays in [('page',panels),('detail',crops),('boundary',boundary)]:
                fig,axes=plt.subplots(1,len(arrays),figsize=(3*len(arrays),4),layout='constrained')
                labels=['Reference','Mixed input','Stage 1','Stage 2','Final','Absolute error']
                for ax,a,label in zip(axes,arrays,labels): ax.imshow(a,cmap='gray',vmin=0,vmax=255); ax.set_title(label); ax.axis('off')
                fig.suptitle(cid,fontsize=8); target=folder/(fingerprint(cid)+'_'+kind+'.png')
                from io import BytesIO
                buf=BytesIO(); fig.savefig(buf,format='png',dpi=110); plt.close(fig); raw=buf.getvalue(); persist(target,raw)
                manifest.append(dict(case_id=cid,role=kind,path=target.relative_to(store.path).as_posix(),byte_sha256=digest(raw),bytes=len(raw)))
        index.append(dict(case_id=cid,reasons=reasons,detail_x=x,detail_y=y,crop_width=256,crop_height=256,boundary_x=0,boundary_y=0))
        del image,reference,current,output,panels,crops,boundary
    native=sum(r['role']=='native_stage' for r in manifest)
    if native>157 or calls>83 or stages>194: raise ValueError('Approved export budget exceeded')
    write_csv(store.path/'artifact_manifest.csv',manifest); write_csv(store.path/'visual_selection.csv',index)
    atomic_json(store.path/'export_summary.json',dict(triple_sequences=len(triples),native_images=native,
        replay_sequence_calls=calls,replay_primitive_invocations=stages,unavailable_criteria=unavailable,
        scoring_calls=0,benchmark_samples_added=0,pixel_reproduction='passed',visual_review='pending'))
