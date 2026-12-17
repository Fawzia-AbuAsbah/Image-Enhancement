"""Predetermined representatives, verified saved stages and common-scale review sheets."""
from collections import defaultdict
from io import BytesIO
import math
import statistics as st

from experiments.formal.checkpoint import atomic_json, write_csv
from experiments.formal.design import fingerprint
from experiments.formal.numerics import QUALITY,pixels
from experiments.formal.inputs import digest
from generate_degradations import encode
from .inputs import persist, safe


def numeric(value):return None if value is None else float(value)


def selection(rows):
    rows=[r for r in rows if r['config_id']=='MG'];chosen={};groups=defaultdict(list)
    def add(r,why):chosen.setdefault(r['case_id'],[]).append(why)
    for r in rows:
        if r['stratum'] in ('clean','real'):add(r,'all_'+r['stratum'])
        else:groups[(r['stratum'],r['degradation_type'],r['severity'])].append(r)
    for cell,group in sorted(groups.items()):
        valid=[r for r in group if r['delta_ssim'] is not None]
        if not valid:raise ValueError('No finite primary representative coverage')
        successes=[r for r in valid if float(r['delta_ssim'])>1e-12 and
                   all(r['change_'+k] in ('improved','tied','perfect_to_perfect') for k in QUALITY)]
        best=min(successes or valid,key=lambda r:(-float(r['delta_ssim']),r['case_id']))
        add(best,('success:' if successes else 'relative_best_no_joint_success:')+str(cell))
        add(min(valid,key=lambda r:(float(r['delta_ssim']),r['case_id'])),'worst_ssim:'+str(cell))
    for stratum in ('single','mixed'):
        for metric in ('edge_f1_t0','psnr_db'):
            valid=[r for r in rows if r['stratum']==stratum and r['delta_'+metric] is not None]
            if valid:add(min(valid,key=lambda r:(float(r['delta_'+metric]),r['case_id'])),'worst_'+metric+':'+stratum)
    for r in rows:
        if (r['source_image_id'],r['degradation_type'],r['severity'],r['stratum']) in (
            ('test_clean_001','gaussian_noise+low_contrast','severe','mixed'),
            ('test_clean_008','salt_and_pepper+uneven_illumination','severe','mixed')):add(r,'fixed_anchor')
    if len(chosen)>62:raise ValueError('Representative budget exceeded')
    return {k:sorted(set(v)) for k,v in sorted(chosen.items())}


def summaries(folder,rows):
    write_csv(folder/'paired_changes.csv',[r for r in rows if r['config_id']=='MG' and r['stratum']!='real'])
    processed=[r for r in rows if r['config_id']=='MG' and r['stratum']!='real']
    def aggregate(data,keys):
        groups=defaultdict(list)
        for r in data:groups[tuple(r[k] for k in keys)].append(r)
        result=[]
        for key,group in sorted(groups.items()):
            item=dict(zip(keys,key));item['rows']=len(group)
            for field in list(QUALITY)+['delta_'+k for k in QUALITY]:
                values=[numeric(r.get(field)) for r in group]
                finite=[v for v in values if v is not None and math.isfinite(v)]
                item.update({field+'_mean':sum(finite)/len(finite) if finite else None,
                    field+'_median':st.median(finite) if finite else None,
                    field+'_sd':st.pstdev(finite) if finite else None,
                    field+'_min':min(finite) if finite else None,field+'_max':max(finite) if finite else None,
                    field+'_finite':len(finite),field+'_missing':values.count(None),
                    field+'_positive_infinite':sum(v==math.inf for v in values),
                    field+'_negative_infinite':sum(v==-math.inf for v in values)})
            for metric in QUALITY:
                for status in ('improved','tied','worsened','perfect_to_perfect','unavailable'):
                    item['count_'+metric+'_'+status]=sum(r['change_'+metric]==status for r in group)
            result.append(item)
        return result
    documents=aggregate(processed,['stratum','source_image_id'])
    write_csv(folder/'document_summary.csv',documents)
    write_csv(folder/'cell_summary.csv',aggregate(processed,['stratum','degradation_type','severity']))
    pooled=[]
    for stratum in ('single','mixed','clean'):
        docs=[d for d in documents if d['stratum']==stratum]
        if not docs:continue
        row=dict(stratum=stratum,documents=len(docs))
        for field in list(QUALITY)+['delta_'+k for k in QUALITY]:
            valid=[d[field+'_mean'] for d in docs if d[field+'_mean'] is not None]
            row[field+'_equal_document_mean']=sum(valid)/len(valid) if valid else None
            row[field+'_document_sd']=st.pstdev(valid) if valid else None
            row[field+'_document_min']=min(valid) if valid else None
            row[field+'_document_max']=max(valid) if valid else None
            row[field+'_contributing_documents']=len(valid)
            for coverage in ('finite','missing','positive_infinite','negative_infinite'):
                row[field+'_'+coverage+'_cases']=sum(d[field+'_'+coverage] for d in docs)
        for metric in QUALITY:
            for status in ('improved','tied','worsened','perfect_to_perfect','unavailable'):
                row['count_'+metric+'_'+status]=sum(d['count_'+metric+'_'+status] for d in docs)
        pooled.append(row)
    write_csv(folder/'stratum_summary.csv',pooled)
    # Family/severity groups also average within each source before pooling.
    for name,keys,data in [
        ('family',['stratum','degradation_type'],processed),
        ('severity',['stratum','severity'],processed),
        ('noise',['stratum','noise_type'],[r for r in processed if r['stratum']=='mixed']),
        ('intensity',['stratum','intensity_type'],[r for r in processed if r['stratum']=='mixed'])]:
        per_doc=aggregate(data,keys+['source_image_id']);groups=defaultdict(list);table=[]
        for d in per_doc:groups[tuple(d[k] for k in keys)].append(d)
        for key,docs in sorted(groups.items()):
            row=dict(zip(keys,key));row['documents']=len(docs)
            for field in list(QUALITY)+['delta_'+k for k in QUALITY]:
                values=[d[field+'_mean'] for d in docs if d[field+'_mean'] is not None]
                row[field+'_equal_document_mean']=st.fmean(values) if values else None
                row[field+'_document_sd']=st.pstdev(values) if values else None
                row[field+'_contributing_documents']=len(values)
                for coverage in ('finite','missing','positive_infinite','negative_infinite'):
                    row[field+'_'+coverage+'_cases']=sum(d[field+'_'+coverage] for d in docs)
            table.append(row)
        write_csv(folder/(name+'_summary.csv'),table)
    runtime=[]
    for stratum in ('single','mixed','clean','real'):
        group=[r for r in rows if r['config_id']=='MG' and r['stratum']==stratum]
        if not group:continue
        by_doc=defaultdict(list)
        for r in group:by_doc[r['source_image_id']].append(float(r['runtime_median_ms']))
        runtime.append(dict(stratum=stratum,inputs=len(group),measured_samples=5*len(group),
            protocol_latency_ms=st.median(st.median(v) for v in by_doc.values()),
            mean_case_latency_ms=st.fmean(float(r['runtime_mean_ms']) for r in group),
            minimum_call_ms=min(float(r['runtime_min_ms']) for r in group),
            maximum_call_ms=max(float(r['runtime_max_ms']) for r in group),documents=len(by_doc)))
    write_csv(folder/'runtime_summary.csv',runtime)


def export(store,catalog):
    import cv2,numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from .runner import sequence,dispatch
    rows=[p['row'] for p in store.rows.values()];selected=selection(rows)
    by_id={r['case_id']:r for r in rows};specs={s.key:s for s in catalog.specs}
    folder=store.path/'representatives';folder.mkdir(exist_ok=True);safe(folder)
    artifacts=[];index=[];assessment=[]
    def save(path,raw,**metadata):
        persist(path,raw)
        artifacts.append(dict(path=path.relative_to(store.path).as_posix(),byte_sha256=digest(raw),bytes=len(raw),**metadata))
    for cid,reasons in selected.items():
        row=by_id[cid];spec=specs[row['input_variant_id']];image=catalog.load(spec)
        ref=None if spec.stratum=='real' else catalog.source(spec.source_id)
        m,g=sequence(image,dispatch(),True)
        if pixels(g)!=row['output_pixel_sha256']:raise ValueError('Representative final replay mismatch')
        for stage,array in enumerate((m,g),1):
            save(folder/(fingerprint(cid)+f'_stage_{stage}.png'),encode(array),case_id=cid,role='native_stage',
                stage=stage,pixel_sha256=pixels(array),selection_reasons=reasons)
        arrays=([ref] if ref is not None else [])+[image,m,g]
        labels=(['Clean reference'] if ref is not None else [])+['Untreated input','Median 3x3','Gamma 0.5']
        h,w=image.shape;x,y=w//3,h//3
        for view in ('page','detail','boundary'):
            fig,axes=plt.subplots(1,len(arrays),figsize=(3.5*len(arrays),4),layout='constrained')
            for ax,array,label in zip(axes,arrays,labels):
                shown=array
                if view=='page':
                    scale=min(1,900/max(array.shape))
                    shown=cv2.resize(array,(max(1,round(w*scale)),max(1,round(h*scale))),interpolation=cv2.INTER_AREA)
                elif view=='detail':shown=array[y:y+256,x:x+256]
                else:shown=array[:256,:256]
                ax.imshow(shown,cmap='gray',vmin=0,vmax=255,interpolation='nearest');ax.set_title(label);ax.axis('off')
            fig.suptitle(cid,fontsize=7);buffer=BytesIO();fig.savefig(buffer,format='png',dpi=100);plt.close(fig)
            save(folder/(fingerprint(cid)+'_'+view+'.png'),buffer.getvalue(),case_id=cid,role=view)
        index.append(dict(case_id=cid,reasons=reasons,input_path=row['input_path'],source_image_id=spec.source_id,
            detail_x=x,detail_y=y,crop_width=min(256,w-x),crop_height=min(256,h-y),reference_status=row['reference_status']))
        for dimension in ('readability','characters_punctuation','arabic_dots_fine_strokes','noise','background','text_contrast','detail_artifacts'):
            assessment.append(dict(case_id=cid,dimension=dimension,status='pending_human_review',reviewer='',date='',
                stage_comparison='input_to_M_and_M_to_G',coordinates='',observation=''))
        del image,ref,m,g,arrays
    if len(artifacts)!=5*len(selected):raise ValueError('Representative export inventory mismatch')
    write_csv(store.path/'artifact_manifest.csv',artifacts);write_csv(store.path/'visual_selection.csv',index)
    # Human annotations are separate from numerical results and never overwritten on resume.
    review=store.path/'visual_assessment_template.csv'
    if not review.exists():write_csv(review,assessment)
    write_csv(store.path/'stage_hash_inventory.csv',[dict(case_id=a['case_id'],stage=a['stage'],pixel_sha256=a['pixel_sha256'])
        for a in artifacts if a['role']=='native_stage'])
    summaries(store.path,rows)
    atomic_json(store.path/'export_summary.json',dict(representative_cases=len(selected),native_images=2*len(selected),
        replay_sequence_calls=len(selected),replay_primitive_calls=2*len(selected),quality_records_added=0,
        timing_samples_added=0,visual_review='pending_human_review'))
